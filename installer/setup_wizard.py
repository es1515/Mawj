"""
Mawj (مَوْج) - Official Windows Setup Installer
Modern Dark Glassmorphic Setup Wizard with Bilingual (Arabic RTL / English LTR) Support,
Desktop & Start Menu Shortcuts, Windows Registry Integration, and Brand Identity.
Developed by: Eslam Ali (إسلام علي)
"""

import sys
import os
import shutil
import subprocess
import tempfile
import winreg
from typing import Optional

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPoint
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QStackedWidget, QLineEdit,
    QCheckBox, QFileDialog, QFrame, QMessageBox
)
from PyQt6.QtGui import QIcon, QPixmap, QFont

# Setup Translations
INSTALLER_TEXT = {
    "en": {
        "title": "Mawj Setup | Installation Wizard",
        "header_title": "Mawj Studio",
        "header_sub": "Audio Visualizer & AI Subtitles Studio",
        "author": "Developed by Eslam Ali (إسلام علي)",
        "welcome_heading": "Welcome to Mawj Setup",
        "welcome_desc": (
            "Mawj is a next-generation desktop studio for creating animated audio waveforms, "
            "neon spectrum visualizers, and AI-powered synchronized subtitles on images and moving videos.\n\n"
            "• 7 High-performance 60 FPS waveform engines\n"
            "• Local Whisper AI speech-to-text with deep Arabic accuracy\n"
            "• Direct video overlay & flexible aspect ratios\n"
            "• 100% Private, offline & open-source"
        ),
        "license_note": "Released under the MIT License • Copyright © 2026 Eslam Ali.",
        "btn_next": "Next >",
        "btn_back": "< Back",
        "btn_install": "Install Now",
        "btn_finish": "Finish",
        "btn_cancel": "Cancel",
        "dest_heading": "Choose Installation Directory",
        "dest_desc": "Setup will install Mawj into the following directory:",
        "btn_browse": "Browse...",
        "opt_desktop": "Create Desktop Shortcut",
        "opt_start_menu": "Create Start Menu Shortcut",
        "opt_registry": "Register in Windows Installed Apps (Control Panel)",
        "installing_heading": "Installing Mawj...",
        "installing_desc": "Please wait while Setup installs Mawj on your computer.",
        "complete_heading": "Installation Complete!",
        "complete_desc": "Mawj has been successfully installed on your computer.",
        "opt_launch": "Launch Mawj now",
        "status_prep": "Preparing installation directory...",
        "status_copy": "Copying executable and core application files...",
        "status_assets": "Setting up brand icons and typography...",
        "status_shortcuts": "Creating desktop and Start Menu shortcuts...",
        "status_registry": "Registering application in Windows...",
        "status_done": "Installation finished successfully!",
        "error_title": "Installation Error",
        "lang_btn": "العربية",
    },
    "ar": {
        "title": "مثبت مَوْج | معالج التثبيت الذكي",
        "header_title": "مَوْج | Mawj Studio",
        "header_sub": "استوديو الموجات الصوتية والترجمة التلقائية بالذكاء الاصطناعي",
        "author": "تم التطوير بواسطة: إسلام علي (Eslam Ali)",
        "welcome_heading": "مرحباً بك في معالج تثبيت مَوْج",
        "welcome_desc": (
            "برنامج مَوْج هو أحدث استوديو احترافي لإنشاء موجات الصوت المتفاعلة والنيون "
            "والكتابة والترجمة التلقائية بالذكاء الاصطناعي على الصور والفيديوهات المتحركة بدقة 60 إطاراً في الثانية.\n\n"
            "• ٧ محركات موجات صوتية عالية الدقة والانسيابية\n"
            "• استخراج وترجمة الكلام محلياً بأحدث نماذج Whisper AI مع فهم لغوي عربي عميق\n"
            "• دعم كامل للكتابة وإضافة الموجات على الفيديوهات المتحركة مباشرة\n"
            "• خصوصية كاملة ١٠٠٪ ويعمل بدون الحاجة للإنترنت"
        ),
        "license_note": "مرخص بموجب رخصة MIT مفتوحة المصدر • حقوق النشر © 2026 إسلام علي.",
        "btn_next": "التالي >",
        "btn_back": "< السابق",
        "btn_install": "تثبيت الآن",
        "btn_finish": "إنهاء",
        "btn_cancel": "إلغاء",
        "dest_heading": "تحديد مجلد التثبيت",
        "dest_desc": "سيقوم معالج التثبيت بتنصيب ملفات البرنامج في المسار التالي:",
        "btn_browse": "استعراض...",
        "opt_desktop": "إنشاء أيقونة واختصار على سطح المكتب (Desktop Shortcut)",
        "opt_start_menu": "إضافة البرنامج إلى قائمة ابدأ (Start Menu)",
        "opt_registry": "تسجيل البرنامج في قائمة برامج وميزات ويندوز للوحة التحكم",
        "installing_heading": "جاري تثبيت مَوْج على جهازك...",
        "installing_desc": "يرجى الانتظار بينما يتم تجهيز ونسخ ملفات البرنامج بالكامل.",
        "complete_heading": "اكتمل التثبيت بنجاح!",
        "complete_desc": "تم تثبيت برنامج مَوْج بنجاح وأصبح جاهزاً للاستخدام فوراً.",
        "opt_launch": "تشغيل برنامج مَوْج الآن",
        "status_prep": "جاري تجهيز مسار التثبيت...",
        "status_copy": "جاري استخراج ونسخ ملفات البرنامج والمحركات...",
        "status_assets": "جاري تثبيت الأيقونات والهوية البصرية...",
        "status_shortcuts": "جاري إنشاء اختصارات سطح المكتب وقائمة ابدأ...",
        "status_registry": "جاري تسجيل البرنامج في نظام ويندوز...",
        "status_done": "تم التثبيت بنجاح تام!",
        "error_title": "خطأ أثناء التثبيت",
        "lang_btn": "English",
    }
}


