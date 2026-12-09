"""
Audio Processing Engine for Mawj (مَوْج)
Handles audio extraction from video, loading diverse audio formats,
Fast Fourier Transform (FFT) analysis, frequency binning, and temporal smoothing.
"""

import os
from typing import Optional

import numpy as np
import soundfile as sf

from mawj.core.tasks import ProgressReporter, ensure_reporter
from mawj.utils.ffmpeg import probe_duration, run_ffmpeg
from mawj.utils.paths import new_temp_path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".wmv", ".m4v"}


def is_video_file(path: Optional[str]) -> bool:
    return bool(path) and os.path.splitext(path)[1].lower() in VIDEO_EXTENSIONS


class AudioProcessor:
    """Processes audio and generates frequency magnitudes for visualizers."""

    def __init__(self):
        self.file_path: Optional[str] = None
        self.decoded_path: Optional[str] = None
        self.audio_data: Optional[np.ndarray] = None
        self.sample_rate: int = 44100
        self.duration: float = 0.0
        self.num_channels: int = 1
        
        # FFT settings
        self.fft_size: int = 2048
        self.hop_size: int = 512
        self.window = np.hanning(self.fft_size)
        
        # Cache for precomputed visualizer frames (60 FPS)
        self.cached_fps: int = 60
        self.cached_frames: Optional[np.ndarray] = None
        self.cached_bar_count: int = 48
        
        # Internal state for dynamic smoothing
        self._prev_spectrum: Optional[np.ndarray] = None
        self._ref_db: Optional[float] = None

    @staticmethod
    def extract_audio_from_video(
        video_path: str,
        output_wav_path: Optional[str] = None,
        reporter: Optional[ProgressReporter] = None,
    ) -> str:
        """Decode the audio track of any media file into a 16-bit 44.1 kHz WAV (with progress)."""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Media file not found: {video_path}")

        if output_wav_path is None:
            output_wav_path = new_temp_path(".wav", prefix="audio_")

        run_ffmpeg(
            ["-i", video_path, "-vn", "-map", "0:a:0", "-acodec", "pcm_s16le",
             "-ar", "44100", "-ac", "2", output_wav_path],
            reporter=reporter,
            duration=probe_duration(video_path),
        )
        if not os.path.exists(output_wav_path) or os.path.getsize(output_wav_path) == 0:
            raise RuntimeError("No audio track could be extracted from this file.")
        return output_wav_path

    @staticmethod
    def _soundfile_can_read(path: str) -> bool:
        try:
            sf.info(path)
            return True
        except Exception:
            return False

    def load_file(self, file_path: str, reporter: Optional[ProgressReporter] = None) -> bool:
        """
        Load an audio or video file. Video files and formats libsndfile cannot
        read (e.g. AAC/M4A) are decoded through FFmpeg first, with progress.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        reporter = ensure_reporter(reporter)

        needs_decode = is_video_file(file_path) or not self._soundfile_can_read(file_path)
        stage_count = 2 if needs_decode else 1
        actual_audio_path = file_path

        if needs_decode:
            key = "stage_extract_audio" if is_video_file(file_path) else "stage_decode_audio"
            reporter.stage(key, 1, stage_count)
            actual_audio_path = self.extract_audio_from_video(file_path, reporter=reporter)

        reporter.stage("stage_analyze_audio", stage_count, stage_count)
        reporter.busy()
        data, sr = sf.read(actual_audio_path, dtype="float32", always_2d=False)
        reporter.check_cancelled()

        if data.size == 0:
            raise ValueError("The file contains no audio samples.")

        # Convert stereo to mono for visualizer FFT analysis
        if data.ndim > 1:
            self.num_channels = data.shape[1]
            mono_data = np.mean(data, axis=1, dtype=np.float32)
        else:
            self.num_channels = 1
            mono_data = data

        self.audio_data = mono_data
        self.sample_rate = sr
        self.duration = len(mono_data) / float(sr)
        self.file_path = file_path
        self.decoded_path = actual_audio_path
        self._prev_spectrum = None
        self._ref_db = None
        self.cached_frames = None
        reporter.progress(1.0)
        return True

    def adopt(self, other: "AudioProcessor"):
        """Take over audio loaded by another instance (used to load off the GUI thread)."""
        self.audio_data = other.audio_data
        self.sample_rate = other.sample_rate
        self.duration = other.duration
        self.num_channels = other.num_channels
        self.file_path = other.file_path
        self.decoded_path = other.decoded_path
        self._prev_spectrum = None
        self._ref_db = None
        self.cached_frames = None

    def clear(self):
        self.audio_data = None
        self.sample_rate = 44100
        self.duration = 0.0
        self.file_path = None
        self.decoded_path = None
        self._prev_spectrum = None
        self._ref_db = None
        self.cached_frames = None

    # Bars span this many dB below the track's loud reference level
    DYNAMIC_RANGE_DB = 60.0
    REFERENCE_PERCENTILE = 95.0

    def _band_db(self, time_sec: float, num_bars: int) -> np.ndarray:
        """Raw (un-normalized) loudness in dB of each logarithmic frequency band at time_sec."""
        center_idx = int(time_sec * self.sample_rate)
        half_fft = self.fft_size // 2
        start_idx = center_idx - half_fft
        end_idx = center_idx + half_fft

        # Slice chunk with zero-padding if near borders
        chunk = np.zeros(self.fft_size, dtype=np.float32)
        total_len = len(self.audio_data)

        if start_idx < 0 and end_idx > 0:
            valid_end = min(end_idx, total_len)
            copy_len = valid_end
            chunk[half_fft - center_idx : half_fft - center_idx + copy_len] = self.audio_data[0:valid_end]
        elif 0 <= start_idx < total_len:
            valid_end = min(end_idx, total_len)
            copy_len = valid_end - start_idx
            chunk[:copy_len] = self.audio_data[start_idx:valid_end]
        elif start_idx >= total_len:
            return np.full(num_bars, -120.0, dtype=np.float64)

        # Apply Hanning window
        windowed = chunk * self.window

        # Fast FFT
        fft_result = np.abs(np.fft.rfft(windowed))  # Size = fft_size // 2 + 1 = 1025
        freq_bins = len(fft_result)

        # Logarithmic frequency grouping (Mel-inspired band spacing)
        # Focus on audible spectrum ~25 Hz to ~14000 Hz
        min_freq = 25.0
        max_freq = min(14000.0, self.sample_rate / 2.0)
        
        freqs = np.logspace(np.log10(min_freq), np.log10(max_freq), num=num_bars + 1)
        bin_indices = np.clip(
            (freqs / (self.sample_rate / 2.0) * (freq_bins - 1)).astype(int),
            0, freq_bins - 1
        )

        raw_bars = np.zeros(num_bars, dtype=np.float32)
        for i in range(num_bars):
            b_start = bin_indices[i]
            b_end = max(b_start + 1, bin_indices[i + 1])
            bar_mag = np.mean(fft_result[b_start:b_end])
            
            # Equal-loudness contour / Fletcher-Munson curve compensation
            # Low frequencies naturally carry much more energy, scale higher frequencies up
            freq_center = freqs[i]
            high_boost = 1.0 + (freq_center / 3000.0) * 1.5
            raw_bars[i] = bar_mag * high_boost

        return 20.0 * np.log10(np.maximum(raw_bars.astype(np.float64), 1e-6))

    def _reference_db(self) -> float:
        """Loud reference level of the whole track (cached), sampled across its duration."""
        if self._ref_db is None:
            if self.audio_data is None or self.duration <= 0:
                return 0.0
            times = np.linspace(0.0, self.duration, num=min(240, max(8, int(self.duration * 8))), endpoint=False)
            levels = np.concatenate([self._band_db(t, 48) for t in times])
            audible = levels[levels > -100.0]
            ref = float(np.percentile(audible, self.REFERENCE_PERCENTILE)) if audible.size else 0.0
            # Never amplify near-silence into full-height bars
            self._ref_db = max(ref, -10.0)
        return self._ref_db

    def get_spectrum_at_time(
        self,
        time_sec: float,
        num_bars: int = 48,
        smoothness: float = 0.65
    ) -> np.ndarray:
        """
        Compute frequency band magnitudes at a given timestamp in seconds.
        Returns a 1D float array of shape (num_bars,) with values between 0.0 and 1.0.
        """
        if self.audio_data is None or len(self.audio_data) == 0:
            return np.zeros(num_bars, dtype=np.float32)

        # Automatic gain: map each track's own loudness range onto the bar height, so loud
        # masters don't pin every bar to the top and quiet recordings still move.
        db = self._band_db(time_sec, num_bars)
        ref_db = self._reference_db()
        floor_db = ref_db - self.DYNAMIC_RANGE_DB
        norm_bars = np.clip((db - floor_db) / self.DYNAMIC_RANGE_DB, 0.0, 1.0).astype(np.float32)

        # Temporal smoothing (Attack / Decay)
        if self._prev_spectrum is None or len(self._prev_spectrum) != num_bars:
            self._prev_spectrum = norm_bars
        else:
            attack_factor = 0.7  # Fast rise
            decay_factor = np.clip(smoothness, 0.1, 0.95)  # Fluid decay
            
            smoothed = np.where(
                norm_bars > self._prev_spectrum,
                self._prev_spectrum * (1 - attack_factor) + norm_bars * attack_factor,
                self._prev_spectrum * decay_factor + norm_bars * (1 - decay_factor)
            )
            norm_bars = smoothed
            self._prev_spectrum = norm_bars

        return norm_bars

    def precompute_all_frames(
        self,
        fps: int = 60,
        num_bars: int = 48,
        smoothness: float = 0.65,
        progress_callback=None,
        reporter: Optional[ProgressReporter] = None,
    ) -> np.ndarray:
        """
        Precompute all FFT visualizer frames for fast video rendering or scrubbing.
        Returns array of shape (total_frames, num_bars).
        """
        if self.audio_data is None:
            return np.zeros((1, num_bars), dtype=np.float32)

        total_frames = int(np.ceil(self.duration * fps))
        frames = np.zeros((total_frames, num_bars), dtype=np.float32)

        self._prev_spectrum = None
        step_report = max(1, total_frames // 100)

        for i in range(total_frames):
            t = i / float(fps)
            frames[i] = self.get_spectrum_at_time(t, num_bars=num_bars, smoothness=smoothness)
            if i % step_report == 0 or i == total_frames - 1:
                if progress_callback:
                    progress_callback(int((i + 1) / total_frames * 100))
                if reporter is not None:
                    reporter.check_cancelled()
                    reporter.progress((i + 1) / total_frames, i + 1, total_frames, "frames")

        self.cached_fps = fps
        self.cached_bar_count = num_bars
        self.cached_frames = frames
        return frames

    def get_waveform_peaks(self, num_points: int = 1000) -> np.ndarray:
        """Return downsampled min/max amplitude peaks for timeline display."""
        if self.audio_data is None:
            return np.zeros(num_points, dtype=np.float32)

        chunk_size = max(1, len(self.audio_data) // num_points)
        trimmed_len = (len(self.audio_data) // chunk_size) * chunk_size
        reshaped = self.audio_data[:trimmed_len].reshape(-1, chunk_size)
        peaks = np.max(np.abs(reshaped), axis=1)
        
        if len(peaks) > num_points:
            peaks = peaks[:num_points]
        elif len(peaks) < num_points:
            peaks = np.pad(peaks, (0, num_points - len(peaks)))
            
        return peaks

