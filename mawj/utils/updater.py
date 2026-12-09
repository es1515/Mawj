"""
Secure update system for Mawj (مَوْج).

Flow:
1. Ask the GitHub Releases API (HTTPS, api.github.com only) for the latest
   published, non-draft, non-prerelease release of the official repository.
2. Compare versions with proper semantic-version ordering.
3. Pick the official setup asset (Mawj_Setup*.exe) and its SHA-256 checksum,
   taken from GitHub's own asset digest or from the release's SHA256SUMS.txt.
   A release without a trusted checksum is never auto-installed.
4. Download over HTTPS from GitHub hosts only, with progress, resume and an
   exact size check, then verify the SHA-256 before the file is used.
5. Start the verified installer in update mode and let the app exit.

This module has no Qt dependency so it can be unit-tested and reused by CI.
"""

import json
import logging
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional, Tuple

from mawj import __version__, __github_owner__, __github_repo__
from mawj.core.tasks import ProgressReporter
from mawj.utils.downloader import (
    USER_AGENT, ExpectedDigest, build_opener, download_file, is_url_allowed
)
from mawj.utils.paths import updates_dir

log = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"
GITHUB_API_HOSTS = ("api.github.com",)
GITHUB_DOWNLOAD_HOSTS = ("github.com", "githubusercontent.com")
SETUP_ASSET_RE = re.compile(r"^Mawj[_-]Setup(?:[_-]v?\d+(?:\.\d+){0,3})?(?:[_-]x64)?\.exe$", re.IGNORECASE)
CHECKSUM_ASSET_NAMES = ("sha256sums.txt", "sha256sums")
MAX_API_BYTES = 2 * 1024 * 1024
MAX_CHECKSUM_FILE_BYTES = 64 * 1024
MAX_INSTALLER_BYTES = 2 * 1024 ** 3
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")

STATUS_UPDATE = "update_available"
STATUS_UP_TO_DATE = "up_to_date"
STATUS_NO_RELEASES = "no_releases"
STATUS_RATE_LIMITED = "rate_limited"
STATUS_ERROR = "error"


# --------------------------------------------------------------------------- versions
def parse_version(v_str: str) -> Tuple[int, ...]:
    """
    'v1.2.3' -> (1, 2, 3, 1); '1.3.0-beta.2' -> (1, 3, 0, 0).
    The last element ranks a final release above any pre-release of the same version.
    """
    clean = (v_str or "").strip().lstrip("vV")
    core, sep, _pre = clean.partition("-")
    parts = []
    for p in core.split("+")[0].split("."):
        if p.isdigit():
            parts.append(int(p))
        else:
            break
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:4]) + (0 if sep else 1,)


def is_newer(latest: str, current: str) -> bool:
    return parse_version(latest) > parse_version(current)


# --------------------------------------------------------------------------- models
@dataclass
class ReleaseInfo:
    version: str
    tag: str
    notes: str
    html_url: str
    asset_name: Optional[str] = None
    asset_url: Optional[str] = None
    asset_size: Optional[int] = None
    sha256: Optional[str] = None

    @property
    def can_auto_install(self) -> bool:
        return bool(self.asset_url and self.asset_size and self.sha256)


@dataclass
class UpdateCheckResult:
    status: str
    current_version: str
    release: Optional[ReleaseInfo] = None
    error: str = ""

    @property
    def has_update(self) -> bool:
        return self.status == STATUS_UPDATE


# --------------------------------------------------------------------------- network
def _get(url: str, allowed_hosts, timeout: float, max_bytes: int, accept: str) -> bytes:
    if not is_url_allowed(url, allowed_hosts):
        raise ValueError("Refusing to contact a non-allowed host.")
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with build_opener(allowed_hosts).open(req, timeout=timeout) as resp:
        if not is_url_allowed(resp.geturl(), allowed_hosts):
            raise ValueError("Response came from a non-allowed host.")
        data = resp.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("Response is unexpectedly large.")
        return data


def _parse_checksums(text: str, asset_name: str) -> Optional[str]:
    """Find '<sha256>  <file>' (or '<sha256> *<file>') for asset_name in a SHA256SUMS file."""
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and _SHA256_RE.match(parts[0]):
            name = parts[-1].lstrip("*").split("/")[-1]
            if name == asset_name:
                return parts[0].lower()
    return None


