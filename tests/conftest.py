"""Shared pytest configuration: isolate user data and never hit the network for updates."""

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["MAWJ_DISABLE_UPDATE_CHECK"] = "1"
os.environ["MAWJ_DATA_DIR"] = tempfile.mkdtemp(prefix="mawj_test_data_")

import pytest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


# --------------------------------------------------------------------------- local HTTP server
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402


class _Routes:
    def __init__(self):
        self.files = {}       # path -> bytes
        self.redirects = {}   # path -> absolute URL
        self.status = {}      # path -> forced status code
        self.hits = []        # (path, range header)
        self.slow = set()     # paths served in small throttled chunks


class _Handler(BaseHTTPRequestHandler):
    routes: _Routes = None

    def log_message(self, *args):
        pass

    def do_GET(self):
        r = self.routes
        r.hits.append((self.path, self.headers.get("Range")))
        if self.path in r.status:
            self.send_response(r.status[self.path])
            self.end_headers()
            return
        if self.path in r.redirects:
            self.send_response(302)
            self.send_header("Location", r.redirects[self.path])
            self.end_headers()
            return
        data = r.files.get(self.path)
        if data is None:
            self.send_response(404)
            self.end_headers()
            return
        start = 0
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            start = int(rng[6:].split("-")[0])
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
        else:
            self.send_response(200)
        body = data[start:]
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            if self.path in r.slow:
                import time
                for i in range(0, len(body), 4096):
                    self.wfile.write(body[i:i + 4096])
                    time.sleep(0.01)
            else:
                self.wfile.write(body)
        except (ConnectionError, OSError):
            pass


@pytest.fixture
def http_server():
    """Local HTTP file server: yields (base_url, routes)."""
    routes = _Routes()
    handler = type("Handler", (_Handler,), {"routes": routes})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}", routes
    server.shutdown()
    server.server_close()


@pytest.fixture
def allow_local_http(monkeypatch):
    """
    Downloads must be HTTPS in production. For tests against the local server,
    also accept plain http://127.0.0.1 — host allow-listing is still enforced.
    """
    import urllib.parse
    from mawj.utils import downloader, updater

    real = downloader.is_url_allowed

    def permissive(url, allowed):
        p = urllib.parse.urlsplit(url)
        if p.scheme == "http" and p.hostname == "127.0.0.1":
            return "127.0.0.1" in tuple(allowed)
        return real(url, allowed)

    monkeypatch.setattr(downloader, "is_url_allowed", permissive)
    monkeypatch.setattr(updater, "is_url_allowed", permissive)
    return permissive
