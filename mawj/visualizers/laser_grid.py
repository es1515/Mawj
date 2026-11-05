"""
Cyberpunk Laser Grid Visualizer for Mawj (مَوْج)
Sharp, angular laser waveforms with perspective grid reflections.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath

from mawj.visualizers.base import BaseVisualizer


class LaserGridVisualizer(BaseVisualizer):
    """Renders cybernetic laser lines and neon peaks."""

    def render(
        self,
        painter: QPainter,
        rect: QRectF,
        spectrum: np.ndarray,
        colors: List[QColor],
        glow: float = 0.8,
        time_sec: float = 0.0
    ):
        num_points = len(spectrum)
        if num_points < 2:
            return

        width = rect.width()
        height = rect.height()
        baseline_y = rect.bottom()
        step_x = width / (num_points - 1)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Build sharp angular polyline
        path = QPainterPath()
        points: List[QPointF] = []
        for i, val in enumerate(spectrum):
            x = rect.left() + i * step_x
            y = baseline_y - max(3.0, float(val) * height * 0.95)
            pt = QPointF(x, y)
            points.append(pt)
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)

        # Background grid beams dropping down to baseline
        for i in range(0, num_points, max(1, num_points // 12)):
            pt = points[i]
            col = self.interpolate_color(colors, i / (num_points - 1))
            col.setAlpha(40)
            beam_pen = QPen(col, 1.5, Qt.PenStyle.DashLine)
            painter.setPen(beam_pen)
            painter.drawLine(pt, QPointF(pt.x(), baseline_y))

        # Laser outer glow
        if glow > 0.1:
            for g_width in [8, 5, 3]:
                glow_col = self.interpolate_color(colors, 0.5)
                glow_col.setAlpha(int(35 * glow))
                pen = QPen(glow_col, g_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.MiterJoin)
                painter.strokePath(path, pen)

        # Main sharp laser core
        core_pen = QPen(QColor(255, 255, 255, 240), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.MiterJoin)
        painter.strokePath(path, core_pen)

        # Highlight vertex points
        for i, pt in enumerate(points):
            if spectrum[i] > 0.3:
                v_col = self.interpolate_color(colors, i / (num_points - 1))
                painter.setBrush(QBrush(v_col))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRect(QRectF(pt.x() - 2.5, pt.y() - 2.5, 5.0, 5.0))

        painter.restore()

