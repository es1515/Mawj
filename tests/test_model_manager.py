"""Tests for the Whisper model manager (download, verification, local detection)."""

import hashlib
import json
import os

import pytest

from mawj.core import model_manager as mm
from mawj.core.tasks import ProgressReporter
from mawj.utils.downloader import ExpectedDigest, IntegrityError


def _fake_model(base):
    files = {
        "config.json": b'{"x": 1}',
        "model.bin": os.urandom(2 * 1024 * 1024),
        "tokenizer.json": b'{"t": true}',
        "vocabulary.txt": "مرحبا\nhello\n".encode("utf-8"),
    }
    remote_files = []
    for name, data in files.items():
        if name == "model.bin":
            digest = ExpectedDigest("sha256", hashlib.sha256(data).hexdigest(), len(data))
        else:
            blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            digest = ExpectedDigest("git-sha1", blob, len(data))
        remote_files.append(mm.RemoteFile(name, len(data), digest))
    remote = mm.RemoteModel("Systran/faster-whisper-base", "abc123", remote_files)
    return files, remote


def test_file_selection_matches_faster_whisper():
    assert mm._wanted("model.bin") and mm._wanted("vocabulary.txt") and mm._wanted("config.json")
    assert not mm._wanted("README.md") and not mm._wanted(".gitattributes") and not mm._wanted("sub/model.bin")


def test_unknown_model_is_rejected():
    with pytest.raises(mm.ModelError):
        mm.repo_for("gigantic-v99")


def test_download_model_with_progress_and_marker(http_server, allow_local_http):
    base, routes = http_server
    files, remote = _fake_model(base)
    for name, data in files.items():
        routes.files[f"/m/{name}"] = data

    events = []
    rep = ProgressReporter(on_progress=events.append, min_interval=0)
    path = mm.download_model(
        "base", rep, fetch_remote=lambda _s: remote,
        url_for=lambda _m, rf: f"{base}/m/{rf.name}", allowed_hosts=("127.0.0.1",),
    )
    for name, data in files.items():
        with open(os.path.join(path, name), "rb") as f:
            assert f.read() == data
    marker = json.load(open(os.path.join(path, mm.MARKER_FILE), encoding="utf-8"))
    assert marker["revision"] == "abc123" and set(marker["files"]) == set(files)
    assert mm.local_model_path("base") == path

    total = remote.total_bytes
    byte_events = [e for e in events if e.unit == "bytes"]
    assert byte_events[-1].done == total and byte_events[-1].total == total
    assert [e.done for e in byte_events] == sorted(e.done for e in byte_events)

    # Second run: everything verified locally, nothing re-downloaded
    hits_before = len(routes.hits)
    mm.download_model("base", None, fetch_remote=lambda _s: remote,
                      url_for=lambda _m, rf: f"{base}/m/{rf.name}", allowed_hosts=("127.0.0.1",))
    assert len(routes.hits) == hits_before


def test_corrupted_model_file_is_rejected(http_server, allow_local_http):
    base, routes = http_server
    files, remote = _fake_model(base)
    for name, data in files.items():
        routes.files[f"/m/{name}"] = data
    routes.files["/m/model.bin"] = b"tampered" + files["model.bin"][8:]
    with pytest.raises(IntegrityError):
        mm.download_model("small", None, fetch_remote=lambda _s: remote,
                          url_for=lambda _m, rf: f"{base}/m/{rf.name}", allowed_hosts=("127.0.0.1",))
    assert mm.local_model_path("small") is None or not os.path.exists(
        os.path.join(mm.model_dir_for("small"), mm.MARKER_FILE))


def test_ensure_model_announces_download_stage(monkeypatch):
    stages = []
    monkeypatch.setattr(mm, "local_model_path", lambda _s: None)
    monkeypatch.setattr(mm, "download_model", lambda size, rep: "/models/" + size)
    rep = ProgressReporter(on_stage=stages.append)
    assert mm.ensure_model("medium", rep, stage_index=1, stage_count=3) == "/models/medium"
    assert stages[0].key == "stage_download_model" and stages[0].params["model"] == "medium"
    assert (stages[0].index, stages[0].count) == (1, 3)


def test_whisper_falls_back_to_cpu_when_cuda_runtime_is_broken(monkeypatch, tmp_path):
    """An NVIDIA GPU without cuBLAS/cuDNN must not break transcription: retry on CPU."""
    from types import SimpleNamespace
    from mawj.core import subtitle_engine as se

    loads = []

    class FakeModel:
        def __init__(self, path, device, compute_type):
            self.device = device
            loads.append(device)

        def transcribe(self, *_a, **_k):
            def gen():
                if self.device == "cuda":
                    raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
                yield SimpleNamespace(start=0.0, end=1.5, text=" Hello Mawj ", words=None)
            return gen(), SimpleNamespace(duration=2.0)

    monkeypatch.setattr(se, "WhisperModel", FakeModel)
    monkeypatch.setattr(se.ctranslate2, "get_cuda_device_count", lambda: 1)
    monkeypatch.setattr(se, "_cuda_unusable", False)
    monkeypatch.setattr(mm, "local_model_path", lambda _s: str(tmp_path))
    se._model_cache.clear()
    stages = []
    items = se.SubtitleEngine()._transcribe_whisper(
        "x.wav", "en-US", "base", ProgressReporter(on_stage=stages.append))
    assert [i.text for i in items] == ["Hello Mawj"]
    assert loads == ["cuda", "cpu"] and se._cuda_unusable
    assert stages[-1].key == "stage_transcribe"
    se._model_cache.clear()
