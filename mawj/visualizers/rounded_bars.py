"""
Rounded EQ Visualizer for Mawj (مَوْج)
Clean, modern, studio-grade equalizer bars.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QColor, QBrush

from mawj.visualizers.base import BaseVisualizer


class RoundedBarsVisualizer(BaseVisualizer):
    """Render clean, rounded equalizer bars."""

    def render(
        self,
        painter: QPainter,
        rect: QRectF,
        spectrum: np.ndarray,
        colors: List[QColor],
        glow: float = 0.8,
        time_sec: float = 0.0
    ):
        num_bars = len(spectrum)
        if num_bars == 0:
            return

        width = rect.width()
        height = rect.height()
        bar_slot = width / num_bars
        bar_width = max(3.0, bar_slot * 0.75)
        spacing = bar_slot - bar_width
        baseline_y = rect.bottom()

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        for i, val in enumerate(spectrum):
            val = float(val)
            bar_h = max(4.0, val * height * 0.96)
            x = rect.left() + i * bar_slot + spacing / 2.0
            y = baseline_y - bar_h
            
            bar_rect = QRectF(x, y, bar_width, bar_h)
            radius = min(bar_width / 2.0, 8.0)
            
            # Subtle gradient across bar or using palette
            col = self.interpolate_color(colors, i / max(1, num_bars - 1))
            painter.setBrush(QBrush(col))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(bar_rect, radius, radius)

        painter.restore()

