"""
Smooth Fluid Wave Visualizer for Mawj (مَوْج)
Renders a continuous, ultra-smooth liquid wave using cubic Bezier splines.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath

from mawj.visualizers.base import BaseVisualizer


class SmoothCurveVisualizer(BaseVisualizer):
    """Renders a fluid wave with translucent gradient body and glowing top crest."""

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
        
        # Calculate sample coordinates
        points: List[QPointF] = []
        step_x = width / (num_points - 1)
        
        for i, val in enumerate(spectrum):
            x = rect.left() + i * step_x
            # Add subtle natural breathing motion based on time_sec
            subtle_wave = np.sin(time_sec * 2.0 + i * 0.3) * (height * 0.02)
            y = baseline_y - max(4.0, float(val) * height * 0.95 + subtle_wave)
            points.append(QPointF(x, y))

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Build smooth path using cubic Bezier interpolation
        wave_path = QPainterPath()
        wave_path.moveTo(points[0])

        for i in range(len(points) - 1):
            p0 = points[max(0, i - 1)]
            p1 = points[i]
            p2 = points[i + 1]
            p3 = points[min(len(points) - 1, i + 2)]

            # Catmull-Rom to Cubic Bezier control points
            cp1 = QPointF(
                p1.x() + (p2.x() - p0.x()) / 6.0,
                p1.y() + (p2.y() - p0.y()) / 6.0
            )
            cp2 = QPointF(
                p2.x() - (p3.x() - p1.x()) / 6.0,
                p2.y() - (p3.y() - p1.y()) / 6.0
            )
            wave_path.cubicTo(cp1, cp2, p2)

        # 1. Fill polygon down to baseline
        fill_path = QPainterPath(wave_path)
        fill_path.lineTo(rect.right(), baseline_y)
        fill_path.lineTo(rect.left(), baseline_y)
        fill_path.closeSubpath()

        # Gradient fill (translucent)
        grad = self.create_linear_gradient(
            QPointF(rect.left(), rect.top()),
            QPointF(rect.left(), baseline_y),
            colors
        )
        fill_brush = QBrush(grad)
        
        # Save state for body fill transparency
        painter.setOpacity(0.45)
        painter.fillPath(fill_path, fill_brush)
        painter.setOpacity(1.0)

        # 2. Glowing crest lines
        if glow > 0.1:
            for g_step in [6, 4, 2]:
                glow_pen = QPen(self.interpolate_color(colors, 0.5))
                glow_pen.setWidth(g_step * 2)
                glow_col = glow_pen.color()
                glow_col.setAlpha(int(35 * glow))
                glow_pen.setColor(glow_col)
                glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.strokePath(wave_path, glow_pen)

        # Main sharp crest line
        line_pen = QPen()
        line_pen.setBrush(grad)
        line_pen.setWidthF(3.5)
        line_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        line_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.strokePath(wave_path, line_pen)

        painter.restore()

