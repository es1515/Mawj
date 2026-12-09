"""
GUI Integration Tests for Mawj (مَوْج)
"""

import sys
import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from mawj.gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_main_window_initialization(qapp):
    """Test MainWindow startup, sub-components, and initial English LTR state."""
    window = MainWindow()
    assert window is not None
    assert window.audio_processor is not None
    assert window.subtitle_engine is not None
    assert window.canvas is not None
    assert window.tab_widget.count() == 3

    # Check that initial default language is English
    assert window.current_lang == "en"
    assert QApplication.layoutDirection() == Qt.LayoutDirection.LeftToRight


def test_language_toggle(qapp):
    """Test switching languages between English (LTR) and Arabic (RTL)."""
    window = MainWindow()

    # Switch to Arabic
    window.set_language("ar")
    assert window.current_lang == "ar"
    assert QApplication.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert "شكل الموجة" in window.tab_widget.tabText(0)

    # Switch back to English
    window.set_language("en")
    assert window.current_lang == "en"
    assert QApplication.layoutDirection() == Qt.LayoutDirection.LeftToRight
    assert "Waveform" in window.tab_widget.tabText(0)


def test_canvas_bounds_and_drag(qapp):
    """Test canvas geometry and mouse drag position updating."""
    window = MainWindow()
    window.resize(1000, 700)
    canvas = window.canvas

    bounds = canvas.get_canvas_bounds()
    assert bounds.width() > 100
    assert bounds.height() > 100

    # Initial position
    assert window.vis_settings.pos_x == 50.0
    assert window.vis_settings.pos_y == 80.0

    # Simulate position change from canvas
    canvas.waveformPositionChanged.emit(65.0, 45.0)
    assert window.panel_controls.slider_pos_x.value() == 65
    assert window.panel_controls.slider_pos_y.value() == 45


def test_subtitle_table_row_management(qapp):
    """Test adding and removing subtitle rows through GUI controls."""
    window = MainWindow()
    panel = window.panel_subtitles

    initial_count = panel.table.rowCount()
    assert initial_count == 0

    # Add line
    panel._add_subtitle_row()
    assert panel.table.rowCount() == 1
    assert len(window.subtitle_engine.items) == 1

    # Add second line
    panel._add_subtitle_row()
    assert panel.table.rowCount() == 2
    assert len(window.subtitle_engine.items) == 2

    # Select and delete row
    panel.table.setCurrentCell(0, 0)
    panel._delete_subtitle_row()
    assert panel.table.rowCount() == 1
    assert len(window.subtitle_engine.items) == 1


def test_custom_title_bar_and_modern_combobox(qapp):
    """Test custom frameless title bar controls and modern dropdowns."""
    window = MainWindow()
    assert window.title_bar is not None
    assert window.title_bar.btn_min is not None
    assert window.title_bar.btn_max is not None
    assert window.title_bar.btn_close is not None

    # Test title bar maximize toggle
    assert not window.isMaximized()
    window.title_bar._toggle_maximize()
    assert window.isMaximized()
    window.title_bar._toggle_maximize()
    assert not window.isMaximized()

    # Test ModernComboBox in panels
    assert window.panel_controls.combo_style.__class__.__name__ == "ModernComboBox"
    assert window.panel_controls.combo_color.__class__.__name__ == "ModernComboBox"
    assert window.panel_subtitles.combo_font.__class__.__name__ == "ModernComboBox"
    assert window.panel_export.combo_aspect.__class__.__name__ == "ModernComboBox"


def test_flexible_aspect_ratio_detection(qapp):
    """Test dynamic canvas aspect ratio detection when an image is loaded."""
    window = MainWindow()
    # Trigger image dimensions detected (e.g. 1080x1080 square image)
    window.canvas.imageDimensionsDetected.emit(1080, 1080)
    assert window.panel_export.export_settings.width == 1080
    assert window.panel_export.export_settings.height == 1080
    assert window.canvas.virtual_width == 1080
    assert window.canvas.virtual_height == 1080




def test_labels_keep_ampersands_and_distinct_sections(qapp):
    from mawj.gui.main_window import MainWindow
    from mawj.config import SubtitleSettings, VisualizerSettings
    window = MainWindow()
    window.set_language("en")
    assert window.btn_panel_guide.text().endswith("Guide && About")  # shown as "Guide & About"
    panel = window.panel_subtitles
    assert panel.group_main.title() != panel.group_table.title()
    # Default subtitle position sits above the default (bottom) waveform band
    vis = VisualizerSettings()
    assert SubtitleSettings().pos_y < vis.pos_y - vis.height / 2
    window.close()
