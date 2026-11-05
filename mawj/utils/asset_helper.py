"""
Asset Path Helper for Mawj (مَوْج)
Handles locating assets cleanly whether in development or packaged PyInstaller onefile.
"""

import os
import sys


def get_asset_path(filename: str) -> str:
    """Find absolute path to an asset file in dev or frozen executable."""
    candidates = []
    
    # 1. PyInstaller frozen temporary extraction directory
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = getattr(sys, "_MEIPASS")
        candidates.append(os.path.join(meipass, "mawj", "assets", filename))
        candidates.append(os.path.join(meipass, "assets", filename))
        candidates.append(os.path.join(meipass, filename))

    # 2. Local project paths
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(root_dir, "assets", filename))
    candidates.append(os.path.join(root_dir, "mawj", "assets", filename))

    # 3. Executable directory
    exe_dir = os.path.dirname(sys.executable)
    candidates.append(os.path.join(exe_dir, "mawj", "assets", filename))
    candidates.append(os.path.join(exe_dir, "assets", filename))

    for p in candidates:
        if os.path.exists(p):
            return p

    # Fallback default
    return candidates[0] if candidates else filename

