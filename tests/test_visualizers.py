"""
Unit Tests for Visualizer Styles in Mawj
Ensures all visualizer renderers operate on QPainter canvases correctly.
"""

import sys
import numpy as np
import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor
from PyQt6.QtCore import QRectF

from mawj.config import WAVEFORM_STYLES
from mawj.visualizers import get_visualizer


@pytest.fixture(scope="session")
def qapp():
    """Ensure QApplication instance exists for GUI/Painter tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_visualizer_registry(qapp):
    """Test retrieving each registered visualizer style."""
    for style_id, name_en, name_ar in WAVEFORM_STYLES:
        vis = get_visualizer(style_id)
        assert vis is not None, f"Visualizer for style '{style_id}' not found!"


def test_visualizers_render_cleanly(qapp):
    """Test rendering each visualizer style onto a QImage surface without errors."""
    width, height = 640, 360
    img = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    
    # Synthetic spectrum data
    spectrum = np.linspace(0.1, 0.9, 48, dtype=np.float32)
    colors = [QColor("#00F2FE"), QColor("#9B51E0")]
    target_rect = QRectF(50, 50, 540, 260)

    for style_id, _, _ in WAVEFORM_STYLES:
        img.fill(QColor(0, 0, 0, 0))
        painter = QPainter(img)
        assert painter.isActive()

        vis = get_visualizer(style_id)
        # Render at different time points and glow settings
        vis.render(painter, target_rect, spectrum, colors, glow=0.8, time_sec=1.5)
        painter.end()
        
        # Verify that something was actually drawn (not an empty blank image)
        # Check non-transparent pixels exist
        has_colored_pixels = False
        for y in range(int(target_rect.top()), int(target_rect.bottom()), 10):
            for x in range(int(target_rect.left()), int(target_rect.right()), 10):
                pixel = img.pixelColor(x, y)
                if pixel.alpha() > 0:
                    has_colored_pixels = True
                    break
            if has_colored_pixels:
                break
                
        assert has_colored_pixels, f"Visualizer {style_id} did not paint any pixels to canvas!"

