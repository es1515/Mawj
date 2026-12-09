"""Human-friendly formatting helpers used by progress screens."""

import math
from typing import Optional


def format_bytes(num: Optional[float]) -> str:
    """1536 -> '1.5 KB'. Uses 1024-based units, which is what Windows Explorer shows."""
    if num is None or num < 0 or math.isnan(num):
        return "?"
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TB"


def format_speed(bytes_per_sec: Optional[float]) -> str:
    if not bytes_per_sec or bytes_per_sec <= 0:
        return "—"
    return f"{format_bytes(bytes_per_sec)}/s"


def format_duration(seconds: Optional[float]) -> str:
    """75 -> '1:15', 3725 -> '1:02:05'."""
    if seconds is None or seconds < 0 or math.isinf(seconds) or math.isnan(seconds):
        return "--:--"
    total = int(round(seconds))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def estimate_eta(fraction_done: float, elapsed: float) -> Optional[float]:
    """Remaining seconds given progress in [0, 1] and elapsed seconds, or None if unknown."""
    if fraction_done <= 0.01 or elapsed <= 0.5 or fraction_done >= 1.0:
        return None
    return elapsed * (1.0 - fraction_done) / fraction_done
