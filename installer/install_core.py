"""
Installation engine for the Mawj (مَوْج) Windows setup wizard.

Kept free of any GUI code so it can be unit-tested and driven from the
command line (silent / update mode).

Safety rules enforced here:
* Mawj is always installed into a folder named "Mawj" — choosing "D:\\Apps"
  installs to "D:\\Apps\\Mawj". The installer never takes over an arbitrary
  folder the user picked.
* The uninstaller only deletes files and folders the installer itself created
  (Mawj.exe, the _internal runtime folder, icons, metadata) and then removes
  the install folder only if it is empty. User files placed next to Mawj are
  never deleted.
* Upgrades replace the application runtime cleanly so stale DLLs from older
  versions cannot linger, and wait for a running Mawj to close first.

Copyright (c) 2026 Eslam Ali and Mawj Contributors. MIT License.
"""

import ctypes
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from typing import Callable, List, Optional, Tuple

APP_DIR_NAME = "Mawj"
APP_EXE_NAME = "Mawj.exe"
RUNTIME_DIR_NAME = "_internal"
INFO_FILE = "install_info.json"
UNINSTALLER_NAME = "uninstall.bat"
UNINSTALL_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Mawj"
OWNED_FILES = (APP_EXE_NAME, "logo.ico", "logo.png", INFO_FILE, "LICENSE.txt", "THIRD_PARTY_NOTICES.md")
DISPLAY_NAME = "Mawj - Audio Visualizer & Subtitles Studio"
PUBLISHER = "Eslam Ali"

ProgressFn = Callable[[int], None]
StatusFn = Callable[[str], None]


class InstallError(RuntimeError):
    pass


def project_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_version() -> str:
    try:
        import mawj
        return mawj.__version__
    except ImportError:
        root = project_root()
        if root not in sys.path:
            sys.path.insert(0, root)
        import mawj
        return mawj.__version__


def resource_path(relative: str) -> str:
    """Absolute path to a bundled resource (PyInstaller) or the project tree (dev)."""
    base = getattr(sys, "_MEIPASS", None) or project_root()
    return os.path.join(base, relative)


def default_install_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Programs", APP_DIR_NAME)


def normalize_install_dir(path: str) -> str:
    """Make the path absolute and make sure Mawj gets its own dedicated 'Mawj' folder."""
    path = os.path.abspath(os.path.expandvars(os.path.expanduser((path or "").strip().strip('"'))))
    if not path or os.path.basename(path.rstrip("\\/")).lower() != APP_DIR_NAME.lower():
        path = os.path.join(path, APP_DIR_NAME)
    return path


def find_payload_dir() -> str:
    """Locate the onedir application build to install (bundled payload or local dist)."""
    for rel in ("payload/Mawj", "dist/Mawj"):
        candidate = resource_path(rel)
        if os.path.isfile(os.path.join(candidate, APP_EXE_NAME)):
            return candidate
    raise InstallError("The Mawj application files are missing from this installer (payload not found).")


def wait_for_process_exit(pid: Optional[int], timeout: float = 60.0) -> bool:
    """Wait for the running Mawj (that launched an update) to exit."""
    if not pid or sys.platform != "win32":
        return True
    SYNCHRONIZE = 0x00100000
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, int(pid))
    if not handle:
        return True  # Already gone
    try:
        return kernel32.WaitForSingleObject(handle, int(timeout * 1000)) == 0
    finally:
        kernel32.CloseHandle(handle)


def _retry(action: Callable[[], None], what: str, timeout: float = 30.0):
    deadline = time.monotonic() + timeout
    while True:
        try:
            action()
            return
        except FileNotFoundError:
            return
        except PermissionError as exc:
            if time.monotonic() > deadline:
                raise InstallError(f"{what} is in use. Please close Mawj and try again.") from exc
            time.sleep(0.5)


def remove_previous_runtime(install_dir: str):
    """Delete only the files a previous Mawj installation owns."""
    runtime = os.path.join(install_dir, RUNTIME_DIR_NAME)
    if os.path.isdir(runtime):
        _retry(lambda: shutil.rmtree(runtime), "The previous Mawj version")
    exe = os.path.join(install_dir, APP_EXE_NAME)
    if os.path.exists(exe):
        _retry(lambda: os.remove(exe), APP_EXE_NAME)


def list_payload_files(payload_dir: str) -> List[Tuple[str, int]]:
    files = []
    for root, _dirs, names in os.walk(payload_dir):
        for name in names:
            full = os.path.join(root, name)
            files.append((os.path.relpath(full, payload_dir), os.path.getsize(full)))
    return files


