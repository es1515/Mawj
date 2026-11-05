"""
Base Visualizer Class for Mawj (مَوْج)
Provides base rendering interface, gradient helpers, and color calculations.
"""

from abc import ABC, abstractmethod
from typing import List
import numpy as np
from PyQt6.QtCore import QRectF, QPointF
from PyQt6.QtGui import QPainter, QColor, QLinearGradient


class BaseVisualizer(ABC):
    """Abstract base class for all audio visualizer styles."""

    @abstractmethod
    def render(
        self,
        painter: QPainter,
        rect: QRectF,
        spectrum: np.ndarray,
        colors: List[QColor],
        glow: float = 0.8,
        time_sec: float = 0.0
    ):
        """
        Render visualizer onto QPainter canvas within rect.
        spectrum: 1D array of values 0.0 to 1.0 (length = num_bars)
        colors: list of QColor for gradients/glow
        glow: 0.0 to 1.0 glow intensity
        time_sec: current playback time for optional ambient animation
        """
        pass

    @staticmethod
    def create_linear_gradient(
        p1: QPointF,
        p2: QPointF,
        colors: List[QColor]
    ) -> QLinearGradient:
        """Create a smooth multi-stop linear gradient."""
        grad = QLinearGradient(p1, p2)
        n = len(colors)
        if n == 0:
            colors = [QColor("#00F2FE"), QColor("#9B51E0")]
            n = 2
        for i, c in enumerate(colors):
            stop = i / max(1, n - 1)
            grad.setColorAt(stop, c)
        return grad

    @staticmethod
    def interpolate_color(colors: List[QColor], t: float) -> QColor:
        """Interpolate between color list at fraction t in [0.0, 1.0]."""
        if not colors:
            return QColor("#00F2FE")
        if len(colors) == 1:
            return colors[0]
            
        t = np.clip(t, 0.0, 1.0)
        idx_float = t * (len(colors) - 1)
        i = int(idx_float)
        frac = idx_float - i
        
        c1 = colors[i]
        c2 = colors[min(i + 1, len(colors) - 1)]
        
        r = int(c1.red() * (1 - frac) + c2.red() * frac)
        g = int(c1.green() * (1 - frac) + c2.green() * frac)
        b = int(c1.blue() * (1 - frac) + c2.blue() * frac)
        a = int(c1.alpha() * (1 - frac) + c2.alpha() * frac)
        
        return QColor(r, g, b, a)

