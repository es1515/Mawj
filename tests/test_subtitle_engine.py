"""
Unit Tests for SubtitleEngine in Mawj
"""

import os
import sys
import tempfile
import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtCore import QRectF

from mawj.core.subtitle_engine import SubtitleEngine
from mawj.config import SubtitleSettings


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_subtitle_crud():
    engine = SubtitleEngine()
    engine.add_item(start=1.0, end=3.5, text="Hello World")
    engine.add_item(start=4.0, end=7.0, text="مرحباً بالعالم")
    assert len(engine.items) == 2

    # Query active item
    sub = engine.get_subtitle_at(2.0)
    assert sub is not None
    assert sub.text == "Hello World"

    sub_ar = engine.get_subtitle_at(5.5)
    assert sub_ar is not None
    assert sub_ar.text == "مرحباً بالعالم"

    # Query silence / empty region
    assert engine.get_subtitle_at(0.5) is None
    assert engine.get_subtitle_at(3.8) is None


def test_srt_export_import():
    engine = SubtitleEngine()
    engine.add_item(start=1.25, end=3.75, text="First subtitle line")
    engine.add_item(start=5.0, end=8.125, text="السطر الثاني للترجمة")

    temp_dir = tempfile.gettempdir()
    srt_path = os.path.join(temp_dir, "test_mawj_sub.srt")

    try:
        engine.export_srt(srt_path)
        assert os.path.exists(srt_path)

        # Import into new engine
        new_engine = SubtitleEngine()
        count = new_engine.import_srt(srt_path)
        assert count == 2
        assert abs(new_engine.items[0].start_time - 1.25) < 0.05
        assert new_engine.items[0].text == "First subtitle line"
        assert new_engine.items[1].text == "السطر الثاني للترجمة"

    finally:
        if os.path.exists(srt_path):
            os.remove(srt_path)


def test_subtitle_rendering_styles(qapp):
    """Test rendering subtitles on QPainter across all visual styles."""
    engine = SubtitleEngine()
    engine.add_item(start=0.0, end=5.0, text="Mawj Dynamic Subtitles موج")

    canvas_rect = QRectF(0, 0, 1280, 720)
    img = QImage(1280, 720, QImage.Format.Format_ARGB32_Premultiplied)

    styles = ["sub_style_clean", "sub_style_boxed", "sub_style_glow", "sub_style_karaoke"]

    for st in styles:
        img.fill(0)
        painter = QPainter(img)
        settings = SubtitleSettings(
            enabled=True,
            font_size=32,
            style=st,
            pos_y=80.0
        )
        engine.render_subtitle(painter, canvas_rect, settings, time_sec=2.5)
        painter.end()

        # Check that pixels were drawn around pos_y=80% (y ~ 576)
        drawn = False
        for y in range(540, 620, 5):
            for x in range(300, 980, 10):
                if img.pixelColor(x, y).alpha() > 0:
                    drawn = True
                    break
            if drawn:
                break
        assert drawn, f"Subtitle style {st} did not draw any pixels!"


def test_whisper_engine_configuration():
    """Verify STT engine settings and Whisper integration availability."""
    from mawj.core.subtitle_engine import HAS_FASTER_WHISPER
    assert HAS_FASTER_WHISPER is True

    settings = SubtitleSettings()
    assert settings.stt_engine == "whisper"
    assert settings.whisper_model == "small"




def test_karaoke_lays_out_arabic_right_to_left():
    from mawj.core.subtitle_engine import SubtitleEngine as SE
    assert SE.is_rtl_text("أهلاً بكم في مَوْج") and not SE.is_rtl_text("Hello Mawj")
    assert SE.is_rtl_text("123 مرحبا")  # leading digits are neutral
    adv = [50.0, 30.0, 40.0]
    rtl = SE.karaoke_word_positions(["أهلاً", "بكم", "مَوْج"], adv, 10.0, 100.0, 140.0, rtl=True)
    assert rtl == [190.0, 150.0, 100.0]          # first word is the right-most
    ltr = SE.karaoke_word_positions(["Hello", "to", "Mawj"], adv, 10.0, 100.0, 140.0, rtl=False)
    assert ltr == [100.0, 160.0, 200.0]


def test_bundled_ui_font_supports_arabic_and_latin(qapp):
    from PyQt6.QtGui import QFont, QFontInfo, QFontMetrics
    from mawj.utils.font_loader import UI_FONT_FAMILY, init_custom_fonts
    assert init_custom_fonts() == UI_FONT_FAMILY
    font = QFont(UI_FONT_FAMILY, 20)
    assert QFontInfo(font).family() == UI_FONT_FAMILY
    metrics = QFontMetrics(font)
    assert all(metrics.inFont(ch) for ch in "مَوْج Mawj 0123")
    bold = QFont(UI_FONT_FAMILY, 20); bold.setBold(True)
    assert QFontMetrics(bold).horizontalAdvance("Mawj") > metrics.horizontalAdvance("Mawj")
