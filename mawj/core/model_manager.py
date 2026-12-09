"""
Whisper AI model manager for Mawj (مَوْج).

Downloads faster-whisper (CTranslate2) models from the official Hugging Face
repositories with a real byte-level progress bar, resume support and integrity
verification against the hashes published by Hugging Face, then stores them in
the per-user models folder. Once downloaded, transcription works fully offline.
"""

import fnmatch
import json
import logging
import os
from dataclasses import dataclass
from typing import Callable, List, Optional

from mawj.core.tasks import ProgressReporter, ensure_reporter
from mawj.utils.downloader import ExpectedDigest, download_file
from mawj.utils.paths import models_dir

log = logging.getLogger(__name__)

# Official CTranslate2 conversions used by faster-whisper
MODEL_REPOS = {
    "base": "Systran/faster-whisper-base",
    "small": "Systran/faster-whisper-small",
    "medium": "Systran/faster-whisper-medium",
    "large-v3-turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
}

# Same file set faster-whisper itself downloads
MODEL_FILE_PATTERNS = [
    "config.json",
    "preprocessor_config.json",
    "model.bin",
    "tokenizer.json",
    "vocabulary.*",
]

HF_ALLOWED_HOSTS = ("huggingface.co", "hf.co")
MARKER_FILE = ".mawj-model.json"
MAX_MODEL_FILE_BYTES = 6 * 1024 ** 3


class ModelError(RuntimeError):
    pass


@dataclass
class RemoteFile:
    name: str
    size: int
    digest: ExpectedDigest


@dataclass
class RemoteModel:
    repo_id: str
    revision: str
    files: List[RemoteFile]

    @property
    def total_bytes(self) -> int:
        return sum(f.size for f in self.files)


def repo_for(model_size: str) -> str:
    try:
        return MODEL_REPOS[model_size]
    except KeyError:
        raise ModelError(f"Unknown Whisper model '{model_size}'.") from None


def model_dir_for(model_size: str) -> str:
    return os.path.join(models_dir(), repo_for(model_size).replace("/", "--"))


def _wanted(name: str) -> bool:
    return "/" not in name and any(fnmatch.fnmatch(name, pat) for pat in MODEL_FILE_PATTERNS)


def fetch_remote_model(model_size: str) -> RemoteModel:
    """Ask the Hugging Face API for the pinned revision, file sizes and hashes."""
    from huggingface_hub import HfApi

    repo_id = repo_for(model_size)
    try:
        info = HfApi().model_info(repo_id, files_metadata=True)
    except Exception as exc:
        raise ModelError(
            "Could not reach Hugging Face to download the AI model. "
            "An internet connection is needed once per model."
        ) from exc

    files: List[RemoteFile] = []
    for sib in info.siblings or []:
        if not _wanted(sib.rfilename):
            continue
        lfs = getattr(sib, "lfs", None)
        if lfs is not None and getattr(lfs, "sha256", None):
            digest = ExpectedDigest("sha256", lfs.sha256, int(lfs.size))
            size = int(lfs.size)
        elif sib.blob_id and sib.size is not None:
            digest = ExpectedDigest("git-sha1", sib.blob_id, int(sib.size))
            size = int(sib.size)
        else:
            raise ModelError(f"Missing integrity metadata for {sib.rfilename}.")
        files.append(RemoteFile(sib.rfilename, size, digest))

    if not any(f.name == "model.bin" for f in files):
        raise ModelError(f"{repo_id} does not contain a CTranslate2 model.bin.")
    return RemoteModel(repo_id, info.sha, files)


def _read_marker(directory: str) -> Optional[dict]:
    try:
        with open(os.path.join(directory, MARKER_FILE), "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def local_model_path(model_size: str) -> Optional[str]:
    """Path of a complete, verified local copy of the model, or None."""
    directory = model_dir_for(model_size)
    marker = _read_marker(directory)
    if marker:
        files = marker.get("files", {})
        if files and all(
            os.path.isfile(os.path.join(directory, name))
            and os.path.getsize(os.path.join(directory, name)) == meta.get("size")
            for name, meta in files.items()
        ):
            return directory

    # A copy previously downloaded by faster-whisper into the Hugging Face cache
    try:
        from faster_whisper.utils import download_model
        path = download_model(model_size, local_files_only=True)
        if path and os.path.isfile(os.path.join(path, "model.bin")):
            return path
    except Exception:
        pass
    return None


def download_model(
    model_size: str,
    reporter: Optional[ProgressReporter] = None,
    fetch_remote: Callable[[str], RemoteModel] = fetch_remote_model,
    url_for: Optional[Callable[[RemoteModel, RemoteFile], str]] = None,
    allowed_hosts=HF_ALLOWED_HOSTS,
) -> str:
    """Download and verify a model, reporting byte progress. Returns its folder."""
    reporter = ensure_reporter(reporter)
    remote = fetch_remote(model_size)
    directory = model_dir_for(model_size)
    os.makedirs(directory, exist_ok=True)

    if url_for is None:
        from huggingface_hub import hf_hub_url

        def url_for(model: RemoteModel, rf: RemoteFile) -> str:
            return hf_hub_url(model.repo_id, rf.name, revision=model.revision)

    total = remote.total_bytes
    done = 0
    reporter.progress(0.0, 0, total, "bytes")
    for rf in remote.files:
        dest = os.path.join(directory, rf.name)
        if os.path.isfile(dest) and os.path.getsize(dest) == rf.size and _matches(dest, rf.digest, reporter):
            done += rf.size
            reporter.progress(done / total if total else None, done, total, "bytes")
            continue
        download_file(
            url_for(remote, rf),
            dest,
            allowed_host_suffixes=allowed_hosts,
            expected=rf.digest,
            reporter=reporter,
            base_done=done,
            grand_total=total,
            max_bytes=MAX_MODEL_FILE_BYTES,
        )
        done += rf.size

    marker = {
        "repo_id": remote.repo_id,
        "revision": remote.revision,
        "files": {f.name: {"size": f.size, f.digest.algorithm: f.digest.hexdigest} for f in remote.files},
    }
    tmp_marker = os.path.join(directory, MARKER_FILE + ".tmp")
    with open(tmp_marker, "w", encoding="utf-8") as f:
        json.dump(marker, f, indent=2)
    os.replace(tmp_marker, os.path.join(directory, MARKER_FILE))
    log.info("Model %s ready at %s (revision %s)", model_size, directory, remote.revision)
    return directory


def _matches(path: str, digest: ExpectedDigest, reporter: ProgressReporter) -> bool:
    hasher = digest.new_hasher()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            reporter.check_cancelled()
            hasher.update(chunk)
    return hasher.hexdigest().lower() == digest.hexdigest.lower()


def ensure_model(model_size: str, reporter: Optional[ProgressReporter] = None,
                 stage_index: int = 1, stage_count: int = 1) -> str:
    """Return a local model folder, downloading it (with a progress stage) if needed."""
    reporter = ensure_reporter(reporter)
    path = local_model_path(model_size)
    if path:
        return path
    reporter.stage("stage_download_model", stage_index, stage_count, model=model_size)
    return download_model(model_size, reporter)
