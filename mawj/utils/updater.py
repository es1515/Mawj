"""
Update Checker and Version Manager for Mawj (مَوْج)
Safely checks for new releases on GitHub in a background thread.
"""

import json
import urllib.request
import urllib.error
from typing import Tuple
from PyQt6.QtCore import QThread, pyqtSignal

from mawj.config import APP_VERSION, GITHUB_REPO_OWNER, GITHUB_REPO_NAME


def parse_version(v_str: str) -> Tuple[int, ...]:
    """Parse semver string like 'v1.2.3' or '1.0.0' into tuple of integers."""
    clean = v_str.strip().lstrip("vV")
    parts = []
    for p in clean.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    return tuple(parts) if parts else (0, 0, 0)


class UpdateCheckWorker(QThread):
    """Background thread to query GitHub releases without blocking the UI."""
    
    # has_update, latest_version, notes, download_url, error_msg
    checkFinished = pyqtSignal(bool, str, str, str, str)

    def __init__(self, owner: str = GITHUB_REPO_OWNER, repo: str = GITHUB_REPO_NAME):
        super().__init__()
        self.owner = owner
        self.repo = repo

    def run(self):
        url = f"https://api.github.com/repos/{self.owner}/{self.repo}/releases/latest"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"Mawj-Updater/{APP_VERSION}",
                "Accept": "application/vnd.github.v3+json"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    tag = data.get("tag_name", "").strip()
                    latest_v = tag.lstrip("vV") if tag else "1.0.0"
                    notes = data.get("body", "Bug fixes and performance improvements.")
                    html_url = data.get("html_url", f"https://github.com/{self.owner}/{self.repo}/releases")

                    # Check for direct exe asset if available
                    download_url = html_url
                    assets = data.get("assets", [])
                    for a in assets:
                        if a.get("name", "").endswith(".exe"):
                            download_url = a.get("browser_download_url", html_url)
                            break

                    curr_tuple = parse_version(APP_VERSION)
                    latest_tuple = parse_version(latest_v)

                    has_update = latest_tuple > curr_tuple
                    self.checkFinished.emit(has_update, latest_v, notes, download_url, "")
                else:
                    self.checkFinished.emit(False, APP_VERSION, "", "", f"HTTP {response.status}")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # 404 on /releases/latest means no newer release has been published yet.
                # Current running version is up-to-date!
                self.checkFinished.emit(False, APP_VERSION, "Initial official release.", "", "")
            else:
                self.checkFinished.emit(False, APP_VERSION, "", "", f"HTTP {e.code}: {e.reason}")
        except urllib.error.URLError as e:
            self.checkFinished.emit(False, APP_VERSION, "", "", str(e.reason))
        except Exception as e:
            self.checkFinished.emit(False, APP_VERSION, "", "", str(e))

