"""
About & User Guide Dialog for Mawj (مَوْج)
Bilingual dialog with developer credits (Eslam Ali), guide, feature breakdown,
and integrated GitHub update checking.
"""

import os
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QTextBrowser, QFrame
)
from PyQt6.QtGui import QPixmap, QDesktopServices

from mawj.config import (
    APP_NAME, APP_VERSION, APP_SUBTITLE, APP_SUBTITLE_AR,
    TRANSLATIONS, GITHUB_REPO_OWNER, GITHUB_REPO_NAME
)
from mawj.utils.asset_helper import get_asset_path
from mawj.utils.updater import UpdateCheckWorker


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

        # Developer Credit
        dev_text = f"<b>{t['developed_by']}</b> (Copyright © 2026)"
        lbl_dev = QLabel(dev_text)
        lbl_dev.setStyleSheet("color: #38BDF8; font-size: 12px; margin-top: 2px;")

        header_info.addWidget(lbl_app_name)
        header_info.addWidget(lbl_subtitle)
        header_info.addWidget(lbl_dev)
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
            "<b>How updates work:</b> Mawj queries the official GitHub repository releases.<br>"
            "When developer Eslam Ali publishes a new release, an update banner with a direct download button appears immediately."
            if self.current_lang == "en" else
            "<b>كيف تصلك التحديثات؟</b> يقوم مَوْج بالاتصال التلقائي بمستودع GitHub الرسمي وفحص أحدث إصدار منشور في Releases.<br>"
            "فور قيام المطور <b>Eslam Ali</b> بنشر إصدار جديد أو مثبت أحدث، يظهر لك إشعار وزر مباشر لتحميل وتثبيت التحديث بضغطة واحدة."
        )
        lbl_up_desc.setWordWrap(True)
        lbl_up_desc.setStyleSheet("color: #94A3B8; font-size: 12px; line-height: 1.6;")
        vbox_updates.addWidget(lbl_up_desc)

        self.lbl_update_status = QLabel(f"Current version: v{APP_VERSION}" if self.current_lang == "en" else f"الإصدار الحالي: v{APP_VERSION}")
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

        self.btn_download_update = QPushButton(t["download_update"])
        self.btn_download_update.setObjectName("primaryButton")
        self.btn_download_update.setVisible(False)
        self.btn_download_update.clicked.connect(self._open_download_url)
        vbox_updates.addWidget(self.btn_download_update)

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
                <li><b>استوديو الخطوط والتايبوجرافي:</b> خط كايرو (Cairo) المدمج عالي الدقة، دعم كافة خطوط ويندوز، ألوان النص والتحديد، وتأثيرات كاريوكي ونيون.</li>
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
                <li><b>Typography & Styling Studio:</b> Embedded high-definition Cairo font, full Windows system fonts discovery, custom colors, strokes, and karaoke/glow styles.</li>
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
                <li><b>٤. إضافة الترجمة والكلام (اختياري):</b> انتقل إلى تبويب <i>الترجمة والخطوط</i>، اضغط <i>توليد تلقائي للكلام</i> أو استورد ملف SRT، واختر خط Cairo أو خطك المفضل ولون النص.</li>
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
        self.btn_check_update.setEnabled(False)

        self._update_worker = UpdateCheckWorker()
        self._update_worker.checkFinished.connect(self._on_update_result)
        self._update_worker.start()

    def _on_update_result(self, has_update: bool, latest_v: str, notes: str, download_url: str, err: str):
        t = TRANSLATIONS[self.current_lang]
        self.btn_check_update.setEnabled(True)

        if err:
            self.lbl_update_status.setText(f"{t['update_check_failed']} ({err})")
            self.lbl_update_status.setStyleSheet("color: #F87171; font-weight: 600;")
        elif has_update:
            self.lbl_update_status.setText(t["update_available"].format(version=latest_v))
            self.lbl_update_status.setStyleSheet("color: #34D399; font-weight: 700; font-size: 14px;")
            self._download_url = download_url
            self.btn_download_update.setVisible(True)
        else:
            self.lbl_update_status.setText(t["up_to_date"].format(version=APP_VERSION))
            self.lbl_update_status.setStyleSheet("color: #00F2FE; font-weight: 600;")

    def _open_download_url(self):
        if hasattr(self, "_download_url") and self._download_url:
            QDesktopServices.openUrl(QUrl(self._download_url))

    def _open_github(self):
        url = f"https://github.com/{GITHUB_REPO_OWNER}/{GITHUB_REPO_NAME}"
        QDesktopServices.openUrl(QUrl(url))

