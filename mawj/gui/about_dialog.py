"""
About & User Guide Dialog for Mawj (مَوْج)
Bilingual dialog with developer credits (Eslam Ali), guide, feature breakdown,
and integrated GitHub update checking.
"""

import os
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QTextBrowser, QFrame, QCheckBox
)
from PyQt6.QtGui import QPixmap, QDesktopServices

from mawj.config import (
    APP_NAME, APP_VERSION, APP_SUBTITLE, APP_SUBTITLE_AR,
    TRANSLATIONS, GITHUB_REPO_URL
)
from mawj.gui.update_ui import UpdateCheckWorker, UpdatePreferences, start_update
from mawj.utils.asset_helper import get_asset_path


class AboutDialog(QDialog):
    """Modern glassmorphic About, Guide & Update dialog."""

    def __init__(self, lang: str = "en", initial_tab: int = 0, parent=None):
        super().__init__(parent)
        self.current_lang = lang
        self._update_worker = None
        self.initial_tab = initial_tab

        self.setWindowTitle(TRANSLATIONS[lang]["about_title"])
        self.setFixedSize(620, 520)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        # Respect language direction
        if lang == "ar":
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        else:
            self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

        self._init_ui()

    def _init_ui(self):
        t = TRANSLATIONS[self.current_lang]
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # 1. Header with Logo & Brand
        header = QHBoxLayout()
        header.setSpacing(14)

        lbl_logo = QLabel()
        png_path = get_asset_path("logo.png")
        if os.path.exists(png_path):
            pix = QPixmap(png_path).scaled(56, 56, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
        header.addWidget(lbl_logo)

        header_info = QVBoxLayout()
        header_info.setSpacing(2)

        lbl_app_name = QLabel(f"{APP_NAME} <span style='color: #00F2FE; font-size: 13px;'>v{APP_VERSION}</span>")
        lbl_app_name.setStyleSheet("font-size: 20px; font-weight: 800; color: #FFFFFF;")

        sub_text = APP_SUBTITLE if self.current_lang == "en" else APP_SUBTITLE_AR
        lbl_subtitle = QLabel(sub_text)
        lbl_subtitle.setStyleSheet("color: #94A3B8; font-size: 12px;")

        # Creator credit (prominent) + project contributors
        lbl_dev = QLabel(f"<b>{t['developed_by']}</b>")
        lbl_dev.setStyleSheet("color: #38BDF8; font-size: 12px; margin-top: 2px;")
        lbl_copy = QLabel(t["copyright_line"])
        lbl_copy.setStyleSheet("color: #64748B; font-size: 11px;")

        header_info.addWidget(lbl_app_name)
        header_info.addWidget(lbl_subtitle)
        header_info.addWidget(lbl_dev)
        header_info.addWidget(lbl_copy)
        header.addLayout(header_info)
        header.addStretch()

        main_layout.addLayout(header)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #1E253A; background-color: #1E253A; max-height: 1px;")
        main_layout.addWidget(sep)

        # 2. Tab Widget with What it offers, Quick Start, and Updates
        tabs = QTabWidget()
        tabs.setObjectName("aboutTabs")

        # Tab 1: What it offers
        tab_what = QWidget()
        vbox_what = QVBoxLayout(tab_what)
        text_what = QTextBrowser()
        text_what.setOpenExternalLinks(True)
        text_what.setStyleSheet("background: transparent; border: none; color: #E2E8F0; font-size: 12px; line-height: 1.6;")
        text_what.setHtml(self._get_what_html())
        vbox_what.addWidget(text_what)
        tabs.addTab(tab_what, t["guide_what_title"])

        # Tab 2: Quick Start Guide
        tab_how = QWidget()
        vbox_how = QVBoxLayout(tab_how)
        text_how = QTextBrowser()
        text_how.setOpenExternalLinks(True)
        text_how.setStyleSheet("background: transparent; border: none; color: #E2E8F0; font-size: 12px; line-height: 1.6;")
        text_how.setHtml(self._get_how_html())
        vbox_how.addWidget(text_how)
        tabs.addTab(tab_how, t["guide_how_title"])

        # Tab 3: Updates & Repository
        tab_updates = QWidget()
        vbox_updates = QVBoxLayout(tab_updates)
        vbox_updates.setSpacing(12)

        lbl_up_desc = QLabel(
            "<b>How updates work:</b> Mawj checks the official GitHub releases of the project. "
            "Updates are downloaded over HTTPS from GitHub only and installed <b>only after their "
            "SHA-256 checksum is verified</b>, so a corrupted or tampered file is never run."
            if self.current_lang == "en" else
            "<b>كيف تصلك التحديثات؟</b> يفحص مَوْج الإصدارات الرسمية للمشروع على GitHub. "
            "يتم تحميل التحديث عبر HTTPS من GitHub فقط، <b>ولا يُثبَّت إلا بعد التحقق من بصمة SHA-256</b> "
            "الخاصة به، فلا يتم تشغيل أي ملف تالف أو معدَّل أبداً."
        )
        lbl_up_desc.setWordWrap(True)
        lbl_up_desc.setStyleSheet("color: #94A3B8; font-size: 12px; line-height: 1.6;")
        vbox_updates.addWidget(lbl_up_desc)

        self.lbl_update_status = QLabel(t["current_version"].format(version=APP_VERSION))
        self.lbl_update_status.setWordWrap(True)
        self.lbl_update_status.setStyleSheet("color: #00F2FE; font-weight: 600; font-size: 13px;")
        vbox_updates.addWidget(self.lbl_update_status)

        btn_row = QHBoxLayout()
        self.btn_check_update = QPushButton(t["check_updates"])
        self.btn_check_update.setObjectName("accentButton")
        self.btn_check_update.clicked.connect(self._check_for_updates)

        self.btn_visit_github = QPushButton("GitHub Repository")
        self.btn_visit_github.clicked.connect(self._open_github)

        btn_row.addWidget(self.btn_check_update)
        btn_row.addWidget(self.btn_visit_github)
        vbox_updates.addLayout(btn_row)

        self.btn_download_update = QPushButton(t["update_now"])
        self.btn_download_update.setObjectName("primaryButton")
        self.btn_download_update.setVisible(False)
        self.btn_download_update.clicked.connect(self._start_update)
        vbox_updates.addWidget(self.btn_download_update)

        self._prefs = UpdatePreferences()
        self.chk_auto_update = QCheckBox(t["update_auto_check"])
        self.chk_auto_update.setChecked(self._prefs.auto_check)
        self.chk_auto_update.toggled.connect(self._on_auto_check_toggled)
        vbox_updates.addWidget(self.chk_auto_update)

        vbox_updates.addStretch()
        tabs.addTab(tab_updates, t["check_updates"])

        tabs.setCurrentIndex(self.initial_tab)
        if self.initial_tab == 2:
            self._check_for_updates()

        main_layout.addWidget(tabs, 1)

        # 3. Bottom Close Button
        btn_close = QPushButton("Close" if self.current_lang == "en" else "إغلاق")
        btn_close.setFixedWidth(100)
        btn_close.clicked.connect(self.accept)
        bottom_box = QHBoxLayout()
        bottom_box.addStretch()
        bottom_box.addWidget(btn_close)
        main_layout.addLayout(bottom_box)

    def _get_what_html(self) -> str:
        if self.current_lang == "ar":
            return """
            <h3 style="color: #00F2FE;">أبرز ما يقدمه برنامج مَوْج:</h3>
            <ul>
                <li><b>7 محركات للموجات الصوتية (60 FPS):</b> أعمدة نيون، دائرية، منحنى مائي انسيابي، طيف دائري، أفق متطابق، سحابة جزيئات، وخطوط ليزر.</li>
                <li><b>أبعاد ونسب مرنة تلقائية:</b> مطابقة تلقائية لأبعاد صورتك بدون أي تمطيط أو تشويه، مع دعم (16:9, 9:16, 1:1, 4:5, 21:9).</li>
                <li><b>توليد الترجمة التلقائي (AI Subtitles):</b> التعرف على الكلام الصوتي تلقائياً وتوليد مقاطع الترجمة بدقة أو استيراد ملفات SRT/VTT.</li>
                <li><b>استوديو الخطوط والتايبوجرافي:</b> خط IBM Plex Sans Arabic العصري المدمج (عربي وإنجليزي) مع خط Cairo، دعم كافة خطوط ويندوز، ألوان النص والتحديد، وتأثيرات كاريوكي ونيون.</li>
                <li><b>سحب وتحديد مكاني تفاعلي:</b> يمكنك سحب الموجة أو النصوص بالفأرة مباشرة داخل المعاينة الحية.</li>
                <li><b>تصدير فائق السرعة عبر FFmpeg:</b> إنتاج فيديوهات MP4 احترافية بدقة 1080p أو 4K وبمعدل 60 إطاراً في الثانية.</li>
            </ul>
            """
        else:
            return """
            <h3 style="color: #00F2FE;">Key Capabilities of Mawj:</h3>
            <ul>
                <li><b>7 Waveform Spectrum Engines (60 FPS):</b> Neon Bars, Rounded EQ, Smooth Fluid Wave, Radial Spectrum, Dual Horizon, Particle Cloud, and Laser Grid.</li>
                <li><b>Flexible Dynamic Dimensions:</b> Auto-adapts to your uploaded image resolution without stretching or distortion, plus presets (16:9, 9:16, 1:1, 4:5, 21:9).</li>
                <li><b>AI Automated Speech-to-Text:</b> Automatic speech transcription into timed subtitle blocks with SRT/VTT import and export.</li>
                <li><b>Typography & Styling Studio:</b> Embedded modern IBM Plex Sans Arabic font (Arabic & English) plus Cairo, full Windows system fonts discovery, custom colors, strokes, and karaoke/glow styles.</li>
                <li><b>Interactive Canvas:</b> Drag and drop the waveform or subtitles in real-time on the live preview canvas.</li>
                <li><b>Hardware-Accelerated 60 FPS Export:</b> Ultra-fast asynchronous MP4 video rendering powered by FFmpeg.</li>
            </ul>
            """

    def _get_how_html(self) -> str:
        if self.current_lang == "ar":
            return """
            <h3 style="color: #00F2FE;">طريقة الاستخدام خطوة بخطوة:</h3>
            <ol>
                <li><b>١. اختيار الصوت أو الفيديو:</b> اضغط على <i>رفع ملف صوت</i> لاختيار ملف صوتي (MP3, WAV, FLAC...) أو <i>رفع فيديو</i> لاستخراج الصوت تلقائياً.</li>
                <li><b>٢. اختيار الخلفية (اختياري):</b> اضغط <i>خلفية</i> لاختيار صورة أو فيديو؛ سيتعرف البرنامج تلقائياً على أبعاد صورتك ويطابق الشاشة معها دون مط.</li>
                <li><b>٣. ضبط شكل الموجة:</b> اختر نمط الموجة، لوحة الألوان، وقم بسحب الموجة بالفأرة في شاشة المعاينة لوضعها في المكان المناسب.</li>
                <li><b>٤. إضافة الترجمة والكلام (اختياري):</b> انتقل إلى تبويب <i>الترجمة والخطوط</i>، اضغط <i>توليد تلقائي للكلام</i> أو استورد ملف SRT، واختر خط IBM Plex Sans Arabic أو خطك المفضل ولون النص.</li>
                <li><b>٥. تصدير الفيديو:</b> انتقل لتبويب <i>تصدير الفيديو</i>، حدد الجودة (1080p أو 4K) ومعدل الإطارات (60 FPS)، ثم اضغط <i>تصدير الفيديو النهائي</i>!</li>
            </ol>
            """
        else:
            return """
            <h3 style="color: #00F2FE;">Quick Step-by-Step Guide:</h3>
            <ol>
                <li><b>1. Load Media:</b> Click <i>Audio File</i> to load your music/podcast, or <i>Video File</i> to extract audio automatically.</li>
                <li><b>2. Set Background (Optional):</b> Click <i>Background</i> to upload an image or video; Mawj dynamically fits the canvas to your media's aspect ratio without stretching.</li>
                <li><b>3. Customize Waveform:</b> Select your preferred style and colors, and drag the waveform directly on the canvas to position it.</li>
                <li><b>4. Add Subtitles (Optional):</b> Switch to <i>Subtitles</i> tab, click <i>Auto Transcribe</i> for speech recognition or import an SRT file, and style your typography.</li>
                <li><b>5. Export Video:</b> Open the <i>Export</i> tab, choose resolution and FPS, and click <i>Render Video (MP4)</i> to generate your final high-definition video!</li>
            </ol>
            """

    def _check_for_updates(self):
        t = TRANSLATIONS[self.current_lang]
        self.lbl_update_status.setText(t["checking_updates"])
        self.lbl_update_status.setStyleSheet("color: #00F2FE; font-weight: 600;")
        self.btn_check_update.setEnabled(False)
        self.btn_download_update.setVisible(False)

        self._update_worker = UpdateCheckWorker(parent=self)
        self._update_worker.resultReady.connect(self._on_update_result)
        self._update_worker.start()

    def _on_update_result(self, result):
        t = TRANSLATIONS[self.current_lang]
        self.btn_check_update.setEnabled(True)
        self._release = result.release

        if result.status == "update_available":
            self.lbl_update_status.setText(t["update_available"].format(version=result.release.version))
            self.lbl_update_status.setStyleSheet("color: #34D399; font-weight: 700; font-size: 14px;")
            self.btn_download_update.setVisible(True)
        elif result.status == "up_to_date":
            self.lbl_update_status.setText(t["up_to_date"].format(version=APP_VERSION))
            self.lbl_update_status.setStyleSheet("color: #00F2FE; font-weight: 600;")
        elif result.status == "no_releases":
            self.lbl_update_status.setText(t["update_no_releases"].format(version=APP_VERSION))
            self.lbl_update_status.setStyleSheet("color: #94A3B8; font-weight: 600;")
        elif result.status == "rate_limited":
            self.lbl_update_status.setText(t["update_rate_limited"])
            self.lbl_update_status.setStyleSheet("color: #FBBF24; font-weight: 600;")
        else:
            self.lbl_update_status.setText(f"{t['update_check_failed']} ({result.error})")
            self.lbl_update_status.setStyleSheet("color: #F87171; font-weight: 600;")

    def _start_update(self):
        if getattr(self, "_release", None) is not None:
            start_update(self, self._release, self.current_lang)

    def _on_auto_check_toggled(self, checked: bool):
        self._prefs.auto_check = checked

    def _open_github(self):
        QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL))
