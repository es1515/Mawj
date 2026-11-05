"""
Font Loader and System Font Discovery for Mawj (مَوْج)
Supports system fonts discovery and custom embedded typography (Cairo, Segoe UI).
"""

import os
from typing import List, Optional
from PyQt6.QtGui import QFontDatabase, QFont

from mawj.utils.asset_helper import get_asset_path


# Prioritized list of high-end fonts for typography
RECOMMENDED_FONTS = [
    "Segoe UI",
    "Cairo",
    "Amiri",
    "Tahoma",
    "Arial",
    "Calibri",
    "Impact",
    "Montserrat",
    "Trebuchet MS",
    "Verdana",
    "Comic Sans MS",
    "Times New Roman",
]

_CAIRO_LOADED = False


def init_custom_fonts() -> Optional[str]:
    """Register embedded Cairo font into Qt font database."""
    global _CAIRO_LOADED
    if _CAIRO_LOADED:
        return "Cairo"

    cairo_path = get_asset_path("fonts/Cairo.ttf")
    if not os.path.exists(cairo_path):
        # Fallback to direct name in assets
        cairo_path = get_asset_path("Cairo.ttf")

    if os.path.exists(cairo_path):
        font_id = QFontDatabase.addApplicationFont(cairo_path)
        if font_id >= 0:
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families:
                _CAIRO_LOADED = True
                return families[0]

    _CAIRO_LOADED = True
    return "Cairo"


def get_available_fonts() -> List[str]:
    """Return an organized list of available system fonts with recommended fonts first."""
    init_custom_fonts()
    system_families = set(QFontDatabase.families())
    
    result = []
    # Add available recommended fonts first
    for rec in RECOMMENDED_FONTS:
        if (rec in system_families or rec == "Cairo") and rec not in result:
            result.append(rec)
            
    # Then append other installed system fonts sorted alphabetically
    other_fonts = sorted([f for f in system_families if f not in result])
    result.extend(other_fonts)
    
    if not result:
        result = ["Segoe UI", "Cairo", "Arial", "Tahoma"]
        
    return result


def get_arabic_font(size: int = 10, bold: bool = False) -> QFont:
    """Return the designated modern Arabic font (Cairo)."""
    init_custom_fonts()
    font = QFont("Cairo", size)
    font.setBold(bold)
    return font


def get_english_font(size: int = 10, bold: bool = False) -> QFont:
    """Return the designated clean English font (Segoe UI)."""
    font = QFont("Segoe UI", size)
    font.setBold(bold)
    return font
