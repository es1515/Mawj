"""
Subtitle Panel for Mawj (مَوْج)
Provides controls for Speech-to-Text, typography, Windows fonts, styles, and subtitle editing.
"""

from typing import Optional
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QSlider, QGroupBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog,
    QColorDialog, QScrollArea, QFrame, QMessageBox, QProgressBar
)
from PyQt6.QtGui import QColor

from mawj.config import TRANSLATIONS, SubtitleSettings
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.utils.font_loader import get_available_fonts
from mawj.gui.custom_widgets import ModernComboBox


class TranscribeWorker(QThread):
    """Background thread for Speech-to-Text so GUI remains responsive."""
    progress = pyqtSignal(int)
    finished = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, engine: SubtitleEngine, audio_path: str, lang: str, stt_engine: str = "whisper", whisper_model: str = "small"):
        super().__init__()
        self.engine = engine
        self.audio_path = audio_path
        self.lang = lang
        self.stt_engine = stt_engine
        self.whisper_model = whisper_model

    def run(self):
        try:
            items = self.engine.auto_transcribe(
                audio_file_path=self.audio_path,
                lang=self.lang,
                progress_callback=lambda p: self.progress.emit(p),
                engine=self.stt_engine,
                whisper_model=self.whisper_model
            )
            self.finished.emit(items)
        except Exception as e:
            self.failed.emit(str(e))


