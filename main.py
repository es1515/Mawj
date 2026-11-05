"""
Mawj (مَوْج) - Main Application Entrypoint
Ultra-Fast Audio Visualizer & Subtitles Studio
"""

import sys
import os
import traceback

# 1. Critical Qt Plugin Environment Configuration for Frozen Executables
if getattr(sys, "frozen", False):
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    
    # Check potential plugin locations in PyInstaller bundle
    candidate_paths = [
        os.path.join(base_dir, "PyQt6", "Qt6", "plugins"),
        os.path.join(base_dir, "Qt6", "plugins"),
        os.path.join(base_dir, "plugins"),
        base_dir
    ]
    for p in candidate_paths:
        if os.path.exists(p):
            os.environ["QT_PLUGIN_PATH"] = p
            platforms_dir = os.path.join(p, "platforms")
            if os.path.exists(platforms_dir):
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_dir
            break

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon

from mawj.config import APP_NAME, APP_VERSION
from mawj.gui.main_window import MainWindow
from mawj.gui.theme import DARK_THEME_QSS
from mawj.utils.asset_helper import get_asset_path
from mawj.utils.font_loader import init_custom_fonts, get_english_font


def main():
    try:
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setApplicationVersion(APP_VERSION)
        app.setQuitOnLastWindowClosed(True)

        # Add library path explicitly to Qt runtime
        if getattr(sys, "frozen", False):
            base_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
            for p in [os.path.join(base_dir, "PyQt6", "Qt6", "plugins"), os.path.join(base_dir, "plugins")]:
                if os.path.exists(p):
                    QCoreApplication.addLibraryPath(p)

        # Safely locate icon without generating inside read-only/frozen temp dirs
        ico_path = get_asset_path("logo.ico")
        if os.path.exists(ico_path):
            app.setWindowIcon(QIcon(ico_path))

        # Apply modern Dark Glassmorphic stylesheet
        app.setStyleSheet(DARK_THEME_QSS)

        # Initialize embedded fonts and set default English font
        init_custom_fonts()
        app.setFont(get_english_font(10))

        window = MainWindow()
        window.show()

        sys.exit(app.exec())

    except Exception as exc:
        err_msg = traceback.format_exc()
        try:
            exe_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(__file__)
            log_path = os.path.join(exe_dir, "mawj_crash.log")
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(err_msg)
        except Exception:
            pass

        try:
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Icon.Critical)
            msg_box.setWindowTitle("Mawj - Error")
            msg_box.setText(f"An unexpected error occurred during startup:\n{exc}")
            msg_box.setDetailedText(err_msg)
            msg_box.exec()
        except Exception:
            print(err_msg, file=sys.stderr)

        sys.exit(1)


if __name__ == "__main__":
    main()
