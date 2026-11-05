"""
Visualizer Module Registry for Mawj (مَوْج)
"""

from typing import Dict
from mawj.visualizers.base import BaseVisualizer
from mawj.visualizers.neon_bars import NeonBarsVisualizer
from mawj.visualizers.rounded_bars import RoundedBarsVisualizer
from mawj.visualizers.smooth_curve import SmoothCurveVisualizer
from mawj.visualizers.radial_circle import RadialCircleVisualizer
from mawj.visualizers.double_mirror import DoubleMirrorVisualizer
from mawj.visualizers.particle_cloud import ParticleCloudVisualizer
from mawj.visualizers.laser_grid import LaserGridVisualizer

_REGISTRY: Dict[str, BaseVisualizer] = {
    "neon_bars": NeonBarsVisualizer(),
    "rounded_bars": RoundedBarsVisualizer(),
    "smooth_curve": SmoothCurveVisualizer(),
    "radial_circle": RadialCircleVisualizer(),
    "double_mirror": DoubleMirrorVisualizer(),
    "particle_cloud": ParticleCloudVisualizer(),
    "laser_grid": LaserGridVisualizer(),
}


def get_visualizer(style_id: str) -> BaseVisualizer:
    """Get visualizer instance by style id."""
    return _REGISTRY.get(style_id, _REGISTRY["neon_bars"])

