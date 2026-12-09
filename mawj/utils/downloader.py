"""
Secure, resumable HTTPS downloader shared by AI-model downloads and app updates.

Security guarantees:
* HTTPS only, and every URL (including every redirect hop) must belong to an
  explicit host allow-list.
* The expected size is enforced and an absolute size cap prevents disk-filling.
* Content is hashed while streaming and compared with a trusted digest
  (SHA-256, or Git's blob SHA-1 for small Hugging Face text files). A file that
  fails verification is deleted and never moved into place.
* Data is written to "<name>.part" and atomically renamed only after it has
  been verified, so a crash or cancel can never leave a corrupt final file.

Reliability: automatic retries with back-off, HTTP range resume of partial
downloads, cooperative cancellation, and throttled byte-level progress.
"""

import hashlib
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from http.client import IncompleteRead
from typing import Iterable, Optional

from mawj import __version__
from mawj.core.tasks import ProgressReporter, TaskCancelled

log = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024
USER_AGENT = f"Mawj/{__version__} (+https://github.com/es1515/Mawj)"


class DownloadError(RuntimeError):
    pass


class IntegrityError(DownloadError):
    pass


class UnsafeURLError(DownloadError):
    pass


@dataclass(frozen=True)
class ExpectedDigest:
    """Trusted hash of a file. algorithm is 'sha256' or 'git-sha1' (Git blob id)."""
    algorithm: str
    hexdigest: str
    size: Optional[int] = None

    def new_hasher(self):
        if self.algorithm == "sha256":
            return hashlib.sha256()
        if self.algorithm == "git-sha1":
            if self.size is None:
                raise ValueError("git-sha1 verification requires the file size")
            h = hashlib.sha1()
            h.update(b"blob %d\0" % self.size)
            return h
        raise ValueError(f"Unsupported digest algorithm: {self.algorithm}")


def is_url_allowed(url: str, allowed_host_suffixes: Iterable[str]) -> bool:
    """True if url is https:// and its host equals, or is a subdomain of, an allowed host."""
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        return False
    for suffix in allowed_host_suffixes:
        suffix = suffix.lower().lstrip(".")
        if host == suffix or host.endswith("." + suffix):
            return True
    return False


class _AllowListRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuses to follow a redirect to any host outside the allow-list."""

    def __init__(self, allowed_host_suffixes):
        super().__init__()
        self.allowed = tuple(allowed_host_suffixes)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        newurl = urllib.parse.urljoin(req.full_url, newurl)
        if not is_url_allowed(newurl, self.allowed):
            raise UnsafeURLError(f"Refusing redirect to untrusted location: {urllib.parse.urlsplit(newurl).hostname}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def build_opener(allowed_host_suffixes) -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_AllowListRedirectHandler(allowed_host_suffixes))


def _hash_existing(path: str, hasher, reporter: Optional[ProgressReporter]) -> int:
    size = 0
    with open(path, "rb") as f:
        while True:
            if reporter is not None:
                reporter.check_cancelled()
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
            size += len(chunk)
    return size


def download_file(
    url: str,
    dest_path: str,
    *,
    allowed_host_suffixes: Iterable[str],
    expected: Optional[ExpectedDigest] = None,
    reporter: Optional[ProgressReporter] = None,
    base_done: int = 0,
    grand_total: Optional[int] = None,
    max_bytes: int = 4 * 1024 ** 3,
    retries: int = 3,
    timeout: float = 30.0,
    require_digest: bool = True,
) -> str:
    """
    Download `url` to `dest_path` securely. Returns dest_path once verified.
    Progress is reported in bytes as (base_done + downloaded) / grand_total so
    several files can share one progress bar.
    """
    allowed = tuple(allowed_host_suffixes)
    if not is_url_allowed(url, allowed):
        raise UnsafeURLError("Download URL is not an allowed HTTPS location.")
    if require_digest and expected is None:
        raise IntegrityError("Refusing to download a file without a trusted checksum.")
    if expected is not None and expected.size is not None and expected.size > max_bytes:
        raise DownloadError("The file is larger than the allowed maximum size.")

    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    part_path = dest_path + ".part"
    total = expected.size if expected is not None else None
    grand_total = grand_total if grand_total is not None else total
    opener = build_opener(allowed)
    last_error: Optional[BaseException] = None

    for attempt in range(1, retries + 1):
        if reporter is not None:
            reporter.check_cancelled()
        hasher = expected.new_hasher() if expected is not None else None
        existing = os.path.getsize(part_path) if os.path.exists(part_path) else 0
        if total is not None and existing > total:
            os.remove(part_path)
            existing = 0
        if existing and hasher is not None:
            existing = _hash_existing(part_path, hasher, reporter)

        headers = {"User-Agent": USER_AGENT, "Accept": "application/octet-stream"}
        if existing and (total is None or existing < total):
            headers["Range"] = f"bytes={existing}-"

        try:
            if total is not None and existing == total:
                downloaded = existing  # Already complete from a previous attempt
            else:
                req = urllib.request.Request(url, headers=headers)
                with opener.open(req, timeout=timeout) as resp:
                    final_url = resp.geturl()
                    if not is_url_allowed(final_url, allowed):
                        raise UnsafeURLError("Download was redirected to an untrusted location.")
                    status = getattr(resp, "status", 200)
                    if status == 206 and existing:
                        mode = "ab"
                    else:
                        mode = "wb"
                        existing = 0
                        hasher = expected.new_hasher() if expected is not None else None

                    length = resp.headers.get("Content-Length")
                    if length is not None and length.isdigit() and existing + int(length) > max_bytes:
                        raise DownloadError("The server reported a file larger than the allowed maximum.")

                    downloaded = existing
                    with open(part_path, mode) as out:
                        while True:
                            if reporter is not None and reporter.cancelled:
                                raise TaskCancelled()
                            chunk = resp.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            downloaded += len(chunk)
                            if downloaded > max_bytes or (total is not None and downloaded > total):
                                raise DownloadError("Received more data than expected.")
                            out.write(chunk)
                            if hasher is not None:
                                hasher.update(chunk)
                            if reporter is not None:
                                done_all = base_done + downloaded
                                frac = (done_all / grand_total) if grand_total else None
                                reporter.progress(frac, done_all, grand_total, "bytes")

            if total is not None and downloaded != total:
                raise DownloadError(f"Incomplete download ({downloaded} of {total} bytes).")

            if expected is not None:
                actual = hasher.hexdigest() if hasher is not None else ""
                if actual.lower() != expected.hexdigest.lower():
                    try:
                        os.remove(part_path)
                    except OSError:
                        pass
                    raise IntegrityError("Checksum mismatch: the downloaded file is corrupted or was tampered with.")

            os.replace(part_path, dest_path)
            log.info("Downloaded and verified %s (%d bytes)", os.path.basename(dest_path), downloaded)
            return dest_path

        except (TaskCancelled, IntegrityError, UnsafeURLError):
            raise
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code == 416 and os.path.exists(part_path):
                os.remove(part_path)  # Bad resume offset: restart cleanly
            elif 400 <= exc.code < 500 and exc.code not in (408, 429):
                raise DownloadError(f"Server refused the download (HTTP {exc.code}).") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError, IncompleteRead, OSError, DownloadError) as exc:
            last_error = exc

        log.warning("Download attempt %d/%d failed: %s", attempt, retries, last_error)
        if attempt < retries:
            for _ in range(int(2 ** (attempt - 1) * 10)):
                if reporter is not None:
                    reporter.check_cancelled()
                time.sleep(0.1)

    raise DownloadError(f"Download failed after {retries} attempts: {last_error}")
