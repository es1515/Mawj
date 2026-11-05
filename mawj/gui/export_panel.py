"""
Export & Render Panel for Mawj (مَوْج)
Provides settings for video resolution, aspect ratio, frame rate,
and asynchronous rendering with progress tracking and output file launcher.
"""

import os
from typing import Optional
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QUrl
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QGroupBox, QProgressBar,
    QFileDialog, QMessageBox, QFrame, QScrollArea
)
from PyQt6.QtGui import QDesktopServices

from mawj.config import (
    TRANSLATIONS, ASPECT_RATIOS, ExportSettings,
    VisualizerSettings, SubtitleSettings
)
from mawj.core.audio_processor import AudioProcessor
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.core.video_engine import VideoEngine
from mawj.gui.custom_widgets import ModernComboBox


class RenderWorker(QThread):
    """Worker thread running video export in background to keep GUI ultra fast and responsive."""
    progress = pyqtSignal(int)
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(
        self,
        video_engine: VideoEngine,
        audio_processor: AudioProcessor,
        vis_settings: VisualizerSettings,
        sub_settings: SubtitleSettings,
        sub_engine: Optional[SubtitleEngine],
        export_settings: ExportSettings,
        output_path: str,
        background_path: Optional[str]
    ):
        super().__init__()
        self.engine = video_engine
        self.audio_processor = audio_processor
        self.vis_settings = vis_settings
        self.sub_settings = sub_settings
        self.sub_engine = sub_engine
        self.export_settings = export_settings
        self.output_path = output_path
        self.background_path = background_path

    def run(self):
        try:
            success = self.engine.render_video(
                audio_processor=self.audio_processor,
                vis_settings=self.vis_settings,
                sub_settings=self.sub_settings,
                sub_engine=self.sub_engine,
                export_settings=self.export_settings,
                output_path=self.output_path,
                background_path=self.background_path,
                progress_callback=lambda p: self.progress.emit(p)
            )
            if success:
                self.finished.emit(self.output_path)
            else:
                self.failed.emit("Rendering was canceled or incomplete.")
        except Exception as e:
            self.failed.emit(str(e))


