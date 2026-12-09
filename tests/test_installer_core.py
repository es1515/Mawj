"""Tests for the installer engine: install location safety, upgrades and the uninstaller."""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "installer"))
import install_core as ic  # noqa: E402

import mawj  # noqa: E402


@pytest.mark.parametrize("chosen,expected_tail", [
    (r"C:\Users\me\AppData\Local\Programs\Mawj", r"Programs\Mawj"),
    (r"D:\Apps", r"D:\Apps\Mawj"),
    ("D:\\", r"D:\Mawj"),
    (r"C:\Users\me\Documents", r"Documents\Mawj"),
    (r"E:\tools\mawj", r"E:\tools\mawj"),
])
def test_install_dir_is_always_dedicated(chosen, expected_tail):
    result = ic.normalize_install_dir(chosen)
    assert result.lower().endswith(expected_tail.lower())
    assert os.path.basename(result).lower() == "mawj"


def test_uninstaller_never_recursively_deletes_install_root():
    install_dir = r"C:\Users\me\Apps\Mawj"
    script = ic.build_uninstaller_script(install_dir)
    assert f'rmdir /s /q "{install_dir}"' not in script
    assert f'rmdir /s /q "{install_dir}\\_internal"' in script
    assert f'del /f /q "{install_dir}\\Mawj.exe"' in script
    assert script.rstrip().endswith(f'rmdir "{install_dir}" 2>nul')  # non-recursive: fails if user files remain
    assert "chcp 65001" in script  # Unicode paths (Arabic usernames)


def test_uninstaller_escapes_percent_signs():
    script = ic.build_uninstaller_script(r"C:\100%\Mawj")
    assert r"C:\100%%\Mawj" in script


def _fake_payload(tmp_path):
    payload = tmp_path / "payload" / "Mawj"
    (payload / "_internal" / "sub").mkdir(parents=True)
    (payload / "Mawj.exe").write_bytes(b"MZ" + os.urandom(300_000))
    (payload / "_internal" / "lib.dll").write_bytes(os.urandom(200_000))
    (payload / "_internal" / "sub" / "data.bin").write_bytes(os.urandom(50_000))
    return payload


def test_copy_tree_reports_byte_progress(tmp_path):
    payload = _fake_payload(tmp_path)
    seen = []
    total = ic.copy_tree_with_progress(str(payload), str(tmp_path / "out"), lambda d, t: seen.append((d, t)))
    assert seen[-1] == (total, total)
    assert [d for d, _ in seen] == sorted(d for d, _ in seen)
    assert (tmp_path / "out" / "_internal" / "sub" / "data.bin").exists()


def test_install_and_upgrade_keep_user_files(tmp_path):
    payload = _fake_payload(tmp_path)
    target = tmp_path / "Programs"
    progress, status = [], []
    exe = ic.install(str(target), create_desktop=False, create_start_menu=False, register_app=False,
                     progress=progress.append, status=status.append, payload_dir=str(payload))
    install_dir = target / "Mawj"
    assert exe == str(install_dir / "Mawj.exe") and os.path.exists(exe)
    assert progress[-1] == 100 and progress == sorted(progress)
    info = json.loads((install_dir / "install_info.json").read_text(encoding="utf-8"))
    assert info["version"] == mawj.__version__ and info["publisher"] == "Eslam Ali"
    assert (install_dir / "uninstall.bat").exists()

    # A user file next to the app plus a stale file from an "old version"
    (install_dir / "my_video.mp4").write_bytes(b"user data")
    (install_dir / "_internal" / "stale_old.dll").write_bytes(b"old")

    ic.install(str(install_dir), create_desktop=False, create_start_menu=False, register_app=False,
               payload_dir=str(payload))
    assert (install_dir / "my_video.mp4").read_bytes() == b"user data"
    assert not (install_dir / "_internal" / "stale_old.dll").exists()


def test_missing_payload_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(ic, "resource_path", lambda rel: str(tmp_path / rel))
    with pytest.raises(ic.InstallError):
        ic.find_payload_dir()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch uninstaller")