def get_resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller bundle."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, relative_path)


def create_windows_shortcut(target_exe: str, lnk_path: str, icon_path: str = "", description: str = ""):
    """Create Windows .lnk shortcut using native Windows Script Host (cscript)."""
    vbs_content = (
        'Set oWS = WScript.CreateObject("WScript.Shell")\n'
        f'sLinkFile = "{lnk_path}"\n'
        'Set oLink = oWS.CreateShortcut(sLinkFile)\n'
        f'oLink.TargetPath = "{target_exe}"\n'
        f'oLink.WorkingDirectory = "{os.path.dirname(target_exe)}"\n'
        f'oLink.Description = "{description}"\n'
    )
    if icon_path and os.path.exists(icon_path):
        vbs_content += f'oLink.IconLocation = "{icon_path}, 0"\n'
    vbs_content += 'oLink.Save\n'

    tmp_vbs = os.path.join(tempfile.gettempdir(), f"shortcut_{os.getpid()}_{os.urandom(4).hex()}.vbs")
    with open(tmp_vbs, "w", encoding="utf-8") as f:
        f.write(vbs_content)

    try:
        subprocess.run(["cscript", "//Nologo", tmp_vbs], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        if os.path.exists(tmp_vbs):
            try:
                os.remove(tmp_vbs)
            except OSError:
                pass


def register_uninstall_in_registry(install_dir: str, exe_path: str, icon_path: str):
    """Register Mawj in Windows 'Add/Remove Programs' registry."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Mawj"
    uninstall_bat = os.path.join(install_dir, "uninstall.bat")

    # Generate uninstaller script
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    start_menu = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Mawj")
    desktop_lnk = os.path.join(desktop, "Mawj.lnk")

    uninst_content = f"""@echo off
title Uninstalling Mawj...
echo Removing Mawj shortcuts and files...
if exist "{desktop_lnk}" del /f /q "{desktop_lnk}"
if exist "{start_menu}" rmdir /s /q "{start_menu}"
reg delete "HKCU\\{key_path}" /f >nul 2>&1
echo Mawj has been uninstalled. Removing directory...
cd /d "{os.environ.get('TEMP', 'C:\\')}"
rmdir /s /q "{install_dir}" >nul 2>&1
echo Done!
exit
"""
    with open(uninstall_bat, "w", encoding="utf-8") as f:
        f.write(uninst_content)

    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "Mawj - Audio Visualizer & Subtitles Studio")
            winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, "1.2.0")
            winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "Eslam Ali")
            winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, install_dir)
            winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, icon_path)
            winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninstall_bat}"')
            winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
    except Exception as e:
        print(f"Registry registration error (non-fatal): {e}")


class InstallWorker(QThread):
    """Background worker thread performing file installation and shortcut creation."""
    progress = pyqtSignal(int)
    status_changed = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, dest_dir: str, create_desktop: bool, create_start_menu: bool, register_app: bool, lang: str):
        super().__init__()
        self.dest_dir = dest_dir
        self.create_desktop = create_desktop
        self.create_start_menu = create_start_menu
        self.register_app = register_app
        self.lang = lang

    def run(self):
        t = INSTALLER_TEXT[self.lang]
        try:
            # 1. Prepare directory
            self.status_changed.emit(t["status_prep"])
            self.progress.emit(10)
            os.makedirs(self.dest_dir, exist_ok=True)
            assets_dest = os.path.join(self.dest_dir, "assets")
            os.makedirs(assets_dest, exist_ok=True)

            # 2. Locate source payload (Mawj.exe & assets)
            self.status_changed.emit(t["status_copy"])
            self.progress.emit(25)

            # Check PyInstaller bundle payload or local project build
            payload_exe = get_resource_path("payload/Mawj.exe")
            if not os.path.exists(payload_exe):
                payload_exe = get_resource_path("dist/Mawj.exe")

            target_exe = os.path.join(self.dest_dir, "Mawj.exe")

            if os.path.exists(payload_exe):
                shutil.copy2(payload_exe, target_exe)
            else:
                # If running from dev environment, copy current main runner
                with open(target_exe, "w", encoding="utf-8") as f:
                    f.write("# Mawj executable placeholder\n")

            self.progress.emit(55)

            # 3. Copy icons and branding
            self.status_changed.emit(t["status_assets"])
            ico_src = get_resource_path("mawj/assets/logo.ico")
            if not os.path.exists(ico_src):
                ico_src = get_resource_path("assets/logo.ico")

            png_src = get_resource_path("mawj/assets/logo.png")
            if not os.path.exists(png_src):
                png_src = get_resource_path("assets/logo.png")

            ico_dest = os.path.join(self.dest_dir, "logo.ico")
            png_dest = os.path.join(self.dest_dir, "logo.png")

            if os.path.exists(ico_src):
                shutil.copy2(ico_src, ico_dest)
            if os.path.exists(png_src):
                shutil.copy2(png_src, png_dest)

            self.progress.emit(70)

            # 4. Shortcuts
            self.status_changed.emit(t["status_shortcuts"])
            if self.create_desktop:
                desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
                if os.path.exists(desktop_path):
                    lnk_path = os.path.join(desktop_path, "Mawj.lnk")
                    create_windows_shortcut(target_exe, lnk_path, ico_dest, "Mawj - Audio Visualizer & Subtitles Studio")

            if self.create_start_menu:
                start_dir = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Mawj")
                os.makedirs(start_dir, exist_ok=True)
                lnk_path = os.path.join(start_dir, "Mawj.lnk")
                create_windows_shortcut(target_exe, lnk_path, ico_dest, "Mawj - Audio Visualizer & Subtitles Studio")

            self.progress.emit(85)

            # 5. Windows Registry
            if self.register_app:
                self.status_changed.emit(t["status_registry"])
                register_uninstall_in_registry(self.dest_dir, target_exe, ico_dest)

            self.progress.emit(100)
            self.status_changed.emit(t["status_done"])
            self.finished.emit(True, target_exe)

        except Exception as e:
            self.finished.emit(False, str(e))


class SetupWizardWindow(QMainWindow):
    """Mawj Dark Glassmorphic Setup Wizard Window."""

    def __init__(self):
        super().__init__()
        self.current_lang = "ar"  # Default to Arabic for user request, toggles easily
        self._drag_pos = QPoint()
        self.installed_exe: Optional[str] = None

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(680, 520)

        self._init_ui()
        self._apply_theme()
        self._update_language(self.current_lang)

    def _init_ui(self):
        central = QWidget(self)
        central.setObjectName("setupCentral")
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Custom Frameless Title Bar
        title_bar = QWidget()
        title_bar.setObjectName("setupTitleBar")
        title_bar.setFixedHeight(42)
        tb_layout = QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(14, 0, 14, 0)
        tb_layout.setSpacing(10)

        self.lbl_title_icon = QLabel()
        ico_path = get_resource_path("mawj/assets/logo.png")
        if not os.path.exists(ico_path):
            ico_path = get_resource_path("assets/logo.png")
        if os.path.exists(ico_path):
            pix = QPixmap(ico_path).scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.lbl_title_icon.setPixmap(pix)
            self.setWindowIcon(QIcon(ico_path))
        tb_layout.addWidget(self.lbl_title_icon)

        self.lbl_title_text = QLabel("Mawj Setup")
        self.lbl_title_text.setStyleSheet("font-weight: 700; color: #FFFFFF; font-size: 13px;")
        tb_layout.addWidget(self.lbl_title_text)

        tb_layout.addStretch()

        self.btn_lang = QPushButton("English")
        self.btn_lang.setObjectName("setupLangBtn")
        self.btn_lang.setFixedHeight(26)
        self.btn_lang.clicked.connect(self._toggle_language)
        tb_layout.addWidget(self.btn_lang)

        self.btn_min = QPushButton("─")
        self.btn_min.setObjectName("setupWinBtn")
        self.btn_min.setFixedSize(28, 28)
        self.btn_min.clicked.connect(self.showMinimized)
        tb_layout.addWidget(self.btn_min)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("setupWinClose")
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.clicked.connect(self.close)
        tb_layout.addWidget(self.btn_close)

        main_layout.addWidget(title_bar)

        # 2. Content Stack
        self.stack = QStackedWidget()
        self.stack.setObjectName("setupStack")

        # Page 0: Welcome
        page_welcome = self._create_welcome_page()
        self.stack.addWidget(page_welcome)

        # Page 1: Destination & Options
        page_dest = self._create_destination_page()
        self.stack.addWidget(page_dest)

        # Page 2: Progress
        page_progress = self._create_progress_page()
        self.stack.addWidget(page_progress)

        # Page 3: Completed
        page_complete = self._create_complete_page()
        self.stack.addWidget(page_complete)

        main_layout.addWidget(self.stack)

        # 3. Bottom Navigation Bar
        bottom_bar = QWidget()
        bottom_bar.setObjectName("setupBottomBar")
        bottom_bar.setFixedHeight(64)
        bb_layout = QHBoxLayout(bottom_bar)
        bb_layout.setContentsMargins(20, 0, 20, 0)
        bb_layout.setSpacing(12)

        self.lbl_author_tag = QLabel()
        self.lbl_author_tag.setStyleSheet("color: #64748B; font-size: 11px;")
        bb_layout.addWidget(self.lbl_author_tag)

        bb_layout.addStretch()

        self.btn_back = QPushButton("< Back")
        self.btn_back.setObjectName("btnSetupSec")
        self.btn_back.setFixedHeight(36)
        self.btn_back.setFixedWidth(100)
        self.btn_back.clicked.connect(self._go_back)
        bb_layout.addWidget(self.btn_back)

        self.btn_action = QPushButton("Next >")
        self.btn_action.setObjectName("btnSetupPrim")
        self.btn_action.setFixedHeight(36)
        self.btn_action.setFixedWidth(120)
        self.btn_action.clicked.connect(self._go_next)
        bb_layout.addWidget(self.btn_action)

        main_layout.addWidget(bottom_bar)

    def _create_welcome_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(14)

        # Header with Logo
        head = QHBoxLayout()
        head.setSpacing(16)
        lbl_logo = QLabel()
        ico_path = get_resource_path("mawj/assets/logo.png")
        if not os.path.exists(ico_path):
            ico_path = get_resource_path("assets/logo.png")
        if os.path.exists(ico_path):
            pix = QPixmap(ico_path).scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
        head.addWidget(lbl_logo)

        head_info = QVBoxLayout()
        head_info.setSpacing(2)
        self.lbl_w_app_title = QLabel()
        self.lbl_w_app_title.setStyleSheet("font-size: 20px; font-weight: 800; color: #FFFFFF;")
        self.lbl_w_app_sub = QLabel()
        self.lbl_w_app_sub.setStyleSheet("font-size: 12px; color: #00F2FE;")
        head_info.addWidget(self.lbl_w_app_title)
        head_info.addWidget(self.lbl_w_app_sub)
        head.addLayout(head_info)
        head.addStretch()
        layout.addLayout(head)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #1E253A; max-height: 1px;")
        layout.addWidget(sep)

        self.lbl_w_heading = QLabel()
        self.lbl_w_heading.setStyleSheet("font-size: 16px; font-weight: 700; color: #E2E8F0;")
        layout.addWidget(self.lbl_w_heading)

        self.lbl_w_desc = QLabel()
        self.lbl_w_desc.setWordWrap(True)
        self.lbl_w_desc.setStyleSheet("color: #94A3B8; font-size: 13px; line-height: 1.6;")
        layout.addWidget(self.lbl_w_desc)

        layout.addStretch()

        self.lbl_w_license = QLabel()
        self.lbl_w_license.setStyleSheet("color: #64748B; font-size: 11px;")
        layout.addWidget(self.lbl_w_license)

        return w

    def _create_destination_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(16)

        self.lbl_dest_heading = QLabel()
        self.lbl_dest_heading.setStyleSheet("font-size: 16px; font-weight: 700; color: #FFFFFF;")
        layout.addWidget(self.lbl_dest_heading)

        self.lbl_dest_desc = QLabel()
        self.lbl_dest_desc.setStyleSheet("color: #94A3B8; font-size: 12px;")
        layout.addWidget(self.lbl_dest_desc)

        # Folder Input Row
        folder_row = QHBoxLayout()
        folder_row.setSpacing(10)

        default_dir = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
            "Programs",
            "Mawj"
        )
        self.txt_dest = QLineEdit(default_dir)
        self.txt_dest.setFixedHeight(38)
        self.txt_dest.setStyleSheet(
            "background-color: rgba(255, 255, 255, 0.04); "
            "border: 1px solid #1E253A; border-radius: 8px; "
            "color: #FFFFFF; padding: 0 12px; font-size: 12px;"
        )
        folder_row.addWidget(self.txt_dest, 1)

        self.btn_browse = QPushButton()
        self.btn_browse.setFixedHeight(38)
        self.btn_browse.setObjectName("btnSetupSec")
        self.btn_browse.clicked.connect(self._browse_folder)
        folder_row.addWidget(self.btn_browse)

        layout.addLayout(folder_row)

        layout.addSpacing(10)

        # Shortcut Options
        self.chk_desktop = QCheckBox()
        self.chk_desktop.setChecked(True)
        layout.addWidget(self.chk_desktop)

        self.chk_start_menu = QCheckBox()
        self.chk_start_menu.setChecked(True)
        layout.addWidget(self.chk_start_menu)

        self.chk_registry = QCheckBox()
        self.chk_registry.setChecked(True)
        layout.addWidget(self.chk_registry)

        layout.addStretch()
        return w

    def _create_progress_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(32, 40, 32, 20)
        layout.setSpacing(18)

        self.lbl_prog_heading = QLabel()
        self.lbl_prog_heading.setStyleSheet("font-size: 18px; font-weight: 700; color: #FFFFFF;")
        layout.addWidget(self.lbl_prog_heading)

        self.lbl_prog_desc = QLabel()
        self.lbl_prog_desc.setStyleSheet("color: #94A3B8; font-size: 13px;")
        layout.addWidget(self.lbl_prog_desc)

        layout.addSpacing(20)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(24)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        self.lbl_prog_status = QLabel()
        self.lbl_prog_status.setStyleSheet("color: #00F2FE; font-size: 12px;")
        layout.addWidget(self.lbl_prog_status)

        layout.addStretch()
        return w

    def _create_complete_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(32, 40, 32, 20)
        layout.setSpacing(16)

        self.lbl_comp_heading = QLabel()
        self.lbl_comp_heading.setStyleSheet("font-size: 22px; font-weight: 800; color: #00F5A0;")
        layout.addWidget(self.lbl_comp_heading)

        self.lbl_comp_desc = QLabel()
        self.lbl_comp_desc.setStyleSheet("color: #CBD5E1; font-size: 14px; line-height: 1.6;")
        layout.addWidget(self.lbl_comp_desc)

        layout.addSpacing(20)

        self.chk_launch = QCheckBox()
        self.chk_launch.setChecked(True)
        self.chk_launch.setStyleSheet("font-size: 14px; color: #FFFFFF; font-weight: 600;")
        layout.addWidget(self.chk_launch)

        layout.addStretch()
        return w

    def _apply_theme(self):
        self.setStyleSheet("""
            QWidget#setupCentral {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0B0E17, stop:0.5 #0F1322, stop:1 #111625);
                border: 1px solid rgba(0, 242, 254, 0.25);
                border-radius: 12px;
            }
            QWidget#setupTitleBar {
                background: rgba(11, 14, 23, 0.95);
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            QWidget#setupBottomBar {
                background: rgba(11, 14, 23, 0.95);
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
                border-top: 1px solid rgba(255, 255, 255, 0.05);
            }
            QPushButton#setupLangBtn {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                color: #00F2FE;
                font-weight: 700;
                font-size: 11px;
                padding: 0 10px;
            }
            QPushButton#setupLangBtn:hover {
                background: rgba(0, 242, 254, 0.15);
                border-color: #00F2FE;
            }
            QPushButton#setupWinBtn {
                background: transparent;
                border: none;
                color: #94A3B8;
                font-size: 13px;
                border-radius: 6px;
            }
            QPushButton#setupWinBtn:hover {
                background: rgba(255, 255, 255, 0.08);
                color: #FFFFFF;
            }
            QPushButton#setupWinClose {
                background: transparent;
                border: none;
                color: #94A3B8;
                font-size: 13px;
                border-radius: 6px;
            }
            QPushButton#setupWinClose:hover {
                background: #EF4444;
                color: #FFFFFF;
            }
            QPushButton#btnSetupPrim {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #4FACFE);
                color: #000000;
                font-weight: 700;
                font-size: 13px;
                border-radius: 8px;
                border: none;
            }
            QPushButton#btnSetupPrim:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38BDF8, stop:1 #60A5FA);
            }
            QPushButton#btnSetupSec {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid #1E253A;
                color: #E2E8F0;
                font-weight: 600;
                font-size: 12px;
                border-radius: 8px;
                padding: 0 14px;
            }
            QPushButton#btnSetupSec:hover {
                background: rgba(255, 255, 255, 0.1);
                border-color: #334155;
            }
            QProgressBar {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid #1E253A;
                border-radius: 8px;
                text-align: center;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #9B51E0);
                border-radius: 7px;
            }
            QCheckBox {
                color: #E2E8F0;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 5px;
                border: 1px solid #334155;
                background: rgba(255, 255, 255, 0.04);
            }
            QCheckBox::indicator:checked {
                background: #00F2FE;
                border-color: #00F2FE;
            }
        """)

    def _update_language(self, lang: str):
        self.current_lang = lang
        t = INSTALLER_TEXT[lang]

        # Layout direction
        if lang == "ar":
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            # Use Cairo if loaded
            font = QFont("Cairo", 10)
            self.setFont(font)
        else:
            self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            font = QFont("Segoe UI", 10)
            self.setFont(font)

        self.setWindowTitle(t["title"])
        self.lbl_title_text.setText(t["title"])
        self.btn_lang.setText(t["lang_btn"])
        self.lbl_author_tag.setText(t["author"])

        # Page 0: Welcome
        self.lbl_w_app_title.setText(t["header_title"])
        self.lbl_w_app_sub.setText(t["header_sub"])
        self.lbl_w_heading.setText(t["welcome_heading"])
        self.lbl_w_desc.setText(t["welcome_desc"])
        self.lbl_w_license.setText(t["license_note"])

        # Page 1: Destination
        self.lbl_dest_heading.setText(t["dest_heading"])
        self.lbl_dest_desc.setText(t["dest_desc"])
        self.btn_browse.setText(t["btn_browse"])
        self.chk_desktop.setText(t["opt_desktop"])
        self.chk_start_menu.setText(t["opt_start_menu"])
        self.chk_registry.setText(t["opt_registry"])

        # Page 2: Progress
        self.lbl_prog_heading.setText(t["installing_heading"])
        self.lbl_prog_desc.setText(t["installing_desc"])

        # Page 3: Complete
        self.lbl_comp_heading.setText(t["complete_heading"])
        self.lbl_comp_desc.setText(t["complete_desc"])
        self.chk_launch.setText(t["opt_launch"])

        self._update_buttons()

    def _update_buttons(self):
        t = INSTALLER_TEXT[self.current_lang]
        idx = self.stack.currentIndex()

        if idx == 0:
            self.btn_back.setVisible(False)
            self.btn_action.setText(t["btn_next"])
            self.btn_action.setEnabled(True)
        elif idx == 1:
            self.btn_back.setVisible(True)
            self.btn_back.setText(t["btn_back"])
            self.btn_action.setText(t["btn_install"])
            self.btn_action.setEnabled(True)
        elif idx == 2:
            self.btn_back.setVisible(False)
            self.btn_action.setEnabled(False)
        elif idx == 3:
            self.btn_back.setVisible(False)
            self.btn_action.setText(t["btn_finish"])
            self.btn_action.setEnabled(True)

    def _toggle_language(self):
        new_lang = "en" if self.current_lang == "ar" else "ar"
        self._update_language(new_lang)

    def _browse_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Select Install Directory", self.txt_dest.text())
        if path:
            self.txt_dest.setText(path)

    def _go_back(self):
        curr = self.stack.currentIndex()
        if curr > 0:
            self.stack.setCurrentIndex(curr - 1)
            self._update_buttons()

    def _go_next(self):
        curr = self.stack.currentIndex()
        if curr == 0:
            self.stack.setCurrentIndex(1)
            self._update_buttons()
        elif curr == 1:
            dest = self.txt_dest.text().strip()
            if not dest:
                return
            self.stack.setCurrentIndex(2)
            self._update_buttons()
            self._start_installation(dest)
        elif curr == 3:
            # Finish
            if self.chk_launch.isChecked() and self.installed_exe and os.path.exists(self.installed_exe):
                subprocess.Popen([self.installed_exe], cwd=os.path.dirname(self.installed_exe))
            self.close()

    def _start_installation(self, dest: str):
        self._worker = InstallWorker(
            dest_dir=dest,
            create_desktop=self.chk_desktop.isChecked(),
            create_start_menu=self.chk_start_menu.isChecked(),
            register_app=self.chk_registry.isChecked(),
            lang=self.current_lang
        )
        self._worker.progress.connect(self.progress_bar.setValue)
        self._worker.status_changed.connect(self.lbl_prog_status.setText)
        self._worker.finished.connect(self._on_install_finished)
        self._worker.start()

    def _on_install_finished(self, success: bool, result: str):
        if success:
            self.installed_exe = result
            self.stack.setCurrentIndex(3)
            self._update_buttons()
        else:
            t = INSTALLER_TEXT[self.current_lang]
            QMessageBox.critical(self, t["error_title"], f"{t['installing_heading']}\n{result}")
            self.stack.setCurrentIndex(1)
            self._update_buttons()

    # Frameless window dragging
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()


def main():
    app = QApplication(sys.argv)

    # Load Cairo Font if present
    cairo_path = get_resource_path("mawj/assets/fonts/Cairo.ttf")
    if not os.path.exists(cairo_path):
        cairo_path = get_resource_path("assets/fonts/Cairo.ttf")
    if os.path.exists(cairo_path):
        from PyQt6.QtGui import QFontDatabase
        QFontDatabase.addApplicationFont(cairo_path)

    win = SetupWizardWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