class ExportPanel(QWidget):
    """Panel for video export settings and rendering execution."""

    aspectRatioChanged = pyqtSignal(int, int)  # width, height

    def __init__(
        self,
        audio_processor: AudioProcessor,
        vis_settings: VisualizerSettings,
        sub_settings: SubtitleSettings,
        sub_engine: SubtitleEngine,
        parent=None
    ):
        super().__init__(parent)
        self.audio_processor = audio_processor
        self.vis_settings = vis_settings
        self.sub_settings = sub_settings
        self.sub_engine = sub_engine
        
        self.export_settings = ExportSettings()
        self.video_engine = VideoEngine()
        self.background_path: Optional[str] = None
        self.current_lang = "en"
        self._last_exported_file: Optional[str] = None
        self._worker: Optional[RenderWorker] = None

        self._init_ui()
        self.update_translations("en")

    def set_background_path(self, path: Optional[str]):
        self.background_path = path

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(10)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(14)
        layout.setContentsMargins(6, 6, 6, 6)

        # 1. Output Specifications
        self.group_specs = QGroupBox()
        grid = QGridLayout(self.group_specs)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        # Aspect Ratio
        self.lbl_aspect = QLabel()
        self.combo_aspect = ModernComboBox()
        self._populate_aspect_ratios()
        self.combo_aspect.currentIndexChanged.connect(self._on_aspect_changed)
        grid.addWidget(self.lbl_aspect, 0, 0)
        grid.addWidget(self.combo_aspect, 0, 1)

        # Frame Rate (FPS)
        self.lbl_fps = QLabel()
        self.combo_fps = ModernComboBox()
        self.combo_fps.addItem("60 FPS (Ultra Smooth)", 60)
        self.combo_fps.addItem("30 FPS (Standard)", 30)
        self.combo_fps.currentIndexChanged.connect(self._on_fps_changed)
        grid.addWidget(self.lbl_fps, 1, 0)
        grid.addWidget(self.combo_fps, 1, 1)

        # Resolution
        self.lbl_res = QLabel()
        self.combo_res = ModernComboBox()
        self.combo_res.addItem("1080p Full HD", 1080)
        self.combo_res.addItem("4K Ultra HD", 2160)
        self.combo_res.addItem("720p HD", 720)
        self.combo_res.currentIndexChanged.connect(self._on_res_changed)
        grid.addWidget(self.lbl_res, 2, 0)
        grid.addWidget(self.combo_res, 2, 1)

        layout.addWidget(self.group_specs)

        # 2. Render Action & Progress
        self.group_render = QGroupBox()
        render_vbox = QVBoxLayout(self.group_render)
        render_vbox.setSpacing(12)

        self.btn_render = QPushButton()
        self.btn_render.setObjectName("primaryButton")
        self.btn_render.setFixedHeight(44)
        self.btn_render.clicked.connect(self._start_render)
        render_vbox.addWidget(self.btn_render)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        render_vbox.addWidget(self.progress_bar)

        self.lbl_status = QLabel()
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #00F2FE; font-weight: 600;")
        render_vbox.addWidget(self.lbl_status)

        # Output Actions Row (Open Video / Open Folder)
        self.post_actions_row = QHBoxLayout()
        self.btn_open_video = QPushButton()
        self.btn_open_video.clicked.connect(self._open_output_video)
        self.btn_open_folder = QPushButton()
        self.btn_open_folder.clicked.connect(self._open_output_folder)

        self.post_actions_row.addWidget(self.btn_open_video)
        self.post_actions_row.addWidget(self.btn_open_folder)
        self.btn_open_video.setVisible(False)
        self.btn_open_folder.setVisible(False)
        render_vbox.addLayout(self.post_actions_row)

        layout.addWidget(self.group_render)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def _populate_aspect_ratios(self):
        curr_key = self.combo_aspect.currentData() or "16:9"
        self.combo_aspect.blockSignals(True)
        self.combo_aspect.clear()
        t = TRANSLATIONS[self.current_lang]

        # If custom image dimensions are known, include Auto
        if hasattr(self, "_custom_w") and hasattr(self, "_custom_h") and self._custom_w > 0:
            auto_label = f"{t.get('aspect_auto', 'Auto (Match Image)')} ({self._custom_w}x{self._custom_h})"
            self.combo_aspect.addItem(auto_label, "auto")

        self.combo_aspect.addItem(t.get("aspect_16_9", "16:9 (Landscape)"), "16:9")
        self.combo_aspect.addItem(t.get("aspect_9_16", "9:16 (Portrait)"), "9:16")
        self.combo_aspect.addItem(t.get("aspect_1_1", "1:1 (Square)"), "1:1")
        self.combo_aspect.addItem(t.get("aspect_4_5", "4:5 (Portrait)"), "4:5")
        self.combo_aspect.addItem(t.get("aspect_21_9", "21:9 (Ultrawide)"), "21:9")

        idx = self.combo_aspect.findData(curr_key)
        if idx >= 0:
            self.combo_aspect.setCurrentIndex(idx)
        else:
            self.combo_aspect.setCurrentIndex(0)
        self.combo_aspect.blockSignals(False)

    def update_custom_aspect(self, width: int, height: int):
        """Update and select dynamic aspect ratio matching loaded background media."""
        self._custom_w = width - (width % 2)
        self._custom_h = height - (height % 2)
        self._populate_aspect_ratios()
        idx = self.combo_aspect.findData("auto")
        if idx >= 0:
            self.combo_aspect.setCurrentIndex(idx)
        self._on_aspect_changed(self.combo_aspect.currentIndex())

    def _on_aspect_changed(self, idx: int):
        aspect_key = self.combo_aspect.currentData()
        if aspect_key == "auto" and hasattr(self, "_custom_w") and hasattr(self, "_custom_h"):
            w = self._custom_w
            h = self._custom_h
        else:
            base_w, base_h = ASPECT_RATIOS.get(aspect_key, (1920, 1080))
            target_h = self.combo_res.currentData() or 1080
            if aspect_key == "16:9":
                w = int(target_h * (16.0 / 9.0))
                h = target_h
            elif aspect_key == "9:16":
                h = target_h
                w = int(target_h * (9.0 / 16.0))
            elif aspect_key == "1:1":
                w = target_h
                h = target_h
            elif aspect_key == "4:5":
                h = target_h
                w = int(target_h * (4.0 / 5.0))
            elif aspect_key == "21:9":
                h = target_h
                w = int(target_h * (21.0 / 9.0))
            else:
                w, h = base_w, base_h

        # Guarantee dimensions are even numbers for H.264
        w = max(2, w - (w % 2))
        h = max(2, h - (h % 2))

        self.export_settings.aspect_ratio = aspect_key if aspect_key else "16:9"
        self.export_settings.width = w
        self.export_settings.height = h
        self.aspectRatioChanged.emit(w, h)

    def _on_fps_changed(self, idx: int):
        self.export_settings.fps = self.combo_fps.currentData() or 60

    def _on_res_changed(self, idx: int):
        self._on_aspect_changed(self.combo_aspect.currentIndex())

    def _start_render(self):
        if not self.audio_processor or self.audio_processor.audio_data is None:
            t = TRANSLATIONS[self.current_lang]
            QMessageBox.warning(self, "Mawj", t["no_audio_loaded"])
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save Video", "Mawj_Visualizer.mp4", "MP4 Video (*.mp4)"
        )
        if not save_path:
            return

        t = TRANSLATIONS[self.current_lang]
        self.btn_render.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.lbl_status.setText(t["rendering"].format(percent=0))
        self.btn_open_video.setVisible(False)
        self.btn_open_folder.setVisible(False)

        self._worker = RenderWorker(
            video_engine=self.video_engine,
            audio_processor=self.audio_processor,
            vis_settings=self.vis_settings,
            sub_settings=self.sub_settings,
            sub_engine=self.sub_engine,
            export_settings=self.export_settings,
            output_path=save_path,
            background_path=self.background_path
        )
        self._worker.progress.connect(self._on_render_progress)
        self._worker.finished.connect(self._on_render_finished)
        self._worker.failed.connect(self._on_render_failed)
        self._worker.start()

    def _on_render_progress(self, percent: int):
        self.progress_bar.setValue(percent)
        t = TRANSLATIONS[self.current_lang]
        self.lbl_status.setText(t["rendering"].format(percent=percent))

    def _on_render_finished(self, output_path: str):
        self.btn_render.setEnabled(True)
        self._last_exported_file = output_path
        t = TRANSLATIONS[self.current_lang]
        self.lbl_status.setText(t["render_complete"].format(path=os.path.basename(output_path)))
        self.btn_open_video.setVisible(True)
        self.btn_open_folder.setVisible(True)
        QMessageBox.information(self, "Mawj", t["render_complete"].format(path=output_path))

    def _on_render_failed(self, error: str):
        self.btn_render.setEnabled(True)
        t = TRANSLATIONS[self.current_lang]
        self.lbl_status.setText(t["render_error"].format(error=error))
        QMessageBox.critical(self, "Mawj", t["render_error"].format(error=error))

    def _open_output_video(self):
        if self._last_exported_file and os.path.exists(self._last_exported_file):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._last_exported_file))

    def _open_output_folder(self):
        if self._last_exported_file and os.path.exists(self._last_exported_file):
            folder = os.path.dirname(self._last_exported_file)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def update_translations(self, lang: str):
        self.current_lang = lang
        t = TRANSLATIONS[lang]

        self.group_specs.setTitle(t["export_section"])
        self.lbl_aspect.setText(t["aspect_ratio_label"])
        self.lbl_fps.setText(t["fps_label"])
        self.lbl_res.setText(t["resolution_label"])

        self.group_render.setTitle(t["export_button"])
        self.btn_render.setText(t["export_button"])
        self.btn_open_video.setText(t["open_video"])
        self.btn_open_folder.setText(t["open_folder"])
        self._populate_aspect_ratios()

