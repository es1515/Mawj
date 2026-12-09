"""
Mawj (مَوْج) - Main Application Entrypoint
Ultra-Fast Audio Visualizer & Subtitles Studio

Copyright (c) 2026 Eslam Ali and Mawj Contributors. MIT License.

Command line:
    Mawj.exe                         Start the studio.
    Mawj.exe --version               Print the version and exit.
    Mawj.exe --self-test [--output report.json]
                                     Verify the packaged build (FFmpeg, AI engine,
                                     rendering) without opening any window. Used by
                                     CI on every release build.
"""

import json
import os
import sys
import traceback

# 1. Critical Qt Plugin Environment Configuration for Frozen Executables
if getattr(sys, "frozen", False):
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    for p in (
        os.path.join(base_dir, "PyQt6", "Qt6", "plugins"),
        os.path.join(base_dir, "Qt6", "plugins"),
        os.path.join(base_dir, "plugins"),
        base_dir,
    ):
        if os.path.exists(p):
            os.environ["QT_PLUGIN_PATH"] = p
            platforms_dir = os.path.join(p, "platforms")
            if os.path.exists(platforms_dir):
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_dir
            break

import mawj  # noqa: E402  (lightweight: metadata only)


def _arg_value(name: str):
    if name in sys.argv:
        idx = sys.argv.index(name)
        if idx + 1 < len(sys.argv):
            return sys.argv[idx + 1]
    return None


def run_self_test() -> int:
    """Headless health check of a build. Writes a JSON report and returns an exit code."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    report = {"version": mawj.__version__, "frozen": bool(getattr(sys, "frozen", False)), "checks": {}}

    def check(name, fn):
        try:
            report["checks"][name] = {"ok": True, "detail": fn()}
        except Exception as exc:
            report["checks"][name] = {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}

    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv[:1])

    def _ffmpeg():
        from mawj.utils.ffmpeg import ffmpeg_version, get_ffmpeg_exe
        return f"{get_ffmpeg_exe()} | {ffmpeg_version()}"

    def _render():
        import numpy as np
        import soundfile as sf
        from mawj.config import ExportSettings, SubtitleSettings, VisualizerSettings
        from mawj.core.audio_processor import AudioProcessor
        from mawj.core.video_engine import VideoEngine
        from mawj.utils.paths import new_temp_path

        wav = new_temp_path(".wav")
        t = np.linspace(0, 1.0, 44100, endpoint=False)
        sf.write(wav, (0.4 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), 44100)
        proc = AudioProcessor()
        proc.load_file(wav)
        out = new_temp_path(".mp4")
        ok = VideoEngine().render_video(proc, VisualizerSettings(), SubtitleSettings(), None,
                                        ExportSettings(width=320, height=180, fps=30), out)
        size = os.path.getsize(out) if os.path.exists(out) else 0
        if not ok or size == 0:
            raise RuntimeError("render produced no output")
        return f"{size} bytes"

    def _whisper():
        import ctranslate2
        import faster_whisper
        return f"faster-whisper {faster_whisper.__version__}, ctranslate2 {ctranslate2.__version__}"

    def _gui():
        from mawj.gui.main_window import MainWindow
        win = MainWindow()
        win.close()
        return "MainWindow constructed"

    def _fonts():
        from PyQt6.QtGui import QFont, QFontInfo, QFontMetrics
        from mawj.utils.font_loader import UI_FONT_FAMILY, init_custom_fonts
        family = init_custom_fonts()
        if family != UI_FONT_FAMILY or QFontInfo(QFont(family, 12)).family() != UI_FONT_FAMILY:
            raise RuntimeError(f"bundled interface font not loaded (got {family!r})")
        if not all(QFontMetrics(QFont(family, 12)).inFont(ch) for ch in "مَوْج Mawj"):
            raise RuntimeError("interface font is missing Arabic or Latin glyphs")
        return family

    check("ffmpeg", _ffmpeg)
    check("render", _render)
    check("whisper_engine", _whisper)
    check("fonts", _fonts)
    check("gui", _gui)
    report["ok"] = all(c["ok"] for c in report["checks"].values())
    del app

    output = _arg_value("--output")
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(text)
    if sys.stdout is not None:
        try:
            print(text)
        except Exception:
            pass
    return 0 if report["ok"] else 1


def main():
    if "--version" in sys.argv:
        if sys.stdout is not None:
            print(mawj.__version__)
        return 0

    if "--self-test" in sys.argv:
        os.environ.setdefault("MAWJ_DISABLE_UPDATE_CHECK", "1")
    from mawj.utils.logging_setup import setup_logging
    log_path = setup_logging()

    if "--self-test" in sys.argv:
        return run_self_test()

    import logging
    log = logging.getLogger("mawj")
    log.info("Starting Mawj %s (frozen=%s)", mawj.__version__, bool(getattr(sys, "frozen", False)))

    from PyQt6.QtWidgets import QApplication, QMessageBox

    try:
        from PyQt6.QtCore import QCoreApplication
        from PyQt6.QtGui import QIcon

        from mawj.config import APP_NAME, APP_VERSION
        from mawj.gui.main_window import MainWindow
        from mawj.gui.theme import DARK_THEME_QSS
        from mawj.utils.asset_helper import get_asset_path
        from mawj.utils.font_loader import init_custom_fonts, get_ui_font

        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setOrganizationName("Mawj")
        app.setApplicationVersion(APP_VERSION)
        app.setQuitOnLastWindowClosed(True)

        # Add library path explicitly to Qt runtime
        if getattr(sys, "frozen", False):
            base_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
            for p in [os.path.join(base_dir, "PyQt6", "Qt6", "plugins"), os.path.join(base_dir, "plugins")]:
                if os.path.exists(p):
                    QCoreApplication.addLibraryPath(p)

        ico_path = get_asset_path("logo.ico")
        if os.path.exists(ico_path):
            app.setWindowIcon(QIcon(ico_path))

        # Apply modern Dark Glassmorphic stylesheet
        app.setStyleSheet(DARK_THEME_QSS)

        # Initialize embedded fonts and set default English font
        init_custom_fonts()
        app.setFont(get_ui_font(10))

        window = MainWindow()
        window.show()
        return app.exec()

    except Exception as exc:
        err_msg = traceback.format_exc()
        log.critical("Fatal startup error\n%s", err_msg)
        try:
            if QApplication.instance() is None:
                QApplication(sys.argv)
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Icon.Critical)
            msg_box.setWindowTitle("Mawj - Error")
            msg_box.setText(f"An unexpected error occurred during startup:\n{exc}\n\nLog file:\n{log_path}")
            msg_box.setDetailedText(err_msg)
            msg_box.exec()
        except Exception:
            if sys.stderr is not None:
                print(err_msg, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
