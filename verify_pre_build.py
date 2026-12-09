"""
Pre-Build System Verification Script for Mawj (مَوْج)
Runs end-to-end automated checks on all tools, engines, GUI components,
visualizers, and configurations before compilation.
"""

import sys
import os
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MAWJ_DISABLE_UPDATE_CHECK", "1")
import tempfile
import numpy as np

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Color helpers for terminal output
GREEN = "\033[92m"
CYAN = "\033[96m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

checks_passed = 0
checks_total = 0


def log_check(name: str, passed: bool, detail: str = ""):
    global checks_passed, checks_total
    checks_total += 1
    if passed:
        checks_passed += 1
        status = f"{GREEN}[PASS]{RESET}"
    else:
        status = f"{RED}[FAIL]{RESET}"
    detail_str = f" - {detail}" if detail else ""
    print(f" {status} {BOLD}{name}{RESET}{detail_str}")
    if not passed:
        print(f"      {RED}Error details: {detail}{RESET}")


def run_all_checks() -> bool:
    print(f"\n{CYAN}{BOLD}======================================================================{RESET}")
    print(f"{CYAN}{BOLD}   فحص شامل لنظام وأدوات ووظائف تطبيق (مَوْج | Mawj) قبل البناء   {RESET}")
    print(f"{CYAN}{BOLD}======================================================================{RESET}\n")

    # Initialize QApplication first for all GUI/QPainter operations
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    # 1. Environment & Dependencies
    print(f"{BOLD}1. فحص البيئة والمكتبات الأساسية (Environment & Core Libs):{RESET}")
    try:
        import PyQt6.QtWidgets
        import PyQt6.QtMultimedia
        import numpy
        import scipy
        import soundfile
        import PIL
        import speech_recognition
        _ = (PyQt6.QtWidgets, PyQt6.QtMultimedia, numpy, scipy, soundfile, PIL, speech_recognition)
        log_check("استيراد جميع المكتبات الأساسية (PyQt6, NumPy, SciPy, SoundFile, PIL, STT)", True)
    except Exception as e:
        log_check("استيراد جميع المكتبات الأساسية", False, str(e))

    # Check FFmpeg (bundled via imageio-ffmpeg; no system install required)
    try:
        from mawj.utils.ffmpeg import get_ffmpeg_exe, ffmpeg_version
        log_check("التحقق من توفر FFmpeg المدمج مع البرنامج", bool(ffmpeg_version()), get_ffmpeg_exe())
    except Exception as e:
        log_check("التحقق من توفر FFmpeg المدمج مع البرنامج", False, str(e))

    # Version consistency (single source of truth)
    try:
        import mawj
        from mawj.config import APP_VERSION
        log_check(f"توحيد رقم الإصدار من مصدر واحد (v{mawj.__version__})", APP_VERSION == mawj.__version__)
    except Exception as e:
        log_check("توحيد رقم الإصدار", False, str(e))

    # 2. Assets & Branding
    print(f"\n{BOLD}2. فحص الهوية والرموز والأصول (Brand Assets & Logo):{RESET}")
    try:
        from mawj.utils.logo_generator import generate_assets
        from mawj.utils.asset_helper import get_asset_path
        assets_dir = os.path.join(os.path.dirname(__file__), "mawj", "assets")
        if not os.path.exists(os.path.join(assets_dir, "logo.ico")):
            generate_assets(assets_dir)
        ico_ok = os.path.exists(get_asset_path("logo.ico"))
        png_ok = os.path.exists(get_asset_path("logo.png"))
        log_check("توليد وتوفر أيقونة وشعار البرنامج (PNG & Multi-Res ICO)", ico_ok and png_ok)
    except Exception as e:
        log_check("توليد وتوفر أيقونة وشعار البرنامج", False, str(e))

    # 3. Audio & Video Engine
    print(f"\n{BOLD}3. فحص محرك معالجة الصوت والفيديو (Audio & Video Engines):{RESET}")
    try:
        from mawj.core.audio_processor import AudioProcessor
        from mawj.core.video_engine import VideoEngine
        from mawj.config import VisualizerSettings, SubtitleSettings

        # Create synthetic audio
        sr = 44100
        duration = 1.5
        t = np.linspace(0, duration, int(sr * duration), endpoint=False)
        audio = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        temp_wav = os.path.join(tempfile.gettempdir(), "test_prebuild.wav")
        import soundfile as sf
        sf.write(temp_wav, audio, sr)

        proc = AudioProcessor()
        loaded = proc.load_file(temp_wav)
        log_check("تحميل وقراءة ملفات الصوت واستخراج الخصائص", loaded and proc.duration > 1.0)

        # FFT Spectrum
        spectrum = proc.get_spectrum_at_time(0.5, num_bars=48)
        log_check("حساب تحويل فورييه السريع والتنعيم اللوغاريتمي (FFT Spectrum)", len(spectrum) == 48 and np.max(spectrum) > 0)

        # Frame rendering
        v_engine = VideoEngine()
        vis_set = VisualizerSettings()
        sub_set = SubtitleSettings()
        frame = v_engine.render_frame_to_image(640, 360, 0.5, spectrum, vis_set, sub_set, None)
        log_check("معالجة وتصيير إطار فيديو متكامل (Composite QImage Frame)", frame is not None and frame.width() == 640)

        if os.path.exists(temp_wav):
            os.remove(temp_wav)
    except Exception as e:
        log_check("محرك الصوت والفيديو", False, str(e))

    # 4. Visualizers Check
    print(f"\n{BOLD}4. فحص جميع أشكال الموجات السبعة (Waveform Styles):{RESET}")
    try:
        from mawj.visualizers import get_visualizer
        from mawj.config import WAVEFORM_STYLES
        from PyQt6.QtGui import QImage, QPainter, QColor
        from PyQt6.QtCore import QRectF

        test_img = QImage(300, 150, QImage.Format.Format_ARGB32_Premultiplied)
        for s_id, name_en, name_ar in WAVEFORM_STYLES:
            vis = get_visualizer(s_id)
            test_img.fill(0)
            painter = QPainter(test_img)
            vis.render(painter, QRectF(10, 10, 280, 130), np.linspace(0.1, 0.8, 32), [QColor("#00F2FE"), QColor("#9B51E0")], 0.8, 0.0)
            painter.end()
            log_check(f"محرك الموجة: {name_ar} ({name_en})", vis is not None)
    except Exception as e:
        log_check("فحص أشكال الموجات", False, str(e))

    # 5. Subtitle Engine & Windows Fonts
    print(f"\n{BOLD}5. فحص محرك الترجمة وخطوط ويندوز (Subtitles & Fonts):{RESET}")
    try:
        from mawj.core.subtitle_engine import SubtitleEngine
        from mawj.utils.font_loader import get_available_fonts

        fonts = get_available_fonts()
        log_check(f"استعراض خطوط نظام ويندوز المثبتة ({len(fonts)} خط مكتشف)", len(fonts) > 0)

        sub_engine = SubtitleEngine()
        sub_engine.add_item(0.0, 2.5, "Mawj Subtitle Test")
        assert sub_engine.get_subtitle_at(1.0) is not None
        log_check("إضافة واستعلام مقاطع الترجمة الزمنية بدقة", True)

        # SRT Export/Import
        tmp_srt = os.path.join(tempfile.gettempdir(), "test_prebuild.srt")
        sub_engine.export_srt(tmp_srt)
        sub_engine2 = SubtitleEngine()
        count = sub_engine2.import_srt(tmp_srt)
        log_check("تصدير واستيراد ملفات SRT بدقة كاملة", count == 1 and sub_engine2.items[0].text == "Mawj Subtitle Test")
        if os.path.exists(tmp_srt):
            os.remove(tmp_srt)
    except Exception as e:
        log_check("محرك الترجمة والخطوط", False, str(e))

    # 6. GUI, Custom Title Bar & Non-native Dropdowns
    print(f"\n{BOLD}6. فحص واجهة المستخدم، شريط العنوان المخصص، والقوائم المنسدلة (GUI & Custom UI):{RESET}")
    try:
        from mawj.gui.main_window import MainWindow

        win = MainWindow()
        log_check("إنشاء وبناء النافذة الرئيسية (MainWindow)", win is not None)

        # Check custom title bar
        has_title_bar = (win.title_bar is not None and win.title_bar.btn_close is not None)
        log_check("شريط العنوان المخصص الجديد (Custom Frameless Title Bar)", has_title_bar)

        # Check modern custom dropdowns
        c1 = win.panel_controls.combo_style.__class__.__name__ == "ModernComboBox"
        c2 = win.panel_subtitles.combo_font.__class__.__name__ == "ModernComboBox"
        c3 = win.panel_export.combo_aspect.__class__.__name__ == "ModernComboBox"
        log_check("القوائم المنسدلة بتصميم مميز غير افتراضي (ModernComboBox)", c1 and c2 and c3)

        # Bilingual Toggle
        win.set_language("en")
        en_ok = (win.current_lang == "en")
        win.set_language("ar")
        ar_ok = (win.current_lang == "ar")
        log_check("دعم التبديل اللحظي بين العربية والانجليزية (RTL/LTR)", en_ok and ar_ok)
    except Exception as e:
        log_check("فحص واجهة المستخدم", False, str(e))

    # 7. Pytest Full Automated Test Suite
    print(f"\n{BOLD}7. تشغيل حزمة الاختبارات الآلية الشاملة (Pytest Suite):{RESET}")
    try:
        res = subprocess.run(
            [sys.executable, "-m", "pytest", "tests", "-q"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        passed = (res.returncode == 0)
        output_summary = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else ""
        log_check("اجتياز جميع اختبارات المشروع المؤتمتة بدون أخطاء أو تحذيرات", passed, output_summary)
    except Exception as e:
        log_check("تشغيل حزمة الاختبارات الآلية", False, str(e))

    # Summary
    print(f"\n{CYAN}{BOLD}======================================================================{RESET}")
    if checks_passed == checks_total:
        print(f"{GREEN}{BOLD}   النتيجة النهائية: نجاح جميع الفحوصات ({checks_passed}/{checks_total}) بنسبة 100%!   {RESET}")
        print(f"{GREEN}{BOLD}   النظام جاهز تماماً لعملية البناء والتجميع كملف تنفيذي (Mawj.exe).   {RESET}")
        print(f"{CYAN}{BOLD}======================================================================{RESET}\n")
        return True
    else:
        print(f"{RED}{BOLD}   النتيجة: فشل {checks_total - checks_passed} من أصل {checks_total} فحوصات.   {RESET}")
        print(f"{CYAN}{BOLD}======================================================================{RESET}\n")
        return False


if __name__ == "__main__":
    success = run_all_checks()
    sys.exit(0 if success else 1)
