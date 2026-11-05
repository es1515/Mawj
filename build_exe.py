"""
Build Script for Mawj (مَوْج) Standalone Windows Executable (.exe)
Uses PyInstaller to bundle the application, assets, icons, Qt plugins, and dependencies.
"""

import os
import sys
import subprocess
import shutil

from mawj.utils.logo_generator import generate_assets
from verify_pre_build import run_all_checks


def build():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(root_dir, "mawj", "assets")
    
    # 1. Run Pre-Build Full System Verification First
    print("Running Pre-Build System Verification...")
    if not run_all_checks():
        print("\nBUILD ABORTED: Pre-build verification failed! Fix the issues before building.")
        return False

    # 2. Ensure assets and icons are generated
    print("Generating brand assets...")
    png_path, ico_path = generate_assets(assets_dir)
    print(f"Icon: {ico_path}")

    # 3. PyInstaller command
    dist_dir = os.path.join(root_dir, "dist")
    build_dir = os.path.join(root_dir, "build")

    # Clean previous build artifacts
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir, ignore_errors=True)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "Mawj",
        "--onefile",
        "--windowed",
        "--icon", ico_path,
        "--add-data", f"{assets_dir}{os.path.pathsep}mawj/assets",
        "--add-data", f"{assets_dir}{os.path.pathsep}assets",
        "--collect-all", "PyQt6",
        "--collect-all", "faster_whisper",
        "--collect-all", "ctranslate2",
        "--hidden-import", "soundfile",
        "--hidden-import", "numpy",
        "--hidden-import", "scipy",
        "--hidden-import", "speech_recognition",
        "--hidden-import", "faster_whisper",
        "--hidden-import", "ctranslate2",
        "--noconfirm",
        "main.py"
    ]

    print("\nRunning PyInstaller...")
    print(" ".join(cmd))
    res = subprocess.run(cmd, cwd=root_dir)

    if res.returncode == 0:
        exe_path = os.path.join(dist_dir, "Mawj.exe")
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print("\n==========================================")
            print("SUCCESS: Standalone executable created!")
            print(f"Path: {exe_path}")
            print(f"Size: {size_mb:.2f} MB")
            print("==========================================")
            return True
    
    print("\nPyInstaller build failed!")
    return False


if __name__ == "__main__":
    success = build()
    sys.exit(0 if success else 1)
