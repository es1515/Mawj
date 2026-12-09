"""
Font Loader and System Font Discovery for Mawj (مَوْج)

Mawj ships IBM Plex Sans Arabic (Regular / Medium / SemiBold / Bold) as its
single interface and default subtitle font: one modern family whose Arabic and
Latin letters are designed to match, so the app looks consistent in both
languages. Cairo is also bundled as an alternative subtitle font.
All bundled fonts are under the SIL Open Font License (see assets/fonts/OFL-*.txt).
"""

import glob
import logging
import os
from typing import List, Optional

from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QFont, QFontDatabase

from mawj.utils.asset_helper import get_asset_path

log = logging.getLogger(__name__)

UI_FONT_FAMILY = "IBM Plex Sans Arabic"
FALLBACK_FAMILIES = ["Segoe UI", "Tahoma", "Arial"]

# Shown first in the subtitle font picker (when available)
RECOMMENDED_FONTS = [
    UI_FONT_FAMILY,
    "Cairo",
    "Segoe UI",
    "Amiri",
    "Tahoma",
    "Arial",
    "Calibri",
    "Montserrat",
    "Impact",
    "Trebuchet MS",
    "Verdana",
    "Times New Roman",
]

_loaded_families: Optional[List[str]] = None


def _fonts_dir() -> Optional[str]:
    marker = get_asset_path(os.path.join("fonts", "IBMPlexSansArabic-Regular.ttf"))
    if os.path.isfile(marker):
        return os.path.dirname(marker)
    cairo = get_asset_path(os.path.join("fonts", "Cairo.ttf"))
    return os.path.dirname(cairo) if os.path.isfile(cairo) else None


def init_custom_fonts() -> str:
    """Register every bundled font with Qt (once). Returns the interface font family."""
    global _loaded_families
    if _loaded_families is None:
        _loaded_families = []
        folder = _fonts_dir()
        for path in sorted(glob.glob(os.path.join(folder, "*.ttf"))) if folder else []:
            font_id = load_font_file(path)
            if font_id < 0:
                log.warning("Could not load bundled font %s", path)
                continue
            for family in QFontDatabase.applicationFontFamilies(font_id):
                if family not in _loaded_families:
                    _loaded_families.append(family)
    return ui_font_family()


def load_font_file(path: str) -> int:
    """
    Register a font from its bytes. Loading by path fails on some Qt font backends
    when the path contains non-ASCII characters (e.g. an Arabic Windows user name).
    """
    try:
        with open(path, "rb") as f:
            return QFontDatabase.addApplicationFontFromData(QByteArray(f.read()))
    except OSError:
        return -1


def ui_font_family() -> str:
    """The interface font, falling back to Segoe UI if the bundled font is unavailable."""
    if _loaded_families is not None and UI_FONT_FAMILY in _loaded_families:
        return UI_FONT_FAMILY
    families = set(QFontDatabase.families())
    if UI_FONT_FAMILY in families:
        return UI_FONT_FAMILY
    return next((f for f in FALLBACK_FAMILIES if f in families), "Segoe UI")


def get_ui_font(size: int = 10, bold: bool = False) -> QFont:
    """The single interface font used for both Arabic and English."""
    family = init_custom_fonts()
    font = QFont(family, size)
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    font.setHintingPreference(QFont.HintingPreference.PreferVerticalHinting)
    return font


# Kept for compatibility: both languages now use the same matching family.
def get_arabic_font(size: int = 10, bold: bool = False) -> QFont:
    return get_ui_font(size, bold)


def get_english_font(size: int = 10, bold: bool = False) -> QFont:
    return get_ui_font(size, bold)


def get_available_fonts() -> List[str]:
    """Available font families with the recommended ones first."""
    init_custom_fonts()
    system_families = set(QFontDatabase.families())
    result = [f for f in RECOMMENDED_FONTS if f in system_families]
    result.extend(sorted(f for f in system_families if f not in result))
    return result or [UI_FONT_FAMILY, "Cairo", "Segoe UI", "Arial", "Tahoma"]
