"""
Neon Bars Visualizer for Mawj (مَوْج)
Features rounded neon bars, vibrant gradients, and floating peak caps.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QBrush

from mawj.visualizers.base import BaseVisualizer


class NeonBarsVisualizer(BaseVisualizer):
    """Render glowing neon bars with floating peak points."""

    def __init__(self):
        super().__init__()
        self.peaks: np.ndarray = np.array([])
        self.peak_decay = 0.015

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

        # Update peak caps
        if len(self.peaks) != num_bars:
            self.peaks = np.copy(spectrum)
        else:
            self.peaks = np.maximum(spectrum, self.peaks - self.peak_decay)

        width = rect.width()
        height = rect.height()
        bar_slot = width / num_bars
        bar_width = max(2.0, bar_slot * 0.7)
        spacing = bar_slot - bar_width
        
        baseline_y = rect.bottom()
        
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # 1. Subtle glow pass if glow > 0.1
        if glow > 0.1:
            for i, val in enumerate(spectrum):
                val = float(val)
                bar_h = max(3.0, val * height * 0.95)
                x = rect.left() + i * bar_slot + spacing / 2.0
                y = baseline_y - bar_h
                
                col = self.interpolate_color(colors, i / max(1, num_bars - 1))
                glow_col = QColor(col)
                glow_col.setAlpha(int(60 * glow))
                
                glow_pad = bar_width * 0.6
                glow_rect = QRectF(x - glow_pad, y - glow_pad, bar_width + glow_pad * 2, bar_h + glow_pad)
                radius = (bar_width + glow_pad * 2) / 2.0
                
                painter.setBrush(QBrush(glow_col))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(glow_rect, radius, radius)

        # 2. Main Crisp Bars with Vertical Gradient
        for i, val in enumerate(spectrum):
            val = float(val)
            bar_h = max(3.0, val * height * 0.95)
            x = rect.left() + i * bar_slot + spacing / 2.0
            y = baseline_y - bar_h
            
            bar_rect = QRectF(x, y, bar_width, bar_h)
            radius = bar_width / 2.0
            
            grad = self.create_linear_gradient(
                QPointF(x, baseline_y),
                QPointF(x, y),
                colors
            )
            
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(bar_rect, radius, radius)

            # Floating peak dot
            peak_val = float(self.peaks[i])
            peak_y = baseline_y - peak_val * height * 0.95 - bar_width * 0.5
            if peak_y < y - 4.0:
                peak_col = self.interpolate_color(colors, i / max(1, num_bars - 1))
                peak_col.setAlpha(220)
                painter.setBrush(QBrush(peak_col))
                painter.drawEllipse(QPointF(x + bar_width / 2.0, peak_y), bar_width * 0.45, bar_width * 0.45)

        painter.restore()