def copy_tree_with_progress(src_dir: str, dest_dir: str, progress: Optional[Callable[[int, int], None]] = None):
    """Copy every file from src_dir to dest_dir, reporting (copied_bytes, total_bytes)."""
    files = list_payload_files(src_dir)
    total = sum(size for _, size in files) or 1
    copied = 0
    buf = 1024 * 1024
    for rel, _size in files:
        src = os.path.join(src_dir, rel)
        dst = os.path.join(dest_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(src, "rb") as fin, open(dst, "wb") as fout:
            while True:
                chunk = fin.read(buf)
                if not chunk:
                    break
                fout.write(chunk)
                copied += len(chunk)
                if progress:
                    progress(copied, total)
        shutil.copystat(src, dst, follow_symlinks=False)
    if progress:
        progress(total, total)
    return total


def _vbs_quote(value: str) -> str:
    return value.replace('"', '""')


def create_windows_shortcut(target_exe: str, lnk_path: str, icon_path: str = "", description: str = ""):
    """Create a .lnk via Windows Script Host. The script is UTF-16 so non-English paths work."""
    lines = [
        'Set oWS = WScript.CreateObject("WScript.Shell")',
        f'Set oLink = oWS.CreateShortcut("{_vbs_quote(lnk_path)}")',
        f'oLink.TargetPath = "{_vbs_quote(target_exe)}"',
        f'oLink.WorkingDirectory = "{_vbs_quote(os.path.dirname(target_exe))}"',
        f'oLink.Description = "{_vbs_quote(description)}"',
    ]
    if icon_path and os.path.exists(icon_path):
        lines.append(f'oLink.IconLocation = "{_vbs_quote(icon_path)}, 0"')
    lines.append("oLink.Save")

    import tempfile
    fd, tmp_vbs = tempfile.mkstemp(suffix=".vbs", prefix="mawj_shortcut_")
    os.close(fd)
    try:
        with open(tmp_vbs, "w", encoding="utf-16") as f:  # UTF-16 with BOM
            f.write("\r\n".join(lines) + "\r\n")
        subprocess.run(
            ["cscript", "//Nologo", tmp_vbs], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    finally:
        try:
            os.remove(tmp_vbs)
        except OSError:
            pass


def desktop_shortcut_path() -> str:
    return os.path.join(os.path.expanduser("~"), "Desktop", "Mawj.lnk")


def start_menu_dir() -> str:
    return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", APP_DIR_NAME)


def _bat_escape(path: str) -> str:
    return path.replace("%", "%%")


def build_uninstaller_script(
    install_dir: str,
    remove_desktop_shortcut: bool = False,
    remove_start_menu: bool = False,
    unregister: bool = False,
) -> str:
    """
    Uninstaller that removes only Mawj-owned items. The install folder itself is
    removed with a non-recursive rmdir, which Windows refuses if anything else
    (e.g. the user's own files) is still inside.

    Shortcuts and the Windows "Installed apps" entry live in shared locations, so
    they are only removed when *this* installation created them: uninstalling a
    second (portable / test / --no-shortcuts) copy never breaks the main install.
    """
    d = _bat_escape(install_dir)
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "title Uninstalling Mawj",
        "echo Removing Mawj...",
    ]
    if remove_desktop_shortcut:
        lnk = _bat_escape(desktop_shortcut_path())
        lines.append(f'if exist "{lnk}" del /f /q "{lnk}"')
    if remove_start_menu:
        menu = _bat_escape(start_menu_dir())
        lines.append(f'if exist "{menu}" rmdir /s /q "{menu}"')
    if unregister:
        lines.append(f'reg delete "HKCU\\{UNINSTALL_REG_KEY}" /f >nul 2>&1')
    lines.append(f'if exist "{d}\\{RUNTIME_DIR_NAME}" rmdir /s /q "{d}\\{RUNTIME_DIR_NAME}"')
    for name in OWNED_FILES:
        lines.append(f'if exist "{d}\\{name}" del /f /q "{d}\\{name}"')
    lines += [
        "echo Mawj has been uninstalled. Your own files and exported videos were not touched.",
        'cd /d "%TEMP%"',
        f'(goto) 2>nul & del /f /q "%~f0" & rmdir "{d}" 2>nul',
    ]
    return "\r\n".join(lines) + "\r\n"


def write_uninstaller(install_dir: str, **owned) -> str:
    path = os.path.join(install_dir, UNINSTALLER_NAME)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(build_uninstaller_script(install_dir, **owned))
    return path


def read_install_info(install_dir: str) -> dict:
    try:
        with open(os.path.join(install_dir, INFO_FILE), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def update_choices(install_dir: str) -> dict:
    """
    Options for an in-place update: keep exactly what the original installation chose,
    so updating a portable / no-shortcut copy never adds shortcuts or takes over the
    Windows "Installed apps" entry of another installation.
    """
    install_dir = normalize_install_dir(install_dir)
    owns = read_install_info(install_dir).get("owns")
    if isinstance(owns, dict):
        return {
            "create_desktop": bool(owns.get("desktop_shortcut")),
            "create_start_menu": bool(owns.get("start_menu")),
            "register_app": bool(owns.get("registered")),
        }
    # Installed by an older Mawj installer (no ownership record): it is the main install
    # only if Windows lists it as such.
    registered = registered_install_dir()
    is_main = bool(registered) and os.path.normcase(os.path.abspath(registered)) == os.path.normcase(install_dir)
    return {"create_desktop": is_main, "create_start_menu": is_main, "register_app": is_main}


def dir_size_kb(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total // 1024


def register_uninstall(install_dir: str, exe_path: str, uninstaller: str, version: str):
    """Register Mawj under Windows 'Installed apps' (per-user, no admin rights)."""
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_KEY) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, DISPLAY_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, PUBLISHER)
        winreg.SetValueEx(key, "Comments", 0, winreg.REG_SZ, "Created by Eslam Ali • Mawj Contributors • MIT License")
        winreg.SetValueEx(key, "URLInfoAbout", 0, winreg.REG_SZ, "https://github.com/es1515/Mawj")
        winreg.SetValueEx(key, "HelpLink", 0, winreg.REG_SZ, "https://github.com/es1515/Mawj/issues")
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, install_dir)
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, exe_path)
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninstaller}"')
        winreg.SetValueEx(key, "QuietUninstallString", 0, winreg.REG_SZ, f'"{uninstaller}"')
        winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, dir_size_kb(install_dir))
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)


