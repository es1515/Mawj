"""Tests for the secure update checker and installer download."""

import hashlib
import json
import os

import pytest

import mawj
from mawj.config import APP_VERSION
from mawj.core.tasks import ProgressReporter
from mawj.utils import updater
from mawj.utils.downloader import IntegrityError

SETUP = os.urandom(512 * 1024)
SETUP_SHA = hashlib.sha256(SETUP).hexdigest()


def test_version_ordering():
    pv = updater.parse_version
    assert pv("v1.2.3") == (1, 2, 3, 1)
    assert pv("1.2") == (1, 2, 0, 1)
    assert updater.is_newer("1.10.0", "1.9.9")
    assert updater.is_newer("v2.0.0", "1.99.99")
    assert not updater.is_newer("1.2.0", "1.2.0")
    assert not updater.is_newer("1.2.0-beta.1", "1.2.0")   # pre-release < final
    assert updater.is_newer("1.2.0", "1.2.0-rc.1")
    assert not updater.is_newer("garbage", "1.0.0")


def _release_json(base, version="9.9.9", with_digest=True, asset_name="Mawj_Setup_v9.9.9.exe", sums=None):
    asset = {
        "name": asset_name,
        "size": len(SETUP),
        "browser_download_url": f"{base}/download/{asset_name}",
    }
    if with_digest:
        asset["digest"] = f"sha256:{SETUP_SHA}"
    assets = [asset]
    if sums is not None:
        assets.append({"name": "SHA256SUMS.txt", "size": len(sums), "browser_download_url": f"{base}/download/SHA256SUMS.txt"})
    return {"tag_name": f"v{version}", "body": "## New\n- Faster", "html_url": "https://github.com/es1515/Mawj/releases/tag/v9.9.9",
            "draft": False, "prerelease": False, "assets": assets}


def _check(base):
    return updater.check_for_update(current_version="1.2.0", api_base=base,
                                    api_hosts=("127.0.0.1",), download_hosts=("127.0.0.1",), timeout=5)


def test_update_available_with_github_digest(http_server, allow_local_http):
    base, routes = http_server
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(_release_json(base)).encode()
    res = _check(base)
    assert res.status == updater.STATUS_UPDATE and res.has_update
    assert res.release.version == "9.9.9"
    assert res.release.sha256 == SETUP_SHA and res.release.can_auto_install


def test_checksum_from_sha256sums_file(http_server, allow_local_http):
    base, routes = http_server
    sums = f"{SETUP_SHA}  Mawj_Setup_v9.9.9.exe\n{'a' * 64}  Mawj_v9.9.9_portable.zip\n"
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(
        _release_json(base, with_digest=False, sums=sums)).encode()
    routes.files["/download/SHA256SUMS.txt"] = sums.encode()
    res = _check(base)
    assert res.release.sha256 == SETUP_SHA


def test_release_without_checksum_is_not_auto_installable(http_server, allow_local_http):
    base, routes = http_server
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(_release_json(base, with_digest=False)).encode()
    res = _check(base)
    assert res.has_update and not res.release.can_auto_install


def test_unrelated_exe_assets_are_ignored(http_server, allow_local_http):
    base, routes = http_server
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(
        _release_json(base, asset_name="totally_legit_tool.exe")).encode()
    res = _check(base)
    assert res.release.asset_url is None and not res.release.can_auto_install


def test_same_version_is_up_to_date(http_server, allow_local_http):
    base, routes = http_server
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(_release_json(base, version="1.2.0")).encode()
    assert _check(base).status == updater.STATUS_UP_TO_DATE


@pytest.mark.parametrize("code,status", [(404, updater.STATUS_NO_RELEASES), (403, updater.STATUS_RATE_LIMITED),
                                         (500, updater.STATUS_ERROR)])
def test_http_errors_map_to_statuses(http_server, allow_local_http, code, status):
    base, routes = http_server
    routes.status["/repos/es1515/Mawj/releases/latest"] = code
    res = _check(base)
    assert res.status == status and not res.has_update


def test_offline_is_an_error_not_a_crash():
    res = updater.check_for_update(api_base="https://127.0.0.1:1", api_hosts=("127.0.0.1",), timeout=2)
    assert res.status == updater.STATUS_ERROR


def test_api_host_allow_list_is_enforced():
    res = updater.check_for_update(api_base="https://evil.example")
    assert res.status == updater.STATUS_ERROR


def test_download_update_verifies_sha256(tmp_path, http_server, allow_local_http):
    base, routes = http_server
    routes.files["/repos/es1515/Mawj/releases/latest"] = json.dumps(_release_json(base)).encode()
    routes.files["/download/Mawj_Setup_v9.9.9.exe"] = SETUP
    release = _check(base).release
    stages = []
    rep = ProgressReporter(on_stage=stages.append, min_interval=0)
    path = updater.download_update(release, rep, dest_dir=str(tmp_path), download_hosts=("127.0.0.1",))
    assert open(path, "rb").read() == SETUP
    assert stages[0].key == "stage_download_update" and stages[0].params["version"] == "9.9.9"

    # Tampered file on the server -> rejected, nothing left behind
    routes.files["/download/Mawj_Setup_v9.9.9.exe"] = SETUP[:-1] + b"X"
    os.remove(path)
    with pytest.raises(IntegrityError):
        updater.download_update(release, None, dest_dir=str(tmp_path), download_hosts=("127.0.0.1",))
    assert not os.listdir(tmp_path)


def test_app_version_has_single_source():
    assert APP_VERSION == mawj.__version__
    assert updater.parse_version(mawj.__version__)[-1] == 1
