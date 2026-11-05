"""
Build Script for Mawj (مَوْج) Standalone Windows Setup Installer (.exe)
Compiles installer/setup_wizard.py into dist/Mawj_Setup.exe with embedded payload.
Developed by: Eslam Ali (إسلام علي)
"""

import os
import sys
import subprocess
import shutil

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from mawj.utils.logo_generator import generate_assets


def build_installer():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    installer_script = os.path.join(root_dir, "installer", "setup_wizard.py")
    dist_dir = os.path.join(root_dir, "dist")
    assets_dir = os.path.join(root_dir, "mawj", "assets")
    target_exe = os.path.join(dist_dir, "Mawj.exe")

    print("\n=======================================================")
    print("   Building Mawj Official Windows Setup Installer      ")
    print("=======================================================\n")

    # 1. Ensure assets and icons exist
    _, ico_path = generate_assets(assets_dir)

    # 2. Check that Mawj.exe is built
    if not os.path.exists(target_exe):
        print("Mawj.exe not found in dist/. Building core application first...")
        build_exe_script = os.path.join(root_dir, "build_exe.py")
        res = subprocess.run([sys.executable, build_exe_script], cwd=root_dir)
        if res.returncode != 0 or not os.path.exists(target_exe):
            print("ERROR: Failed to build Mawj.exe payload!")
            return False

    print(f"Verified core application payload: {target_exe} ({os.path.getsize(target_exe) / (1024*1024):.1f} MB)")

    # 3. Clean temporary build artifacts
    build_dir = os.path.join(root_dir, "build_installer")
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir, ignore_errors=True)

    cairo_font = os.path.join(assets_dir, "fonts", "Cairo.ttf")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "Mawj_Setup",
        "--onefile",
        "--windowed",
        "--icon", ico_path,
        "--workpath", build_dir,
        "--specpath", build_dir,
        "--distpath", dist_dir,
        "--add-data", f"{target_exe}{os.path.pathsep}payload",
        "--add-data", f"{assets_dir}{os.path.pathsep}assets",
        "--add-data", f"{cairo_font}{os.path.pathsep}assets/fonts",
        "--collect-all", "PyQt6",
        "--noconfirm",
        installer_script
    ]

    print("\nRunning PyInstaller for Setup Installer...")
    res = subprocess.run(cmd, cwd=root_dir)

    if res.returncode == 0:
        installer_exe = os.path.join(dist_dir, "Mawj_Setup.exe")
        if os.path.exists(installer_exe):
            size_mb = os.path.getsize(installer_exe) / (1024 * 1024)
            print("\n=======================================================")
            print("SUCCESS: Mawj Official Windows Setup Installer Created!")
            print(f"Path: {installer_exe}")
            print(f"Size: {size_mb:.2f} MB")
            print("=======================================================\n")
            return True

    print("\nERROR: Failed to compile Mawj_Setup.exe!")
    return False


if __name__ == "__main__":
    success = build_installer()
    sys.exit(0 if success else 1)