def parse_release(data: dict, download_hosts=GITHUB_DOWNLOAD_HOSTS, fetch_text=None) -> ReleaseInfo:
    """Turn a GitHub release JSON object into ReleaseInfo, locating the installer and its checksum."""
    tag = str(data.get("tag_name") or "").strip()
    if not tag:
        raise ValueError("Release has no tag.")
    info = ReleaseInfo(
        version=tag.lstrip("vV"),
        tag=tag,
        notes=str(data.get("body") or "")[:20000],
        html_url=str(data.get("html_url") or f"https://github.com/{__github_owner__}/{__github_repo__}/releases"),
    )
    if not is_url_allowed(info.html_url, ("github.com",)):
        info.html_url = f"https://github.com/{__github_owner__}/{__github_repo__}/releases"

    assets = data.get("assets") or []
    checksum_asset = None
    for asset in assets:
        name = str(asset.get("name") or "")
        if name.lower() in CHECKSUM_ASSET_NAMES:
            checksum_asset = asset
        elif SETUP_ASSET_RE.match(name) and info.asset_name is None:
            url = str(asset.get("browser_download_url") or "")
            if is_url_allowed(url, download_hosts):
                info.asset_name = name
                info.asset_url = url
                size = asset.get("size")
                info.asset_size = int(size) if isinstance(size, int) and size > 0 else None
                digest = str(asset.get("digest") or "")
                if digest.lower().startswith("sha256:") and _SHA256_RE.match(digest[7:]):
                    info.sha256 = digest[7:].lower()

    if info.asset_name and not info.sha256 and checksum_asset is not None and fetch_text is not None:
        url = str(checksum_asset.get("browser_download_url") or "")
        if is_url_allowed(url, download_hosts):
            try:
                info.sha256 = _parse_checksums(fetch_text(url), info.asset_name)
            except Exception as exc:
                log.warning("Could not read release checksums: %s", exc)
    return info


def check_for_update(
    current_version: str = __version__,
    owner: str = __github_owner__,
    repo: str = __github_repo__,
    api_base: str = GITHUB_API_BASE,
    api_hosts=GITHUB_API_HOSTS,
    download_hosts=GITHUB_DOWNLOAD_HOSTS,
    timeout: float = 10.0,
) -> UpdateCheckResult:
    """Query the latest release. Never raises: problems are returned as a status."""
    url = f"{api_base.rstrip('/')}/repos/{owner}/{repo}/releases/latest"
    try:
        raw = _get(url, api_hosts, timeout, MAX_API_BYTES, "application/vnd.github+json")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Unexpected API response.")

        def fetch_text(u: str) -> str:
            return _get(u, download_hosts, timeout, MAX_CHECKSUM_FILE_BYTES, "text/plain").decode("utf-8", "replace")

        release = parse_release(data, download_hosts, fetch_text)
        if data.get("draft") or data.get("prerelease"):
            return UpdateCheckResult(STATUS_UP_TO_DATE, current_version, release)
        status = STATUS_UPDATE if is_newer(release.version, current_version) else STATUS_UP_TO_DATE
        return UpdateCheckResult(status, current_version, release)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            # Repository has no published release yet (or is private)
            return UpdateCheckResult(STATUS_NO_RELEASES, current_version)
        if exc.code in (403, 429):
            return UpdateCheckResult(STATUS_RATE_LIMITED, current_version, error=f"HTTP {exc.code}")
        return UpdateCheckResult(STATUS_ERROR, current_version, error=f"HTTP {exc.code}")
    except urllib.error.URLError as exc:
        return UpdateCheckResult(STATUS_ERROR, current_version, error=str(exc.reason))
    except Exception as exc:
        return UpdateCheckResult(STATUS_ERROR, current_version, error=str(exc))


# --------------------------------------------------------------------------- install
def download_update(
    release: ReleaseInfo,
    reporter: Optional[ProgressReporter] = None,
    dest_dir: Optional[str] = None,
    download_hosts=GITHUB_DOWNLOAD_HOSTS,
) -> str:
    """Download the installer and verify its SHA-256. Returns the verified file path."""
    if not release.can_auto_install:
        raise ValueError("This release has no verifiable installer.")
    dest_dir = dest_dir or updates_dir()
    safe_name = os.path.basename(release.asset_name or "Mawj_Setup.exe")
    dest = os.path.join(dest_dir, f"{release.version}_{safe_name}")
    if reporter is not None:
        reporter.stage("stage_download_update", 1, 1, version=release.version)
    return download_file(
        release.asset_url,
        dest,
        allowed_host_suffixes=download_hosts,
        expected=ExpectedDigest("sha256", release.sha256, release.asset_size),
        reporter=reporter,
        max_bytes=MAX_INSTALLER_BYTES,
    )


def cleanup_old_updates(keep: Optional[str] = None):
    """Remove previously downloaded installers to free disk space."""
    folder = updates_dir()
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if keep and os.path.abspath(path) == os.path.abspath(keep):
            continue
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass


def current_install_dir() -> Optional[str]:
    """Folder of the installed app when running the packaged build, else None."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return None


def launch_installer(installer_path: str) -> subprocess.Popen:
    """Start the verified installer in update mode (it waits for Mawj to close)."""
    args = [installer_path, "--update", "--wait-pid", str(os.getpid())]
    install_dir = current_install_dir()
    if install_dir:
        args += ["--dir", install_dir]
    log.info("Launching installer %s", installer_path)
    return subprocess.Popen(args, close_fds=True)
