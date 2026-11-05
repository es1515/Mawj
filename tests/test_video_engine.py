"""
Integration and Unit Tests for VideoEngine in Mawj
"""

import os
import sys
import tempfile
import numpy as np
import soundfile as sf
import pytest
from PyQt6.QtWidgets import QApplication

from mawj.core.audio_processor import AudioProcessor
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.core.video_engine import VideoEngine
from mawj.config import VisualizerSettings, SubtitleSettings, ExportSettings


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


@pytest.fixture
def short_synth_audio():
    """Create a 1.0 second test audio file."""
    sr = 44100
    duration = 1.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)
    
    temp_dir = tempfile.gettempdir()
    wav_path = os.path.join(temp_dir, "test_mawj_short.wav")
    sf.write(wav_path, audio.astype(np.float32), sr)
    yield wav_path
    if os.path.exists(wav_path):
        os.remove(wav_path)


def test_render_frame_to_image(qapp):
    """Test generating a single composite frame as QImage."""
    engine = VideoEngine()
    spectrum = np.linspace(0.2, 0.8, 32, dtype=np.float32)
    vis_settings = VisualizerSettings(style="neon_bars")
    sub_settings = SubtitleSettings(enabled=True, font_size=24)
    sub_engine = SubtitleEngine()
    sub_engine.add_item(0.0, 2.0, "Test Frame")

    frame = engine.render_frame_to_image(
        width=640,
        height=360,
        time_sec=0.5,
        spectrum=spectrum,
        vis_settings=vis_settings,
        sub_settings=sub_settings,
        sub_engine=sub_engine
    )

    assert frame is not None
    assert frame.width() == 640
    assert frame.height() == 360
    assert frame.pixelColor(320, 180).alpha() > 0


def test_full_video_rendering_export(qapp, short_synth_audio):
    """Test end-to-end video export pipeline producing an MP4 file."""
    audio_proc = AudioProcessor()
    audio_proc.load_file(short_synth_audio)

    vis_settings = VisualizerSettings(style="rounded_bars", bar_count=24)
    sub_settings = SubtitleSettings(enabled=True)
    sub_engine = SubtitleEngine()
    sub_engine.add_item(0.0, 1.0, "Test Rendering Export")

    # Fast test export settings
    export_settings = ExportSettings(
        width=480,
        height=270,
        fps=24,
        bitrate_kbps=2000
    )

    temp_dir = tempfile.gettempdir()
    output_mp4 = os.path.join(temp_dir, "test_mawj_output.mp4")

    engine = VideoEngine()
    progress_records = []

    try:
        success = engine.render_video(
            audio_processor=audio_proc,
            vis_settings=vis_settings,
            sub_settings=sub_settings,
            sub_engine=sub_engine,
            export_settings=export_settings,
            output_path=output_mp4,
            progress_callback=lambda p: progress_records.append(p)
        )

        assert success is True
        assert os.path.exists(output_mp4)
        assert os.path.getsize(output_mp4) > 1000  # Valid video file
        assert len(progress_records) > 0
        assert progress_records[-1] == 100

    finally:
        if os.path.exists(output_mp4):
            os.remove(output_mp4)

