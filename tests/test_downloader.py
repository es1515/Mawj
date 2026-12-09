"""Tests for the secure resumable downloader (shared by AI models and app updates)."""

import hashlib
import os
import threading

import pytest

from mawj.core.tasks import ProgressReporter, TaskCancelled
from mawj.utils.downloader import (
    DownloadError, ExpectedDigest, IntegrityError, UnsafeURLError, download_file, is_url_allowed
)

PAYLOAD = os.urandom(3 * 1024 * 1024 + 123)
SHA = hashlib.sha256(PAYLOAD).hexdigest()
LOCAL = ("127.0.0.1",)


def _reporter(events):
    return ProgressReporter(on_progress=events.append, min_interval=0)


@pytest.mark.parametrize("url,ok", [
    ("https://github.com/es1515/Mawj/releases/download/v1/Mawj_Setup.exe", True),
    ("https://objects.githubusercontent.com/x", True),
    ("https://release-assets.githubusercontent.com/x", True),
    ("http://github.com/x", False),                       # plain HTTP
    ("https://github.com.evil.example/x", False),          # look-alike domain
    ("https://evilgithub.com/x", False),                   # suffix without dot
    ("https://user:pass@github.com/x", False),             # embedded credentials
    ("file:///C:/Windows/system32/calc.exe", False),
    ("https://example.com/x", False),
])
def test_url_allow_list(url, ok):
    assert is_url_allowed(url, ("github.com", "githubusercontent.com")) is ok


def test_download_verifies_and_reports_progress(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/f.bin"] = PAYLOAD
    events = []
    dest = tmp_path / "f.bin"
    download_file(f"{base}/f.bin", str(dest), allowed_host_suffixes=LOCAL,
                  expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)), reporter=_reporter(events))
    assert dest.read_bytes() == PAYLOAD
    assert not (tmp_path / "f.bin.part").exists()
    fractions = [e.fraction for e in events if e.fraction is not None]
    assert fractions == sorted(fractions) and fractions[-1] == 1.0
    assert events[-1].unit == "bytes" and events[-1].done == len(PAYLOAD)


def test_checksum_mismatch_is_rejected_and_deleted(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/f.bin"] = PAYLOAD
    dest = tmp_path / "f.bin"
    with pytest.raises(IntegrityError):
        download_file(f"{base}/f.bin", str(dest), allowed_host_suffixes=LOCAL,
                      expected=ExpectedDigest("sha256", "0" * 64, len(PAYLOAD)))
    assert not dest.exists()
    assert not (tmp_path / "f.bin.part").exists()


def test_resume_uses_range_request(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/f.bin"] = PAYLOAD
    dest = tmp_path / "f.bin"
    (tmp_path / "f.bin.part").write_bytes(PAYLOAD[:1_000_000])
    download_file(f"{base}/f.bin", str(dest), allowed_host_suffixes=LOCAL,
                  expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)))
    assert dest.read_bytes() == PAYLOAD
    assert routes.hits[-1][1] == "bytes=1000000-"


def test_cancel_stops_download_and_keeps_partial(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/slow.bin"] = PAYLOAD
    routes.slow.add("/slow.bin")
    cancel = threading.Event()
    seen = []

    def on_progress(info):
        seen.append(info)
        if info.done and info.done > 200_000:
            cancel.set()

    rep = ProgressReporter(on_progress=on_progress, cancel_event=cancel, min_interval=0)
    with pytest.raises(TaskCancelled):
        download_file(f"{base}/slow.bin", str(tmp_path / "s.bin"), allowed_host_suffixes=LOCAL,
                      expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)), reporter=rep)
    assert not (tmp_path / "s.bin").exists()
    assert (tmp_path / "s.bin.part").exists()  # kept for resume


def test_redirect_to_untrusted_host_is_refused(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.redirects["/r"] = "https://evil.example/payload.exe"
    with pytest.raises(UnsafeURLError):
        download_file(f"{base}/r", str(tmp_path / "x"), allowed_host_suffixes=LOCAL,
                      expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)))


def test_requires_checksum_and_size_cap(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/f.bin"] = PAYLOAD
    with pytest.raises(IntegrityError):
        download_file(f"{base}/f.bin", str(tmp_path / "a"), allowed_host_suffixes=LOCAL, expected=None)
    with pytest.raises(DownloadError):
        download_file(f"{base}/f.bin", str(tmp_path / "b"), allowed_host_suffixes=LOCAL,
                      expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)), max_bytes=1000)


def test_server_error_reports_failure(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.status["/gone"] = 404
    with pytest.raises(DownloadError):
        download_file(f"{base}/gone", str(tmp_path / "x"), allowed_host_suffixes=LOCAL,
                      expected=ExpectedDigest("sha256", SHA, len(PAYLOAD)), retries=1)


def test_git_blob_sha1_digest():
    data = b"hello mawj\n"
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    h = ExpectedDigest("git-sha1", blob, len(data)).new_hasher()
    h.update(data)
    assert h.hexdigest() == blob
