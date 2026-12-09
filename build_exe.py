"""
Build script for the Mawj (مَوْج) Windows application.

Produces a one-folder build in dist/Mawj/ (Mawj.exe + _internal/). One-folder
starts much faster than one-file (nothing is unpacked to %TEMP% on every
launch) and is what the installer ships. FFmpeg is bundled via imageio-ffmpeg,
and the executable carries Windows version metadata naming its author.

Usage:
    python build_exe.py            # verify, then build
    python build_exe.py --skip-verify

Copyright (c) 2026 Eslam Ali and Mawj Contributors. MIT License.
"""

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import mawj  # noqa: E402

ASSETS_DIR = os.path.join(ROOT, "mawj", "assets")
# Set MAWJ_BUILD_ROOT to put the (large) build outputs on another drive, e.g. F:\mawj-build
OUTPUT_ROOT = os.path.abspath(os.environ.get("MAWJ_BUILD_ROOT") or ROOT)
DIST_DIR = os.path.join(OUTPUT_ROOT, "dist")
BUILD_DIR = os.path.join(OUTPUT_ROOT, "build")


def ensure_assets():
    png = os.path.join(ASSETS_DIR, "logo.png")
    ico = os.path.join(ASSETS_DIR, "logo.ico")
    if not (os.path.exists(png) and os.path.exists(ico)):
        from mawj.utils.logo_generator import generate_assets
        generate_assets(ASSETS_DIR)
    return png, ico


def write_version_file(path: str, internal_name: str, description: str, original_filename: str):
    """Windows VERSIONINFO resource: shows author, copyright and version in file Properties."""
    nums = [int(p) for p in mawj.__version__.split("-")[0].split(".")[:3]]
    while len(nums) < 4:
        nums.append(0)
    ver_tuple = tuple(nums[:4])
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers={ver_tuple}, prodvers={ver_tuple}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Eslam Ali (Mawj Project)'),
      StringStruct('FileDescription', '{description}'),
      StringStruct('FileVersion', '{mawj.__version__}'),
      StringStruct('InternalName', '{internal_name}'),
      StringStruct('LegalCopyright', '{mawj.__copyright__}. MIT License.'),
      StringStruct('OriginalFilename', '{original_filename}'),
      StringStruct('ProductName', 'Mawj'),
      StringStruct('ProductVersion', '{mawj.__version__}'),
      StringStruct('Comments', 'Created by Eslam Ali - {mawj.__url__}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def build(skip_verify: bool = False) -> bool:
    if not skip_verify:
        from verify_pre_build import run_all_checks
        print("Running pre-build system verification...")
        if not run_all_checks():
            print("\nBUILD ABORTED: pre-build verification failed. Fix the issues before building.")
            return False

    _png, ico_path = ensure_assets()
    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    shutil.rmtree(os.path.join(DIST_DIR, "Mawj"), ignore_errors=True)
    os.makedirs(BUILD_DIR, exist_ok=True)

    version_file = os.path.join(BUILD_DIR, "mawj_version_info.txt")
    write_version_file(version_file, "Mawj", "Mawj - Audio Visualizer & AI Subtitles Studio", "Mawj.exe")

    sep = os.path.pathsep
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "Mawj",
        "--onedir",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--icon", ico_path,
        "--version-file", version_file,
        "--workpath", BUILD_DIR,
        "--specpath", BUILD_DIR,
        "--distpath", DIST_DIR,
        "--paths", ROOT,
        "--add-data", f"{ASSETS_DIR}{sep}mawj/assets",
        "--add-data", f"{ASSETS_DIR}{sep}assets",
        "--add-data", f"{os.path.join(ROOT, 'LICENSE')}{sep}.",
        "--add-data", f"{os.path.join(ROOT, 'THIRD_PARTY_NOTICES.md')}{sep}.",
        "--collect-all", "faster_whisper",
        "--collect-all", "ctranslate2",
        "--collect-data", "imageio_ffmpeg",
        "--hidden-import", "imageio_ffmpeg.binaries",
        "--hidden-import", "soundfile",
        "--hidden-import", "speech_recognition",
        "--exclude-module", "tkinter",
        "--exclude-module", "pytest",
        os.path.join(ROOT, "main.py"),
    ]

    print("\nRunning PyInstaller...")
    res = subprocess.run(cmd, cwd=ROOT)
    exe_path = os.path.join(DIST_DIR, "Mawj", "Mawj.exe")
    if res.returncode == 0 and os.path.exists(exe_path):
        total = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(os.path.dirname(exe_path)) for f in fs)
        print("\n==========================================")
        print(f"SUCCESS: Mawj {mawj.__version__} built")
        print(f"Path: {exe_path}")
        print(f"Folder size: {total / (1024 * 1024):.1f} MB")
        print("==========================================")
        return True

    print("\nPyInstaller build failed!")
    return False


if __name__ == "__main__":
    sys.exit(0 if build(skip_verify="--skip-verify" in sys.argv) else 1)
