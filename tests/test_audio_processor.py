"""
Unit and Integration Tests for AudioProcessor in Mawj
"""

import os
import tempfile
import subprocess
from mawj.utils.ffmpeg import get_ffmpeg_exe, popen_kwargs
import numpy as np
import soundfile as sf
import pytest

from mawj.core.audio_processor import AudioProcessor


@pytest.fixture
def synthetic_wav():
    """Create a temporary synthetic 3-second audio WAV file."""
    sr = 44100
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    # Sine wave mixture: 220Hz (bass) + 880Hz (mid) + 3000Hz (treble)
    audio = 0.5 * np.sin(2 * np.pi * 220 * t) + 0.3 * np.sin(2 * np.pi * 880 * t) + 0.2 * np.sin(2 * np.pi * 3000 * t)
    
    temp_dir = tempfile.gettempdir()
    wav_path = os.path.join(temp_dir, "test_mawj_synth.wav")
    sf.write(wav_path, audio.astype(np.float32), sr)
    yield wav_path
    
    if os.path.exists(wav_path):
        try:
            os.remove(wav_path)
        except OSError:
            pass


@pytest.fixture
def synthetic_video(synthetic_wav):
    """Create a temporary 2-second test MP4 video containing audio."""
    temp_dir = tempfile.gettempdir()
    mp4_path = os.path.join(temp_dir, "test_mawj_video.mp4")
    
    # Generate a test video using ffmpeg testsrc and our synthetic wav
    cmd = [
        get_ffmpeg_exe(), "-y",
        "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30",
        "-i", synthetic_wav,
        "-t", "2.0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        mp4_path
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, **popen_kwargs())
    yield mp4_path
    
    if os.path.exists(mp4_path):
        try:
            os.remove(mp4_path)
        except OSError:
            pass


def test_audio_loader(synthetic_wav):
    """Test loading audio file and metadata extraction."""
    processor = AudioProcessor()
    assert processor.load_file(synthetic_wav) is True
    assert processor.sample_rate == 44100
    assert abs(processor.duration - 3.0) < 0.1
    assert processor.audio_data is not None
    assert len(processor.audio_data) > 0


def test_spectrum_calculation(synthetic_wav):
    """Test FFT spectrum generation and bounds."""
    processor = AudioProcessor()
    processor.load_file(synthetic_wav)
    
    bars = processor.get_spectrum_at_time(time_sec=1.0, num_bars=32)
    assert len(bars) == 32
    assert isinstance(bars, np.ndarray)
    assert np.all(bars >= 0.0)
    assert np.all(bars <= 1.0)
    # Since there is audio at 1.0s, energy should be above 0
    assert np.max(bars) > 0.05


def test_precompute_frames(synthetic_wav):
    """Test batch precomputing FFT frames for high performance."""
    processor = AudioProcessor()
    processor.load_file(synthetic_wav)
    
    fps = 30
    num_bars = 24
    frames = processor.precompute_all_frames(fps=fps, num_bars=num_bars)
    
    expected_frames = int(np.ceil(processor.duration * fps))
    assert frames.shape == (expected_frames, num_bars)
    assert np.all(frames >= 0.0)
    assert np.all(frames <= 1.0)


def test_waveform_peaks(synthetic_wav):
    """Test waveform timeline overview downsampling."""
    processor = AudioProcessor()
    processor.load_file(synthetic_wav)
    
    peaks = processor.get_waveform_peaks(num_points=100)
    assert len(peaks) == 100
    assert np.max(peaks) > 0.1


def test_video_audio_extraction(synthetic_video):
    """Test extracting audio track from video files."""
    processor = AudioProcessor()
    assert processor.load_file(synthetic_video) is True
    assert processor.sample_rate == 44100
    assert abs(processor.duration - 2.0) < 0.2
    
    bars = processor.get_spectrum_at_time(0.5, num_bars=16)
    assert len(bars) == 16
    assert np.max(bars) > 0.0



def test_spectrum_auto_gain_keeps_bars_moving():
    """Loud masters must not pin every bar to the top; volume must not change the look."""
    sr = 44100
    t = np.arange(int(sr * 6)) / sr
    rng = np.random.default_rng(3)
    beat = t % 0.5
    music = (np.sin(2 * np.pi * (50 + 80 * np.exp(-beat * 30)) * beat) * np.exp(-beat * 9)
             + 0.4 * np.sin(2 * np.pi * 110 * t) + 0.2 * np.sin(2 * np.pi * 880 * t) * (np.sin(np.pi * t) > 0)
             + 0.05 * rng.normal(size=t.size) * np.exp(-((t + 0.25) % 0.25) * 40))
    loud = (music / np.abs(music).max() * 0.99).astype(np.float32)

    def bars(audio):
        proc = AudioProcessor()
        proc.audio_data, proc.sample_rate, proc.duration = audio, sr, len(audio) / sr
        out = []
        for ts in np.linspace(0.3, 5.7, 30):
            proc._prev_spectrum = None
            out.append(proc.get_spectrum_at_time(ts, num_bars=48, smoothness=0.0))
        return np.array(out)

    v = bars(loud)
    assert (v >= 0.98).mean() < 0.12           # was ~60% before automatic gain
    assert v.std(axis=0).mean() > 0.08          # bars actually move over time
    quiet = bars((loud * 0.03).astype(np.float32))
    assert np.allclose(v, quiet, atol=0.03)     # 30 dB quieter file looks the same
    silent = bars(np.zeros(sr * 2, dtype=np.float32))
    assert silent.max() == 0.0                  # silence is never amplified into bars
