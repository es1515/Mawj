"""
Controls Panel for Waveform Customization in Mawj (مَوْج)
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QSlider, QGroupBox, QFileDialog,
    QColorDialog, QScrollArea, QFrame, QCheckBox
)
from PyQt6.QtGui import QColor

from mawj.config import (
    TRANSLATIONS, WAVEFORM_STYLES, PRESET_GRADIENTS, ui_label,
    VisualizerSettings
)
from mawj.gui.custom_widgets import ModernComboBox


class ControlsPanel(QWidget):
    """Control panel for managing media inputs and waveform appearance."""

    audioLoaded = pyqtSignal(str)       # path
    videoLoaded = pyqtSignal(str)       # path
    backgroundLoaded = pyqtSignal(str)  # path
    audioCleared = pyqtSignal()
    backgroundCleared = pyqtSignal()
    settingsChanged = pyqtSignal()

    def __init__(self, vis_settings: VisualizerSettings, parent=None):
        super().__init__(parent)
        self.vis_settings = vis_settings
        self.current_lang = "en"

        self._init_ui()
        self.update_translations("en")

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(10)

        # Scroll Area for comfortable layout on any screen height
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(14)
        layout.setContentsMargins(6, 6, 6, 6)

        # ---------------- 1. Media Source ----------------
        self.group_media = QGroupBox()
        media_vbox = QVBoxLayout(self.group_media)
        media_vbox.setSpacing(8)

        btn_row = QHBoxLayout()
        self.btn_audio = QPushButton()
        self.btn_audio.clicked.connect(self._browse_audio)
        self.btn_video = QPushButton()
        self.btn_video.clicked.connect(self._browse_video)
        self.btn_bg = QPushButton()
        self.btn_bg.clicked.connect(self._browse_background)

        btn_row.addWidget(self.btn_audio)
        btn_row.addWidget(self.btn_video)
        btn_row.addWidget(self.btn_bg)
        media_vbox.addLayout(btn_row)

        # Audio status row with clear button
        audio_info_row = QHBoxLayout()
        audio_info_row.setSpacing(6)
        self.lbl_audio_status = QLabel()
        self.lbl_audio_status.setStyleSheet("color: #00F2FE; font-weight: 500;")

        self.btn_clear_audio = QPushButton("✕")
        self.btn_clear_audio.setObjectName("btnClearMedia")
        self.btn_clear_audio.setFixedSize(22, 22)
        self.btn_clear_audio.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_audio.setToolTip("Remove / Clear selected audio")
        self.btn_clear_audio.setVisible(False)
        self.btn_clear_audio.clicked.connect(self._on_clear_audio_clicked)

        audio_info_row.addWidget(self.lbl_audio_status, 1)
        audio_info_row.addWidget(self.btn_clear_audio)
        media_vbox.addLayout(audio_info_row)

        # Background status row with clear button
        bg_info_row = QHBoxLayout()
        bg_info_row.setSpacing(6)
        self.lbl_bg_status = QLabel()
        self.lbl_bg_status.setStyleSheet("color: #94A3B8; font-size: 11px;")

        self.btn_clear_bg = QPushButton("✕")
        self.btn_clear_bg.setObjectName("btnClearMedia")
        self.btn_clear_bg.setFixedSize(22, 22)
        self.btn_clear_bg.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_bg.setToolTip("Remove / Clear selected background")
        self.btn_clear_bg.setVisible(False)
        self.btn_clear_bg.clicked.connect(self._on_clear_bg_clicked)

        bg_info_row.addWidget(self.lbl_bg_status, 1)
        bg_info_row.addWidget(self.btn_clear_bg)
        media_vbox.addLayout(bg_info_row)

        layout.addWidget(self.group_media)

        # ---------------- 2. Waveform Style & Appearance ----------------
        self.group_waveform = QGroupBox()
        wave_grid = QGridLayout(self.group_waveform)
        wave_grid.setVerticalSpacing(10)
        wave_grid.setHorizontalSpacing(10)

        # Enable / Disable Waveform Checkbox
        self.chk_enable_vis = QCheckBox()
        self.chk_enable_vis.setChecked(self.vis_settings.enabled)
        self.chk_enable_vis.stateChanged.connect(self._on_vis_enable_toggled)
        wave_grid.addWidget(self.chk_enable_vis, 0, 0, 1, 2)

        # Style Selector
        self.lbl_style = QLabel()
        self.combo_style = ModernComboBox()
        for s_id, name_en, name_ar in WAVEFORM_STYLES:
            self.combo_style.addItem(name_ar, s_id)
        self.combo_style.currentIndexChanged.connect(self._on_style_changed)
        wave_grid.addWidget(self.lbl_style, 1, 0)
        wave_grid.addWidget(self.combo_style, 1, 1)

        # Color Palette Selector
        self.lbl_color = QLabel()
        self.combo_color = ModernComboBox()
        for c_id, c_data in PRESET_GRADIENTS.items():
            self.combo_color.addItem(c_data["name_ar"], c_id)
        self.combo_color.currentIndexChanged.connect(self._on_color_changed)
        wave_grid.addWidget(self.lbl_color, 2, 0)

        col_row = QHBoxLayout()
        col_row.addWidget(self.combo_color, 1)
        self.btn_custom_color = QPushButton("●")
        self.btn_custom_color.setToolTip("Custom Color")
        self.btn_custom_color.setFixedWidth(36)
        self.btn_custom_color.clicked.connect(self._pick_custom_color)
        col_row.addWidget(self.btn_custom_color)
        wave_grid.addLayout(col_row, 2, 1)

        # Bar Count Slider
        self.lbl_bars = QLabel()
        self.slider_bars = QSlider(Qt.Orientation.Horizontal)
        self.slider_bars.setRange(16, 96)
        self.slider_bars.setValue(self.vis_settings.bar_count)
        self.slider_bars.valueChanged.connect(self._on_bars_changed)
        wave_grid.addWidget(self.lbl_bars, 3, 0)
        wave_grid.addWidget(self.slider_bars, 3, 1)

        # Smoothness Slider
        self.lbl_smooth = QLabel()
        self.slider_smooth = QSlider(Qt.Orientation.Horizontal)
        self.slider_smooth.setRange(10, 95)
        self.slider_smooth.setValue(int(self.vis_settings.smoothness * 100))
        self.slider_smooth.valueChanged.connect(self._on_smoothness_changed)
        wave_grid.addWidget(self.lbl_smooth, 4, 0)
        wave_grid.addWidget(self.slider_smooth, 4, 1)

        # Glow Intensity Slider
        self.lbl_glow = QLabel()
        self.slider_glow = QSlider(Qt.Orientation.Horizontal)
        self.slider_glow.setRange(0, 100)
        self.slider_glow.setValue(int(self.vis_settings.glow_intensity * 100))
        self.slider_glow.valueChanged.connect(self._on_glow_changed)
        wave_grid.addWidget(self.lbl_glow, 5, 0)
        wave_grid.addWidget(self.slider_glow, 5, 1)

        layout.addWidget(self.group_waveform)

        # ---------------- 3. Position & Size ----------------
        self.group_pos = QGroupBox()
        pos_grid = QGridLayout(self.group_pos)
        pos_grid.setVerticalSpacing(10)
        pos_grid.setHorizontalSpacing(10)

        # Horizontal Pos X
        self.lbl_pos_x = QLabel()
        self.slider_pos_x = QSlider(Qt.Orientation.Horizontal)
        self.slider_pos_x.setRange(10, 90)
        self.slider_pos_x.setValue(int(self.vis_settings.pos_x))
        self.slider_pos_x.valueChanged.connect(self._on_pos_x_changed)
        pos_grid.addWidget(self.lbl_pos_x, 0, 0)
        pos_grid.addWidget(self.slider_pos_x, 0, 1)

        # Vertical Pos Y
        self.lbl_pos_y = QLabel()
        self.slider_pos_y = QSlider(Qt.Orientation.Horizontal)
        self.slider_pos_y.setRange(10, 95)
        self.slider_pos_y.setValue(int(self.vis_settings.pos_y))
        self.slider_pos_y.valueChanged.connect(self._on_pos_y_changed)
        pos_grid.addWidget(self.lbl_pos_y, 1, 0)
        pos_grid.addWidget(self.slider_pos_y, 1, 1)

        # Width
        self.lbl_width = QLabel()
        self.slider_width = QSlider(Qt.Orientation.Horizontal)
        self.slider_width.setRange(20, 100)
        self.slider_width.setValue(int(self.vis_settings.width))
        self.slider_width.valueChanged.connect(self._on_width_changed)
        pos_grid.addWidget(self.lbl_width, 2, 0)
        pos_grid.addWidget(self.slider_width, 2, 1)

        # Height
        self.lbl_height = QLabel()
        self.slider_height = QSlider(Qt.Orientation.Horizontal)
        self.slider_height.setRange(8, 70)
        self.slider_height.setValue(int(self.vis_settings.height))
        self.slider_height.valueChanged.connect(self._on_height_changed)
        pos_grid.addWidget(self.lbl_height, 3, 0)
        pos_grid.addWidget(self.slider_height, 3, 1)

        # Quick Alignment Buttons
        align_row = QHBoxLayout()
        self.btn_align_bottom = QPushButton()
        self.btn_align_bottom.clicked.connect(lambda: self.set_pos_y(82.0))
        self.btn_align_center = QPushButton()
        self.btn_align_center.clicked.connect(lambda: self.set_pos_y(50.0))
        self.btn_align_top = QPushButton()
        self.btn_align_top.clicked.connect(lambda: self.set_pos_y(25.0))

        align_row.addWidget(self.btn_align_bottom)
        align_row.addWidget(self.btn_align_center)
        align_row.addWidget(self.btn_align_top)
        pos_grid.addLayout(align_row, 4, 0, 1, 2)

        layout.addWidget(self.group_pos)
        layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def set_pos_y(self, y: float):
        self.vis_settings.pos_y = y
        self.slider_pos_y.setValue(int(y))
        self.settingsChanged.emit()

    def sync_position_from_canvas(self, x: float, y: float):
        """Update sliders when waveform is dragged on the preview canvas."""
        self.slider_pos_x.blockSignals(True)
        self.slider_pos_y.blockSignals(True)
        self.slider_pos_x.setValue(int(x))
        self.slider_pos_y.setValue(int(y))
        self.slider_pos_x.blockSignals(False)
        self.slider_pos_y.blockSignals(False)

    def _on_vis_enable_toggled(self, state: int):
        self.vis_settings.enabled = (state == 2)
        self.settingsChanged.emit()

    def _browse_audio(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Audio File", "",
            "Audio Files (*.mp3 *.wav *.aac *.flac *.ogg *.m4a);;All Files (*.*)"
        )
        if path:
            self.audioLoaded.emit(path)

    def _browse_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Video File", "",
            "Video Files (*.mp4 *.mov *.mkv *.avi *.webm);;All Files (*.*)"
        )
        if path:
            self.videoLoaded.emit(path)

    def _browse_background(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Background", "",
            "Media Files (*.png *.jpg *.jpeg *.webp *.mp4 *.mov);;Images (*.png *.jpg *.jpeg *.webp);;Videos (*.mp4 *.mov);;All Files (*.*)"
        )
        if path:
            self.backgroundLoaded.emit(path)

    def _pick_custom_color(self):
        col = QColorDialog.getColor(QColor(self.vis_settings.custom_colors[0]), self, "Pick Waveform Color")
        if col.isValid():
            hex_col = col.name().upper()
            self.vis_settings.color_preset = "custom"
            self.vis_settings.custom_colors = [hex_col, "#9B51E0"]
            self.settingsChanged.emit()

    def _on_style_changed(self, idx: int):
        s_id = self.combo_style.currentData()
        if s_id:
            self.vis_settings.style = s_id
            self.settingsChanged.emit()

    def _on_color_changed(self, idx: int):
        c_id = self.combo_color.currentData()
        if c_id:
            self.vis_settings.color_preset = c_id
            self.settingsChanged.emit()

    def _on_bars_changed(self, val: int):
        self.vis_settings.bar_count = val
        self.settingsChanged.emit()

    def _on_smoothness_changed(self, val: int):
        self.vis_settings.smoothness = val / 100.0
        self.settingsChanged.emit()

    def _on_glow_changed(self, val: int):
        self.vis_settings.glow_intensity = val / 100.0
        self.settingsChanged.emit()

    def _on_pos_x_changed(self, val: int):
        self.vis_settings.pos_x = float(val)
        self.settingsChanged.emit()

    def _on_pos_y_changed(self, val: int):
        self.vis_settings.pos_y = float(val)
        self.settingsChanged.emit()

    def _on_width_changed(self, val: int):
        self.vis_settings.width = float(val)
        self.settingsChanged.emit()

    def _on_height_changed(self, val: int):
        self.vis_settings.height = float(val)
        self.settingsChanged.emit()

    def update_translations(self, lang: str):
        self.current_lang = lang
        t = TRANSLATIONS[lang]

        self.group_media.setTitle(t["file_section"])
        self.btn_audio.setText(t["load_audio"])
        self.btn_video.setText(t["load_video"])
        self.btn_bg.setText(t["load_background"])

        if not hasattr(self, "_audio_file_name") or not self._audio_file_name:
            self.lbl_audio_status.setText(t["no_audio_loaded"])
        if not hasattr(self, "_bg_file_name") or not self._bg_file_name:
            self.lbl_bg_status.setText(t["no_bg_loaded"])

        self.group_waveform.setTitle(ui_label(t["waveform_section"]))
        self.chk_enable_vis.setText(t["enable_waveform"])
        self.lbl_style.setText(t["style_label"])
        self.lbl_color.setText(t["preset_color_label"])
        self.lbl_bars.setText(t["bar_count_label"])
        self.lbl_smooth.setText(t["smoothness_label"])
        self.lbl_glow.setText(t["glow_intensity_label"])

        # Update style combo texts
        curr_style = self.combo_style.currentData()
        self.combo_style.blockSignals(True)
        self.combo_style.clear()
        for s_id, n_en, n_ar in WAVEFORM_STYLES:
            self.combo_style.addItem(n_ar if lang == "ar" else n_en, s_id)
        idx = self.combo_style.findData(curr_style)
        if idx >= 0:
            self.combo_style.setCurrentIndex(idx)
        self.combo_style.blockSignals(False)

        # Update color combo texts
        curr_col = self.combo_color.currentData()
        self.combo_color.blockSignals(True)
        self.combo_color.clear()
        for c_id, c_data in PRESET_GRADIENTS.items():
            self.combo_color.addItem(c_data["name_ar"] if lang == "ar" else c_data["name_en"], c_id)
        idx = self.combo_color.findData(curr_col)
        if idx >= 0:
            self.combo_color.setCurrentIndex(idx)
        self.combo_color.blockSignals(False)

        self.group_pos.setTitle(ui_label(t["waveform_pos_size"]))
        self.lbl_pos_x.setText(t["pos_x_label"])
        self.lbl_pos_y.setText(t["pos_y_label"])
        self.lbl_width.setText(t["width_label"])
        self.lbl_height.setText(t["height_label"])

        self.btn_align_bottom.setText(t["align_bottom"])
        self.btn_align_center.setText(t["align_center"])
        self.btn_align_top.setText(t["align_top"])

    def set_audio_info(self, name: str, duration: float):
        self._audio_file_name = name
        t = TRANSLATIONS[self.current_lang]
        self.lbl_audio_status.setText(t["audio_loaded"].format(name=name, duration=duration))
        self.btn_clear_audio.setVisible(True)

    def set_bg_info(self, name: str):
        self._bg_file_name = name
        t = TRANSLATIONS[self.current_lang]
        self.lbl_bg_status.setText(t["bg_loaded"].format(name=name))
        self.btn_clear_bg.setVisible(True)

    def _on_clear_audio_clicked(self):
        self._audio_file_name = None
        self.btn_clear_audio.setVisible(False)
        t = TRANSLATIONS[self.current_lang]
        self.lbl_audio_status.setText(t["no_audio_loaded"])
        self.audioCleared.emit()

    def _on_clear_bg_clicked(self):
        self._bg_file_name = None
        self.btn_clear_bg.setVisible(False)
        t = TRANSLATIONS[self.current_lang]
        self.lbl_bg_status.setText(t["no_bg_loaded"])
        self.backgroundCleared.emit()

