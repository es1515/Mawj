"""
Build script for the Mawj (مَوْج) Windows Setup installer.

Bundles the one-folder app build (dist/Mawj/) as the payload of
dist/Mawj_Setup.exe, a branded bilingual setup wizard that also supports
--silent and --update modes (used by the in-app updater).

Copyright (c) 2026 Eslam Ali and Mawj Contributors. MIT License.
"""

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import mawj  # noqa: E402
from build_exe import BUILD_DIR, DIST_DIR, ensure_assets, write_version_file  # noqa: E402


def build_installer(skip_verify: bool = False) -> bool:
    installer_script = os.path.join(ROOT, "installer", "setup_wizard.py")
    dist_dir = DIST_DIR
    assets_dir = os.path.join(ROOT, "mawj", "assets")
    payload_dir = os.path.join(dist_dir, "Mawj")

    print("\n=======================================================")
    print(f"   Building Mawj {mawj.__version__} Windows Setup Installer")
    print("=======================================================\n")

    _png, ico_path = ensure_assets()

    if not os.path.isfile(os.path.join(payload_dir, "Mawj.exe")):
        print("dist/Mawj/ not found. Building the application first...")
        cmd = [sys.executable, os.path.join(ROOT, "build_exe.py")]
        if skip_verify:
            cmd.append("--skip-verify")
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            print("ERROR: Failed to build the application payload!")
            return False

    build_dir = os.path.join(os.path.dirname(BUILD_DIR), "build_installer")
    shutil.rmtree(build_dir, ignore_errors=True)
    os.makedirs(build_dir, exist_ok=True)
    version_file = os.path.join(build_dir, "setup_version_info.txt")
    write_version_file(version_file, "Mawj_Setup", "Mawj Setup", "Mawj_Setup.exe")

    sep = os.path.pathsep
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "Mawj_Setup",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--icon", ico_path,
        "--version-file", version_file,
        "--workpath", build_dir,
        "--specpath", build_dir,
        "--distpath", dist_dir,
        "--paths", ROOT,
        "--paths", os.path.join(ROOT, "installer"),
        "--add-data", f"{payload_dir}{sep}payload/Mawj",
        "--add-data", f"{assets_dir}{sep}assets",
        "--add-data", f"{os.path.join(ROOT, 'LICENSE')}{sep}.",
        "--add-data", f"{os.path.join(ROOT, 'THIRD_PARTY_NOTICES.md')}{sep}.",
        "--exclude-module", "tkinter",
        "--exclude-module", "numpy",
        "--exclude-module", "faster_whisper",
        "--exclude-module", "ctranslate2",
        installer_script,
    ]

    print("\nRunning PyInstaller for Setup Installer...")
    res = subprocess.run(cmd, cwd=ROOT)
    installer_exe = os.path.join(dist_dir, "Mawj_Setup.exe")
    if res.returncode == 0 and os.path.exists(installer_exe):
        print("\n=======================================================")
        print("SUCCESS: Mawj Windows Setup Installer created!")
        print(f"Path: {installer_exe}")
        print(f"Size: {os.path.getsize(installer_exe) / (1024 * 1024):.1f} MB")
        print("=======================================================\n")
        return True

    print("\nERROR: Failed to compile Mawj_Setup.exe!")
    return False


if __name__ == "__main__":
    sys.exit(0 if build_installer(skip_verify="--skip-verify" in sys.argv) else 1)