def test_uninstaller_really_removes_only_owned_files(tmp_path):
    import subprocess
    payload = _fake_payload(tmp_path)
    ic.install(str(tmp_path / "Apps"), create_desktop=False, create_start_menu=False, register_app=False,
               payload_dir=str(payload))
    install_dir = tmp_path / "Apps" / "Mawj"
    (install_dir / "keep_me.txt").write_text("mine")
    # Installed without shortcuts/registration: must not touch this machine's real Mawj entries
    script = (install_dir / "uninstall.bat").read_text(encoding="utf-8")
    assert "Desktop" not in script and "Start Menu" not in script and "reg delete" not in script
    subprocess.run(["cmd", "/c", str(install_dir / "uninstall.bat")], capture_output=True, timeout=60)
    assert (install_dir / "keep_me.txt").read_text() == "mine"
    assert not (install_dir / "Mawj.exe").exists()
    assert not (install_dir / "_internal").exists()

    # Without user files the folder itself disappears
    os.remove(install_dir / "keep_me.txt")
    ic.install(str(tmp_path / "Apps"), create_desktop=False, create_start_menu=False, register_app=False,
               payload_dir=str(payload))
    script = (install_dir / "uninstall.bat").read_text(encoding="utf-8")
    assert "Desktop" not in script and "Start Menu" not in script and "reg delete" not in script
    subprocess.run(["cmd", "/c", str(install_dir / "uninstall.bat")], capture_output=True, timeout=60)
    assert not install_dir.exists()
    assert (tmp_path / "Apps").exists()


def test_uninstaller_only_removes_shortcuts_and_registry_it_created(tmp_path, monkeypatch):
    """A --no-shortcuts / --no-register copy must never delete the main install's entries."""
    payload = _fake_payload(tmp_path)
    monkeypatch.setattr(ic, "create_windows_shortcut", lambda *a, **k: None)
    monkeypatch.setattr(ic, "register_uninstall", lambda *a, **k: None)
    monkeypatch.setattr(ic, "desktop_shortcut_path", lambda: str(tmp_path / "Desktop" / "Mawj.lnk"))
    monkeypatch.setattr(ic, "start_menu_dir", lambda: str(tmp_path / "StartMenu" / "Mawj"))
    (tmp_path / "Desktop").mkdir()

    plain = tmp_path / "plain"
    ic.install(str(plain), create_desktop=False, create_start_menu=False, register_app=False, payload_dir=str(payload))
    script = (plain / "Mawj" / "uninstall.bat").read_text(encoding="utf-8")
    assert "Mawj.lnk" not in script and "StartMenu" not in script and "reg delete" not in script

    full = tmp_path / "full"
    ic.install(str(full), create_desktop=True, create_start_menu=True, register_app=True, payload_dir=str(payload))
    script = (full / "Mawj" / "uninstall.bat").read_text(encoding="utf-8")
    assert "Mawj.lnk" in script and "StartMenu" in script and "reg delete" in script

    # An in-app update re-runs the installer without shortcut options: ownership is kept
    ic.install(str(full / "Mawj"), create_desktop=False, create_start_menu=False, register_app=False,
               payload_dir=str(payload))
    script = (full / "Mawj" / "uninstall.bat").read_text(encoding="utf-8")
    assert "Mawj.lnk" in script and "StartMenu" in script and "reg delete" in script


def test_update_keeps_original_install_choices(tmp_path, monkeypatch):
    payload = _fake_payload(tmp_path)
    monkeypatch.setattr(ic, "create_windows_shortcut", lambda *a, **k: None)
    monkeypatch.setattr(ic, "register_uninstall", lambda *a, **k: None)
    monkeypatch.setattr(ic, "desktop_shortcut_path", lambda: str(tmp_path / "Desktop" / "Mawj.lnk"))
    monkeypatch.setattr(ic, "start_menu_dir", lambda: str(tmp_path / "StartMenu" / "Mawj"))

    portable = tmp_path / "portable"
    ic.install(str(portable), create_desktop=False, create_start_menu=False, register_app=False, payload_dir=str(payload))
    assert ic.update_choices(str(portable / "Mawj")) == {
        "create_desktop": False, "create_start_menu": False, "register_app": False}

    main = tmp_path / "main"
    ic.install(str(main), create_desktop=False, create_start_menu=True, register_app=True, payload_dir=str(payload))
    assert ic.update_choices(str(main)) == {
        "create_desktop": False, "create_start_menu": True, "register_app": True}

    # Legacy install (no ownership record): main install only if Windows lists it
    legacy = tmp_path / "legacy" / "Mawj"
    legacy.mkdir(parents=True)
    monkeypatch.setattr(ic, "registered_install_dir", lambda: str(legacy))
    assert ic.update_choices(str(legacy))["register_app"] is True
    monkeypatch.setattr(ic, "registered_install_dir", lambda: r"C:\somewhere\else\Mawj")
    assert ic.update_choices(str(legacy))["register_app"] is False
