"""
Particle Cloud Visualizer for Mawj (مَوْج)
Renders dynamic floating glowing particles responding to audio frequencies.
"""

from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt
from PyQt6.QtGui import QPainter, QColor, QBrush

from mawj.visualizers.base import BaseVisualizer


class ParticleCloudVisualizer(BaseVisualizer):
    """Renders floating energy particles clustered by frequency bins."""

    def __init__(self):
        super().__init__()
        # Pre-seed particle vertical offsets for natural organic distribution
        np.random.seed(42)
        self.offsets = np.random.uniform(0.0, 1.0, 256)
        self.speeds = np.random.uniform(0.5, 1.5, 256)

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
        baseline_y = rect.bottom()
        
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        particles_per_bar = 3
        step_x = width / num_bars

        for i, val in enumerate(spectrum):
            energy = float(val)
            col = self.interpolate_color(colors, i / max(1, num_bars - 1))
            
            for p in range(particles_per_bar):
                idx = (i * particles_per_bar + p) % len(self.offsets)
                wobble = np.sin(time_sec * self.speeds[idx] * 3.0 + idx) * (step_x * 0.3)
                x = rect.left() + i * step_x + step_x * 0.5 + wobble
                
                # Height influenced by audio energy + seed offset
                base_h = energy * height * 0.9
                p_h = base_h * (0.3 + 0.7 * self.offsets[idx])
                y = baseline_y - max(5.0, p_h)
                
                radius = max(2.5, energy * 8.0 * (1.0 - self.offsets[idx] * 0.4))

                # Glow halo
                if glow > 0.1:
                    g_col = QColor(col)
                    g_col.setAlpha(int(45 * glow))
                    painter.setBrush(QBrush(g_col))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawEllipse(QPointF(x, y), radius * 2.2, radius * 2.2)

                # Particle core
                painter.setBrush(QBrush(col))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(x, y), radius, radius)

        painter.restore()

