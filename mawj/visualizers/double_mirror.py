"""
Dual Horizon Mirror Visualizer for Mawj (مَوْج)
Symmetrical top and bottom equalizer bars mirrored across the central horizon.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush

from mawj.visualizers.base import BaseVisualizer


class DoubleMirrorVisualizer(BaseVisualizer):
    """Renders symmetrical mirrored equalizer bars across horizontal midpoint."""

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
        bar_width = max(2.5, bar_slot * 0.7)
        spacing = bar_slot - bar_width
        center_y = rect.center().y()
        max_half_h = (height / 2.0) * 0.92

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Draw subtle center horizon guideline
        line_pen = QPen(QColor(255, 255, 255, 30), 1.0)
        painter.setPen(line_pen)
        painter.drawLine(QPointF(rect.left(), center_y), QPointF(rect.right(), center_y))

        for i, val in enumerate(spectrum):
            val = float(val)
            half_h = max(3.0, val * max_half_h)
            x = rect.left() + i * bar_slot + spacing / 2.0
            
            # Upper bar
            y_top = center_y - half_h
            total_h = half_h * 2.0
            full_rect = QRectF(x, y_top, bar_width, total_h)
            radius = bar_width / 2.0
            
            col = self.interpolate_color(colors, i / max(1, num_bars - 1))
            
            # Glow
            if glow > 0.1:
                g_col = QColor(col)
                g_col.setAlpha(int(50 * glow))
                g_pad = bar_width * 0.5
                painter.setBrush(QBrush(g_col))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(
                    QRectF(x - g_pad, y_top - g_pad, bar_width + g_pad * 2, total_h + g_pad * 2),
                    radius + g_pad, radius + g_pad
                )

            grad = self.create_linear_gradient(
                QPointF(x, y_top),
                QPointF(x, center_y + half_h),
                colors
            )
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(full_rect, radius, radius)

        painter.restore()

