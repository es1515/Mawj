"""
Radial Circular Spectrum Visualizer for Mawj (مَوْج)
Renders a glowing circular waveform that pulses and rotates gently to the rhythm.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QPen

from mawj.visualizers.base import BaseVisualizer


class RadialCircleVisualizer(BaseVisualizer):
    """Renders outward radiating bars in a circular orbit."""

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

        center = rect.center()
        max_radius = min(rect.width(), rect.height()) / 2.0
        base_radius = max_radius * 0.45
        available_bar_len = max_radius * 0.50

        # Gentle rotation over time
        angle_offset = (time_sec * 25.0) % 360.0

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # 1. Inner glowing ring
        avg_energy = float(np.mean(spectrum))
        ring_radius = base_radius + avg_energy * (max_radius * 0.08)
        
        inner_col = self.interpolate_color(colors, 0.2)
        if glow > 0.1:
            glow_ring = QPen(inner_col)
            glow_ring.setWidthF(6.0)
            c = glow_ring.color()
            c.setAlpha(int(60 * glow))
            glow_ring.setColor(c)
            painter.setPen(glow_ring)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(center, ring_radius, ring_radius)

        ring_pen = QPen(inner_col)
        ring_pen.setWidthF(2.5)
        painter.setPen(ring_pen)
        painter.drawEllipse(center, ring_radius, ring_radius)

        # 2. Radiating Bars
        angle_step = 360.0 / num_bars
        for i, val in enumerate(spectrum):
            angle_deg = angle_offset + i * angle_step
            angle_rad = np.radians(angle_deg)
            
            bar_len = max(3.0, float(val) * available_bar_len)
            cos_a = np.cos(angle_rad)
            sin_a = np.sin(angle_rad)
            
            p_start = QPointF(
                center.x() + ring_radius * cos_a,
                center.y() + ring_radius * sin_a
            )
            p_end = QPointF(
                center.x() + (ring_radius + bar_len) * cos_a,
                center.y() + (ring_radius + bar_len) * sin_a
            )
            
            col = self.interpolate_color(colors, (i / num_bars))
            bar_width = max(2.0, (2.0 * np.pi * ring_radius / num_bars) * 0.7)
            
            # Glow behind bar
            if glow > 0.1:
                g_col = QColor(col)
                g_col.setAlpha(int(45 * glow))
                g_pen = QPen(g_col, bar_width * 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                painter.setPen(g_pen)
                painter.drawLine(p_start, p_end)

            pen = QPen(col, bar_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(p_start, p_end)

        painter.restore()