def registered_install_dir() -> Optional[str]:
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_KEY) as key:
            value, _ = winreg.QueryValueEx(key, "InstallLocation")
            return value or None
    except OSError:
        return None


def install(
    dest_dir: str,
    create_desktop: bool = True,
    create_start_menu: bool = True,
    register_app: bool = True,
    progress: Optional[ProgressFn] = None,
    status: Optional[StatusFn] = None,
    texts: Optional[dict] = None,
    payload_dir: Optional[str] = None,
    wait_pid: Optional[int] = None,
) -> str:
    """Install (or upgrade) Mawj. Returns the path of the installed Mawj.exe."""
    texts = texts or {}
    progress = progress or (lambda _p: None)
    status = status or (lambda _s: None)
    version = get_version()
    install_dir = normalize_install_dir(dest_dir)
    payload = payload_dir or find_payload_dir()

    status(texts.get("status_prep", "Preparing installation directory..."))
    progress(2)
    if wait_pid:
        wait_for_process_exit(wait_pid)
    os.makedirs(install_dir, exist_ok=True)
    # What an earlier install into this same folder created (kept across upgrades)
    previous = read_install_info(install_dir).get("owns") or {}
    remove_previous_runtime(install_dir)
    progress(8)

    status(texts.get("status_copy", "Copying application files..."))
    copy_tree_with_progress(payload, install_dir, lambda done, total: progress(8 + int(80 * done / total)))

    status(texts.get("status_assets", "Setting up icons..."))
    for name in ("logo.ico", "logo.png"):
        for rel in (f"mawj/assets/{name}", f"assets/{name}"):
            src = resource_path(rel)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(install_dir, name))
                break
    for name, rel in (("LICENSE.txt", "LICENSE"), ("THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md")):
        src = resource_path(rel)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(install_dir, name))
    progress(90)

    exe_path = os.path.join(install_dir, APP_EXE_NAME)
    ico_path = os.path.join(install_dir, "logo.ico")
    owns = {
        "desktop_shortcut": bool(previous.get("desktop_shortcut")),
        "start_menu": bool(previous.get("start_menu")),
        "registered": bool(previous.get("registered")) or bool(register_app),
    }
    status(texts.get("status_shortcuts", "Creating shortcuts..."))
    if create_desktop and os.path.isdir(os.path.dirname(desktop_shortcut_path())):
        create_windows_shortcut(exe_path, desktop_shortcut_path(), ico_path, DISPLAY_NAME)
        owns["desktop_shortcut"] = True
    if create_start_menu:
        os.makedirs(start_menu_dir(), exist_ok=True)
        create_windows_shortcut(exe_path, os.path.join(start_menu_dir(), "Mawj.lnk"), ico_path, DISPLAY_NAME)
        owns["start_menu"] = True
    progress(95)

    uninstaller = write_uninstaller(
        install_dir,
        remove_desktop_shortcut=owns["desktop_shortcut"],
        remove_start_menu=owns["start_menu"],
        unregister=owns["registered"],
    )
    if register_app:
        status(texts.get("status_registry", "Registering application in Windows..."))
        register_uninstall(install_dir, exe_path, uninstaller, version)

    with open(os.path.join(install_dir, INFO_FILE), "w", encoding="utf-8") as f:
        json.dump({
            "app": "Mawj", "version": version, "publisher": PUBLISHER,
            "installed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "owns": owns,
        }, f, indent=2)

    progress(100)
    status(texts.get("status_done", "Installation finished successfully!"))
    return exe_path