class SubtitlePanel(QWidget):
    """Subtitle and Typography settings panel."""

    subtitlesChanged = pyqtSignal()
    settingsChanged = pyqtSignal()

    def __init__(self, sub_settings: SubtitleSettings, sub_engine: SubtitleEngine, parent=None):
        super().__init__(parent)
        self.sub_settings = sub_settings
        self.sub_engine = sub_engine
        self.current_lang = "en"
        self.audio_path: Optional[str] = None
        self._transcribe_thread: Optional[TranscribeWorker] = None

        self._init_ui()
        self.update_translations("en")

    def set_audio_path(self, path: Optional[str]):
        self.audio_path = path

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
        layout.setSpacing(12)
        layout.setContentsMargins(6, 6, 6, 6)

        # 1. Enable Subtitles Toggle & Actions
        self.group_main = QGroupBox()
        main_vbox = QVBoxLayout(self.group_main)

        self.chk_enable = QCheckBox()
        self.chk_enable.setChecked(self.sub_settings.enabled)
        self.chk_enable.stateChanged.connect(self._on_enable_toggled)
        main_vbox.addWidget(self.chk_enable)

        # STT Engine & AI Model selectors
        engine_grid = QGridLayout()
        engine_grid.setVerticalSpacing(6)
        engine_grid.setHorizontalSpacing(8)

        self.lbl_stt_engine = QLabel()
        self.combo_stt_engine = ModernComboBox()
        self.combo_stt_engine.currentIndexChanged.connect(self._on_stt_engine_changed)

        self.lbl_whisper_model = QLabel()
        self.combo_whisper_model = ModernComboBox()
        self.combo_whisper_model.currentIndexChanged.connect(self._on_whisper_model_changed)

        engine_grid.addWidget(self.lbl_stt_engine, 0, 0)
        engine_grid.addWidget(self.combo_stt_engine, 0, 1)
        engine_grid.addWidget(self.lbl_whisper_model, 1, 0)
        engine_grid.addWidget(self.combo_whisper_model, 1, 1)
        main_vbox.addLayout(engine_grid)

        action_row = QHBoxLayout()
        self.btn_auto_transcribe = QPushButton()
        self.btn_auto_transcribe.setObjectName("accentButton")
        self.btn_auto_transcribe.clicked.connect(self._start_transcription)

        self.combo_stt_lang = ModernComboBox()
        self.combo_stt_lang.addItem("العربية (Arabic)", "ar-SA")
        self.combo_stt_lang.addItem("English (US)", "en-US")

        action_row.addWidget(self.btn_auto_transcribe, 2)
        action_row.addWidget(self.combo_stt_lang, 1)
        main_vbox.addLayout(action_row)

        # Progress bar for transcription
        self.progress_stt = QProgressBar()
        self.progress_stt.setVisible(False)
        main_vbox.addWidget(self.progress_stt)

        file_btn_row = QHBoxLayout()
        self.btn_import_srt = QPushButton()
        self.btn_import_srt.clicked.connect(self._import_srt)
        self.btn_export_srt = QPushButton()
        self.btn_export_srt.clicked.connect(self._export_srt)

        file_btn_row.addWidget(self.btn_import_srt)
        file_btn_row.addWidget(self.btn_export_srt)
        main_vbox.addLayout(file_btn_row)

        layout.addWidget(self.group_main)

        # 2. Typography & Styling
        self.group_typography = QGroupBox()
        typo_grid = QGridLayout(self.group_typography)
        typo_grid.setVerticalSpacing(10)
        typo_grid.setHorizontalSpacing(10)

        # Font Family
        self.lbl_font = QLabel()
        self.combo_font = ModernComboBox()
        available_fonts = get_available_fonts()
        for f in available_fonts:
            self.combo_font.addItem(f)
        idx = self.combo_font.findText(self.sub_settings.font_family)
        if idx >= 0:
            self.combo_font.setCurrentIndex(idx)
        self.combo_font.currentTextChanged.connect(self._on_font_changed)
        typo_grid.addWidget(self.lbl_font, 0, 0)
        typo_grid.addWidget(self.combo_font, 0, 1)

        # Font Size Slider
        self.lbl_font_size = QLabel()
        self.slider_font_size = QSlider(Qt.Orientation.Horizontal)
        self.slider_font_size.setRange(16, 72)
        self.slider_font_size.setValue(self.sub_settings.font_size)
        self.slider_font_size.valueChanged.connect(self._on_font_size_changed)
        typo_grid.addWidget(self.lbl_font_size, 1, 0)
        typo_grid.addWidget(self.slider_font_size, 1, 1)

        # Colors (Text & Outline)
        self.lbl_colors = QLabel()
        col_row = QHBoxLayout()
        self.btn_text_color = QPushButton("Aa")
        self.btn_text_color.setToolTip("Text Color")
        self.btn_text_color.setStyleSheet(f"background-color: {self.sub_settings.text_color}; color: #000; font-weight: bold;")
        self.btn_text_color.clicked.connect(self._pick_text_color)

        self.btn_stroke_color = QPushButton("Aa")
        self.btn_stroke_color.setToolTip("Outline Color")
        self.btn_stroke_color.setStyleSheet(f"background-color: {self.sub_settings.stroke_color}; color: #FFF; font-weight: bold;")
        self.btn_stroke_color.clicked.connect(self._pick_stroke_color)

        col_row.addWidget(self.btn_text_color)
        col_row.addWidget(self.btn_stroke_color)
        typo_grid.addWidget(self.lbl_colors, 2, 0)
        typo_grid.addLayout(col_row, 2, 1)

        # Subtitle Style
        self.lbl_style = QLabel()
        self.combo_style = ModernComboBox()
        self.combo_style.addItem("Clean", "sub_style_clean")
        self.combo_style.addItem("Boxed", "sub_style_boxed")
        self.combo_style.addItem("Neon Glow", "sub_style_glow")
        self.combo_style.addItem("Karaoke", "sub_style_karaoke")
        idx = self.combo_style.findData(self.sub_settings.style)
        if idx >= 0:
            self.combo_style.setCurrentIndex(idx)
        self.combo_style.currentIndexChanged.connect(self._on_style_changed)
        typo_grid.addWidget(self.lbl_style, 3, 0)
        typo_grid.addWidget(self.combo_style, 3, 1)

        # Subtitle Y Position
        self.lbl_pos_y = QLabel()
        self.slider_pos_y = QSlider(Qt.Orientation.Horizontal)
        self.slider_pos_y.setRange(10, 95)
        self.slider_pos_y.setValue(int(self.sub_settings.pos_y))
        self.slider_pos_y.valueChanged.connect(self._on_pos_y_changed)
        typo_grid.addWidget(self.lbl_pos_y, 4, 0)
        typo_grid.addWidget(self.slider_pos_y, 4, 1)

        layout.addWidget(self.group_typography)

        # 3. Subtitle Editor Table
        self.group_table = QGroupBox("Subtitles Editor")
        table_vbox = QVBoxLayout(self.group_table)
        table_vbox.setSpacing(6)

        table_btn_row = QHBoxLayout()
        self.btn_add_line = QPushButton()
        self.btn_add_line.clicked.connect(self._add_subtitle_row)
        self.btn_del_line = QPushButton()
        self.btn_del_line.clicked.connect(self._delete_subtitle_row)

        table_btn_row.addWidget(self.btn_add_line)
        table_btn_row.addWidget(self.btn_del_line)
        table_vbox.addLayout(table_btn_row)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.cellChanged.connect(self._on_cell_changed)
        self.table.setMinimumHeight(180)
        table_vbox.addWidget(self.table)

        layout.addWidget(self.group_table)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def _on_enable_toggled(self, state: int):
        self.sub_settings.enabled = bool(state)
        self.settingsChanged.emit()

    def _on_font_changed(self, font_name: str):
        self.sub_settings.font_family = font_name
        self.settingsChanged.emit()

    def _on_font_size_changed(self, size: int):
        self.sub_settings.font_size = size
        self.settingsChanged.emit()

    def _pick_text_color(self):
        col = QColorDialog.getColor(QColor(self.sub_settings.text_color), self, "Text Color")
        if col.isValid():
            self.sub_settings.text_color = col.name().upper()
            self.btn_text_color.setStyleSheet(f"background-color: {self.sub_settings.text_color}; color: #000; font-weight: bold;")
            self.settingsChanged.emit()

    def _pick_stroke_color(self):
        col = QColorDialog.getColor(QColor(self.sub_settings.stroke_color), self, "Outline Color")
        if col.isValid():
            self.sub_settings.stroke_color = col.name().upper()
            self.btn_stroke_color.setStyleSheet(f"background-color: {self.sub_settings.stroke_color}; color: #FFF; font-weight: bold;")
            self.settingsChanged.emit()

    def _on_style_changed(self, idx: int):
        s_id = self.combo_style.currentData()
        if s_id:
            self.sub_settings.style = s_id
            self.settingsChanged.emit()

    def _on_pos_y_changed(self, val: int):
        self.sub_settings.pos_y = float(val)
        self.settingsChanged.emit()

    def _on_stt_engine_changed(self, idx: int):
        eng = self.combo_stt_engine.currentData() or "whisper"
        self.sub_settings.stt_engine = eng
        is_whisper = (eng == "whisper")
        self.lbl_whisper_model.setVisible(is_whisper)
        self.combo_whisper_model.setVisible(is_whisper)
        self.settingsChanged.emit()

    def _on_whisper_model_changed(self, idx: int):
        mdl = self.combo_whisper_model.currentData() or "small"
        self.sub_settings.whisper_model = mdl
        self.settingsChanged.emit()

    def _start_transcription(self):
        if not self.audio_path:
            t = TRANSLATIONS[self.current_lang]
            QMessageBox.warning(self, "Mawj", t["no_audio_loaded"])
            return

        lang = self.combo_stt_lang.currentData() or "ar-SA"
        stt_eng = self.combo_stt_engine.currentData() or "whisper"
        wh_mdl = self.combo_whisper_model.currentData() or "small"

        self.progress_stt.setVisible(True)
        self.progress_stt.setValue(0)
        self.btn_auto_transcribe.setEnabled(False)

        self._transcribe_thread = TranscribeWorker(
            self.sub_engine, self.audio_path, lang,
            stt_engine=stt_eng, whisper_model=wh_mdl
        )
        self._transcribe_thread.progress.connect(self.progress_stt.setValue)
        self._transcribe_thread.finished.connect(self._on_transcribe_finished)
        self._transcribe_thread.failed.connect(self._on_transcribe_failed)
        self._transcribe_thread.start()

    def _on_transcribe_finished(self, items):
        self.progress_stt.setVisible(False)
        self.btn_auto_transcribe.setEnabled(True)
        self.refresh_table()
        self.subtitlesChanged.emit()
        t = TRANSLATIONS[self.current_lang]
        QMessageBox.information(self, "Mawj", t["transcribe_success"].format(count=len(items)))

    def _on_transcribe_failed(self, err: str):
        self.progress_stt.setVisible(False)
        self.btn_auto_transcribe.setEnabled(True)
        t = TRANSLATIONS[self.current_lang]
        QMessageBox.warning(self, "Mawj", f"{t['transcribe_fail']}\n({err})")

    def _import_srt(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import SRT / VTT", "", "Subtitle Files (*.srt *.vtt);;All Files (*.*)")
        if path:
            self.sub_engine.import_srt(path)
            self.refresh_table()
            self.subtitlesChanged.emit()

    def _export_srt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export SRT", "subtitles.srt", "SRT Subtitles (*.srt)")
        if path:
            self.sub_engine.export_srt(path)

    def refresh_table(self):
        """Populate QTableWidget with items from SubtitleEngine."""
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.sub_engine.items))
        for row, item in enumerate(self.sub_engine.items):
            item_start = QTableWidgetItem(f"{item.start_time:.2f}")
            item_end = QTableWidgetItem(f"{item.end_time:.2f}")
            item_text = QTableWidgetItem(item.text)
            self.table.setItem(row, 0, item_start)
            self.table.setItem(row, 1, item_end)
            self.table.setItem(row, 2, item_text)
        self.table.blockSignals(False)

    def _on_cell_changed(self, row: int, col: int):
        if row >= len(self.sub_engine.items):
            return
        item = self.sub_engine.items[row]
        widget_item = self.table.item(row, col)
        if not widget_item:
            return
        text = widget_item.text()
        try:
            if col == 0:
                item.start_time = float(text)
            elif col == 1:
                item.end_time = float(text)
            elif col == 2:
                item.text = text
            self.subtitlesChanged.emit()
        except ValueError:
            pass

    def _add_subtitle_row(self):
        # Default 2-second block following last item or at 0
        last_end = self.sub_engine.items[-1].end_time if self.sub_engine.items else 0.0
        self.sub_engine.add_item(start=last_end, end=last_end + 2.5, text="نص جديد / New Line")
        self.refresh_table()
        self.subtitlesChanged.emit()

    def _delete_subtitle_row(self):
        curr_row = self.table.currentRow()
        if curr_row >= 0:
            self.sub_engine.remove_item(curr_row)
            self.refresh_table()
            self.subtitlesChanged.emit()

    def update_translations(self, lang: str):
        self.current_lang = lang
        t = TRANSLATIONS[lang]

        self.group_main.setTitle(t["subtitles_section"])
        self.chk_enable.setText(t["enable_subtitles"])
        self.lbl_stt_engine.setText(t["stt_engine_label"])
        self.lbl_whisper_model.setText(t["whisper_model_label"])

        curr_eng = self.combo_stt_engine.currentData() or self.sub_settings.stt_engine
        self.combo_stt_engine.blockSignals(True)
        self.combo_stt_engine.clear()
        self.combo_stt_engine.addItem(t["engine_whisper"], "whisper")
        self.combo_stt_engine.addItem(t["engine_google"], "google")
        eng_idx = self.combo_stt_engine.findData(curr_eng)
        if eng_idx >= 0:
            self.combo_stt_engine.setCurrentIndex(eng_idx)
        self.combo_stt_engine.blockSignals(False)

        curr_mdl = self.combo_whisper_model.currentData() or self.sub_settings.whisper_model
        self.combo_whisper_model.blockSignals(True)
        self.combo_whisper_model.clear()
        self.combo_whisper_model.addItem(t["model_small"], "small")
        self.combo_whisper_model.addItem(t["model_base"], "base")
        self.combo_whisper_model.addItem(t["model_medium"], "medium")
        self.combo_whisper_model.addItem(t["model_large"], "large-v3-turbo")
        mdl_idx = self.combo_whisper_model.findData(curr_mdl)
        if mdl_idx >= 0:
            self.combo_whisper_model.setCurrentIndex(mdl_idx)
        self.combo_whisper_model.blockSignals(False)

        is_whisper = (curr_eng == "whisper")
        self.lbl_whisper_model.setVisible(is_whisper)
        self.combo_whisper_model.setVisible(is_whisper)

        self.btn_auto_transcribe.setText(t["auto_transcribe"])
        self.btn_import_srt.setText(t["import_srt"])
        self.btn_export_srt.setText(t["export_srt"])

        self.group_typography.setTitle(t["font_family_label"])
        self.lbl_font.setText(t["font_family_label"])
        self.lbl_font_size.setText(t["font_size_label"])
        self.lbl_colors.setText(f"{t['font_color_label']} / {t['font_stroke_label']}")
        self.lbl_style.setText(t["subtitle_style_label"])
        self.lbl_pos_y.setText(t["sub_pos_y_label"])

        # Update style combo labels
        curr_data = self.combo_style.currentData()
        self.combo_style.blockSignals(True)
        self.combo_style.clear()
        self.combo_style.addItem(t["sub_style_clean"], "sub_style_clean")
        self.combo_style.addItem(t["sub_style_boxed"], "sub_style_boxed")
        self.combo_style.addItem(t["sub_style_glow"], "sub_style_glow")
        self.combo_style.addItem(t["sub_style_karaoke"], "sub_style_karaoke")
        idx = self.combo_style.findData(curr_data)
        if idx >= 0:
            self.combo_style.setCurrentIndex(idx)
        self.combo_style.blockSignals(False)

        self.group_table.setTitle(t["subtitles_section"])
        self.btn_add_line.setText(f"+ {t['add_subtitle_line']}")
        self.btn_del_line.setText(f"- {t['delete_subtitle_line']}")
        self.table.setHorizontalHeaderLabels([t["sub_col_start"], t["sub_col_end"], t["sub_col_text"]])

        # Align default subtitle font with active interface language
        if hasattr(self, "combo_font"):
            if lang == "ar" and self.combo_font.currentText() == "Segoe UI":
                idx = self.combo_font.findText("Cairo")
                if idx >= 0:
                    self.combo_font.setCurrentIndex(idx)
            elif lang == "en" and self.combo_font.currentText() == "Cairo":
                idx = self.combo_font.findText("Segoe UI")
                if idx >= 0:
                    self.combo_font.setCurrentIndex(idx)

