"""
Main Window for Mawj (مَوْج)
Features custom frameless title bar, live interactive preview canvas,
and bilingual controls.
"""

import os
import logging

from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QSlider, QStatusBar, QApplication,
    QSplitter, QFrame, QSizeGrip, QMessageBox
)
from PyQt6.QtGui import QIcon
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoSink, QVideoFrame

from mawj.config import (
    APP_NAME, APP_SUBTITLE, ui_label,
    TRANSLATIONS, VisualizerSettings, SubtitleSettings
)
from mawj.core.audio_processor import AudioProcessor, is_video_file
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.gui.title_bar import CustomTitleBar
from mawj.gui.canvas_view import CanvasView
from mawj.gui.controls_panel import ControlsPanel
from mawj.gui.subtitle_panel import SubtitlePanel
from mawj.gui.export_panel import ExportPanel
from mawj.gui.theme import get_theme_qss
from mawj.gui.progress_dialog import run_with_progress
from mawj.utils.asset_helper import get_asset_path
from mawj.utils.font_loader import get_ui_font, init_custom_fonts, ui_font_family

log = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """Main application window for Mawj."""

    def __init__(self):
        super().__init__()
        init_custom_fonts()
        self.current_lang = "en"  # Default English startup as requested

        # Custom Frameless Window
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)

        # Core Engines
        self.audio_processor = AudioProcessor()
        self.subtitle_engine = SubtitleEngine()
        self.vis_settings = VisualizerSettings()
        self.sub_settings = SubtitleSettings()

        # Primary Audio & Video Playback Engine (Hardware-locked synchronized playback)
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(1.0)
        self.video_sink = QVideoSink(self)
        self.player.setVideoSink(self.video_sink)
        self.video_sink.videoFrameChanged.connect(self._on_video_frame_changed)
        self.player.positionChanged.connect(self._on_player_position_changed)
        self.player.durationChanged.connect(self._on_player_duration_changed)

        # Secondary Video Player (for separate background video when custom audio file is loaded)
        self.bg_player = QMediaPlayer(self)
        self.bg_video_sink = QVideoSink(self)
        self.bg_player.setVideoSink(self.bg_video_sink)
        self.bg_video_sink.videoFrameChanged.connect(self._on_video_frame_changed)

        self._init_ui()
        self.set_language("en")

        # Quiet background update check shortly after startup (at most once a day)
        QTimer.singleShot(4000, self._auto_check_updates)

    def _init_ui(self):
        self.setWindowTitle(f"{APP_NAME} | {APP_SUBTITLE}")
        self.resize(1280, 840)
        self.setMinimumSize(960, 640)

        # Safe Icon loading
        ico_path = get_asset_path("logo.ico")
        png_path = get_asset_path("logo.png")
        if os.path.exists(ico_path):
            self.setWindowIcon(QIcon(ico_path))
        elif os.path.exists(png_path):
            self.setWindowIcon(QIcon(png_path))

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Custom Frameless Title Bar
        self.title_bar = CustomTitleBar(self)
        self.title_bar.languageToggled.connect(self._toggle_language)
        self.title_bar.aboutRequested.connect(self._show_about_dialog)
        self.title_bar.updatesRequested.connect(self._show_updates_dialog)
        main_layout.addWidget(self.title_bar)

        # Body Container
        body_widget = QWidget()
        body_layout = QVBoxLayout(body_widget)
        body_layout.setContentsMargins(12, 10, 12, 10)
        body_layout.setSpacing(10)

        # 2. Main Splitter Workspace
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left / Center Area: Canvas + Player Bar
        canvas_container = QWidget()
        canvas_vbox = QVBoxLayout(canvas_container)
        canvas_vbox.setContentsMargins(0, 0, 0, 0)
        canvas_vbox.setSpacing(8)

        # Interactive Canvas View
        self.canvas = CanvasView(self)
        self.canvas.set_audio_processor(self.audio_processor)
        self.canvas.set_subtitle_engine(self.subtitle_engine)
        self.canvas.vis_settings = self.vis_settings
        self.canvas.sub_settings = self.sub_settings
        canvas_vbox.addWidget(self.canvas, 1)

        # Interactive Tip Label
        self.lbl_tip = QLabel()
        self.lbl_tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_tip.setStyleSheet("color: #64748B; font-size: 11px; font-style: italic;")
        canvas_vbox.addWidget(self.lbl_tip)

        # Playback Controls Bar
        play_bar = QFrame()
        play_bar.setObjectName("cardFrame")
        play_layout = QHBoxLayout(play_bar)
        play_layout.setContentsMargins(12, 6, 12, 6)
        play_layout.setSpacing(10)

        self.btn_play = QPushButton("▶")
        self.btn_play.setObjectName("btnPlaybackPlay")
        self.btn_play.setFixedSize(40, 36)
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(self._toggle_playback)

        self.btn_stop = QPushButton("■")
        self.btn_stop.setObjectName("btnPlaybackStop")
        self.btn_stop.setFixedSize(40, 36)
        self.btn_stop.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_stop.clicked.connect(self._stop_playback)

        self.slider_time = QSlider(Qt.Orientation.Horizontal)
        self.slider_time.setRange(0, 1000)
        self.slider_time.sliderMoved.connect(self._on_seek_moved)

        self.lbl_time = QLabel("00:00 / 00:00")
        self.lbl_time.setStyleSheet("font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 12px; color: #00F2FE;")

        play_layout.addWidget(self.btn_play)
        play_layout.addWidget(self.btn_stop)
        play_layout.addWidget(self.slider_time, 1)
        play_layout.addWidget(self.lbl_time)
        canvas_vbox.addWidget(play_bar)

        splitter.addWidget(canvas_container)

        # Right Area: Container with Prominent Header Action Bar + Tabbed Control Panels
        right_container = QWidget()
        right_vbox = QVBoxLayout(right_container)
        right_vbox.setContentsMargins(0, 0, 0, 0)
        right_vbox.setSpacing(4)

        # Prominent Action Bar above tabs with balanced edge margins
        # [ 📖 دليل واستخدام البرنامج ]  [ 🔄 فحص التحديثات ]
        action_bar = QFrame()
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(6, 2, 6, 6)
        action_layout.setSpacing(10)

        self.btn_panel_guide = QPushButton("📖 Guide & Info")
        self.btn_panel_guide.setObjectName("panelBtnGuide")
        self.btn_panel_guide.setFixedHeight(34)
        self.btn_panel_guide.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_panel_guide.clicked.connect(self._show_about_dialog)

        self.btn_panel_updates = QPushButton("🔄 Check for Updates")
        self.btn_panel_updates.setObjectName("panelBtnUpdates")
        self.btn_panel_updates.setFixedHeight(34)
        self.btn_panel_updates.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_panel_updates.clicked.connect(self._show_updates_dialog)

        action_layout.addWidget(self.btn_panel_guide, 1)
        action_layout.addWidget(self.btn_panel_updates, 1)
        right_vbox.addWidget(action_bar)

        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumWidth(390)

        # Tab 1: Waveform Controls
        self.panel_controls = ControlsPanel(self.vis_settings, self)
        self.panel_controls.audioLoaded.connect(self._on_audio_loaded)
        self.panel_controls.videoLoaded.connect(self._on_video_loaded)
        self.panel_controls.backgroundLoaded.connect(self._on_background_loaded)
        self.panel_controls.audioCleared.connect(self._on_audio_cleared)
        self.panel_controls.backgroundCleared.connect(self._on_background_cleared)
        self.panel_controls.settingsChanged.connect(self.canvas.update)
        self.canvas.waveformPositionChanged.connect(self.panel_controls.sync_position_from_canvas)

        # Tab 2: Subtitle Controls
        self.panel_subtitles = SubtitlePanel(self.sub_settings, self.subtitle_engine, self)
        self.panel_subtitles.subtitlesChanged.connect(self.canvas.update)
        self.panel_subtitles.settingsChanged.connect(self.canvas.update)

        # Tab 3: Export Controls
        self.panel_export = ExportPanel(
            audio_processor=self.audio_processor,
            vis_settings=self.vis_settings,
            sub_settings=self.sub_settings,
            sub_engine=self.subtitle_engine,
            parent=self
        )
        self.panel_export.aspectRatioChanged.connect(self.canvas.set_aspect_ratio)
        self.canvas.imageDimensionsDetected.connect(self._on_image_dimensions_detected)

        self.tab_widget.addTab(self.panel_controls, "Waveform")
        self.tab_widget.addTab(self.panel_subtitles, "Subtitles")
        self.tab_widget.addTab(self.panel_export, "Export")

        right_vbox.addWidget(self.tab_widget, 1)
        splitter.addWidget(right_container)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        body_layout.addWidget(splitter, 1)

        # Status Bar with Size Grip for resizing
        self.status_bar = QStatusBar()
        self.size_grip = QSizeGrip(self)
        self.status_bar.addPermanentWidget(self.size_grip)
        body_layout.addWidget(self.status_bar)
        self.status_bar.setStyleSheet("background-color: #0B0C12; color: #94A3B8; font-size: 11px;")
        self.status_bar.showMessage("Ready")

        main_layout.addWidget(body_widget, 1)

    def _toggle_language(self):
        new_lang = "en" if self.current_lang == "ar" else "ar"
        self.set_language(new_lang)

    def set_language(self, lang: str):
        self.current_lang = lang
        t = TRANSLATIONS[lang]

        # Layout direction; one matching font family (IBM Plex Sans Arabic) for both languages
        app = QApplication.instance()
        if lang == "ar":
            if app:
                app.setStyleSheet(get_theme_qss(ui_font_family()))
                app.setFont(get_ui_font(10))
            QApplication.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            self.tab_widget.setTabText(0, "شكل الموجة")
            self.tab_widget.setTabText(1, "الترجمة والخطوط")
            self.tab_widget.setTabText(2, "تصدير الفيديو")
        else:
            if app:
                app.setStyleSheet(get_theme_qss(ui_font_family()))
                app.setFont(get_ui_font(10))
            QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            self.tab_widget.setTabText(0, "Waveform")
            self.tab_widget.setTabText(1, "Subtitles")
            self.tab_widget.setTabText(2, "Export")

        if hasattr(self, "btn_panel_guide"):
            self.btn_panel_guide.setText("📖 " + ui_label(t["guide_button"]))
        if hasattr(self, "btn_panel_updates"):
            self.btn_panel_updates.setText("🔄 " + t["check_updates"])

        self.title_bar.set_language(lang)
        self.lbl_tip.setText(t["preview_tip"])
        self.status_bar.showMessage(t["status_ready"])

        # Update subpanels
        self.panel_controls.update_translations(lang)
        self.panel_subtitles.update_translations(lang)
        self.panel_export.update_translations(lang)

    def _load_media_async(self, path: str, as_video: bool):
        """Decode audio on a background thread behind a live progress screen."""
        t = TRANSLATIONS[self.current_lang]

        def task(reporter):
            loaded = AudioProcessor()
            loaded.load_file(path, reporter=reporter)
            return loaded

        def done(loaded: AudioProcessor):
            self.player.stop()
            self.audio_processor.adopt(loaded)
            if as_video:
                self._apply_loaded_video(path)
            else:
                self._apply_loaded_audio(path)

        def failed(err: str):
            QMessageBox.critical(self, "Mawj", t["load_failed"].format(error=err))

        run_with_progress(self, t["load_media_title"], task, lang=self.current_lang,
                          on_success=done, on_error=failed)

    def _on_audio_loaded(self, path: str):
        # If user loaded a video file into audio source, handle with full video pipeline
        self._load_media_async(path, as_video=is_video_file(path))

    def _on_video_loaded(self, path: str):
        self._load_media_async(path, as_video=True)

    def _apply_loaded_audio(self, path: str):
        self.panel_subtitles.set_audio_path(path)
        self.panel_controls.set_audio_info(os.path.basename(path), self.audio_processor.duration)
        self.title_bar.set_media_title(os.path.basename(path), f"{self.audio_processor.duration:.1f}s")
        self.player.setSource(QUrl.fromLocalFile(path))
        self.btn_play.setText("▶")
        self.slider_time.setValue(0)
        self.canvas.set_playback_time(0.0)
        self.canvas.update()

    def _apply_loaded_video(self, path: str):
        # Video file loaded: audio drives the spectrum and the video becomes the background
        self.panel_subtitles.set_audio_path(path)
        self.panel_controls.set_audio_info(os.path.basename(path), self.audio_processor.duration)
        self.title_bar.set_media_title(os.path.basename(path), f"{self.audio_processor.duration:.1f}s")

        # Load first frame into canvas
        self.canvas.set_background_image(path)
        self.panel_controls.set_bg_info(os.path.basename(path))
        self.panel_export.set_background_path(path)

        # Stop any secondary player
        self.bg_player.stop()
        self.bg_player.setSource(QUrl())

        # Point primary player to video directly for 100% hardware-locked audio & video sync
        self.player.setSource(QUrl.fromLocalFile(path))
        self.btn_play.setText("▶")
        self.slider_time.setValue(0)
        self.canvas.set_playback_time(0.0)
        self.canvas.update()

    def _on_background_loaded(self, path: str):
        ext = os.path.splitext(path)[1].lower() if path else ""
        if ext in {".mp4", ".mov", ".mkv", ".avi", ".webm"}:
            curr_src = self.player.source().toLocalFile() if self.player.source() else ""
            if not curr_src or os.path.abspath(curr_src).lower() != os.path.abspath(path).lower():
                self.bg_player.setSource(QUrl.fromLocalFile(path))
        else:
            self.bg_player.stop()
            self.bg_player.setSource(QUrl())

        self.canvas.set_background_image(path)
        self.panel_controls.set_bg_info(os.path.basename(path))
        self.panel_export.set_background_path(path)

    def _on_video_frame_changed(self, frame: QVideoFrame):
        """Called by QVideoSink directly on each decoded video frame in hardware sync."""
        if frame.isValid():
            qimg = frame.toImage()
            if not qimg.isNull():
                self.canvas.set_live_frame(qimg)

    def _on_audio_cleared(self):
        self.player.stop()
        self.player.setSource(QUrl())
        self.audio_processor.clear()
        self.panel_subtitles.set_audio_path(None)
        self.title_bar.clear_media()
        self.slider_time.setValue(0)
        self.canvas.set_playback_time(0.0)
        self.lbl_time.setText("00:00 / 00:00")
        self.btn_play.setText("▶")
        self.canvas.update()

    def _on_background_cleared(self):
        self.bg_player.stop()
        self.bg_player.setSource(QUrl())
        self.canvas.set_background_image(None)
        self.panel_export.set_background_path(None)
        self.canvas.update()

    def _show_about_dialog(self):
        from mawj.gui.about_dialog import AboutDialog
        dlg = AboutDialog(lang=self.current_lang, initial_tab=0, parent=self)
        dlg.exec()

    def _show_updates_dialog(self):
        from mawj.gui.about_dialog import AboutDialog
        dlg = AboutDialog(lang=self.current_lang, initial_tab=2, parent=self)
        dlg.exec()

    def _auto_check_updates(self):
        from mawj.gui.update_ui import AutoUpdateChecker
        self._auto_updater = AutoUpdateChecker(self, lambda: self.current_lang)
        self._auto_updater.start_if_due()

    def _on_image_dimensions_detected(self, w: int, h: int):
        self.panel_export.update_custom_aspect(w, h)
        self.canvas.set_aspect_ratio(w, h)

    def _toggle_playback(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            if self.bg_player.source().isValid():
                self.bg_player.pause()
            self.btn_play.setText("▶")
        else:
            self.player.play()
            if self.bg_player.source().isValid():
                self.bg_player.play()
            self.btn_play.setText("❚❚")

    def _stop_playback(self):
        self.player.stop()
        if self.bg_player.source().isValid():
            self.bg_player.stop()
        self.btn_play.setText("▶")
        self.slider_time.setValue(0)
        self.canvas.set_playback_time(0.0)

    def _on_player_position_changed(self, pos_ms: int):
        time_sec = pos_ms / 1000.0
        self.canvas.set_playback_time(time_sec)
        
        # Keep secondary background video synchronized with primary audio
        if self.bg_player.source().isValid() and self.bg_player.duration() > 0:
            bg_target = pos_ms % self.bg_player.duration()
            if abs(self.bg_player.position() - bg_target) > 100:
                self.bg_player.setPosition(bg_target)

        # Update scrub slider
        total_ms = self.player.duration()
        if total_ms > 0:
            slider_pos = int((pos_ms / total_ms) * 1000)
            self.slider_time.blockSignals(True)
            self.slider_time.setValue(slider_pos)
            self.slider_time.blockSignals(False)

        self._update_time_label(pos_ms, total_ms)

    def _on_player_duration_changed(self, duration_ms: int):
        self._update_time_label(self.player.position(), duration_ms)

    def _on_seek_moved(self, slider_val: int):
        total_ms = self.player.duration()
        if total_ms > 0:
            target_ms = int((slider_val / 1000.0) * total_ms)
            self.player.setPosition(target_ms)
            if self.bg_player.source().isValid() and self.bg_player.duration() > 0:
                self.bg_player.setPosition(target_ms % self.bg_player.duration())
            self.canvas.set_playback_time(target_ms / 1000.0)

    def _update_time_label(self, curr_ms: int, total_ms: int):
        curr_s = curr_ms // 1000
        tot_s = max(0, total_ms // 1000)
        c_min, c_sec = curr_s // 60, curr_s % 60
        t_min, t_sec = tot_s // 60, tot_s % 60
        self.lbl_time.setText(f"{c_min:02d}:{c_sec:02d} / {t_min:02d}:{t_sec:02d}")

    def closeEvent(self, event):
        """Clean up media players on window close."""
        try:
            self.player.stop()
            self.bg_player.stop()
        except Exception:
            pass
        super().closeEvent(event)


