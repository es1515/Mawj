"""
Audio Processing Engine for Mawj (مَوْج)
Handles audio extraction from video, loading diverse audio formats,
Fast Fourier Transform (FFT) analysis, frequency binning, and temporal smoothing.
"""

import os
import subprocess
import tempfile
import numpy as np
import soundfile as sf
from typing import Optional


class AudioProcessor:
    """Processes audio and generates frequency magnitudes for visualizers."""

    def __init__(self):
        self.file_path: Optional[str] = None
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

    @staticmethod
    def extract_audio_from_video(video_path: str, output_wav_path: Optional[str] = None) -> str:
        """
        Extract audio track from video file using FFmpeg into a 16-bit WAV file.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        if output_wav_path is None:
            temp_dir = tempfile.gettempdir()
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            output_wav_path = os.path.join(temp_dir, f"{base_name}_audio.wav")

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "44100",
            "-ac", "2",
            output_wav_path
        ]
        
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            err_msg = proc.stderr.decode("utf-8", errors="replace")
            raise RuntimeError(f"FFmpeg audio extraction failed: {err_msg}")

        return output_wav_path

    def load_file(self, file_path: str) -> bool:
        """
        Load an audio or video file. If video, extracts audio first.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        video_extensions = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".wmv", ".m4v"}

        actual_audio_path = file_path
        if ext in video_extensions:
            actual_audio_path = self.extract_audio_from_video(file_path)

        try:
            # First try soundfile direct read
            data, sr = sf.read(actual_audio_path, dtype="float32")
        except Exception:
            # Fallback to ffmpeg conversion to wav
            actual_audio_path = self._convert_to_temp_wav(actual_audio_path)
            data, sr = sf.read(actual_audio_path, dtype="float32")

        # Convert stereo to mono for visualizer FFT analysis
        if len(data.shape) > 1:
            self.num_channels = data.shape[1]
            mono_data = np.mean(data, axis=1)
        else:
            self.num_channels = 1
            mono_data = data

        self.audio_data = mono_data
        self.sample_rate = sr
        self.duration = len(mono_data) / float(sr)
        self.file_path = file_path
        self._prev_spectrum = None
        self.cached_frames = None

        return True

    def _convert_to_temp_wav(self, file_path: str) -> str:
        """Convert any audio format to uncompressed WAV via ffmpeg."""
        temp_wav = os.path.join(tempfile.gettempdir(), f"mawj_tmp_{os.path.basename(file_path)}.wav")
        cmd = [
            "ffmpeg", "-y",
            "-i", file_path,
            "-acodec", "pcm_s16le",
            "-ar", "44100",
            temp_wav
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return temp_wav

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
            return np.zeros(num_bars, dtype=np.float32)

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

        # Logarithmic decibel compression and normalization
        # Dynamic range from -60 dB to 0 dB
        eps = 1e-6
        db = 20 * np.log10(np.maximum(raw_bars, eps))
        norm_bars = np.clip((db + 55.0) / 55.0, 0.0, 1.0)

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
        progress_callback=None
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
        step_report = max(1, total_frames // 20)

        for i in range(total_frames):
            t = i / float(fps)
            frames[i] = self.get_spectrum_at_time(t, num_bars=num_bars, smoothness=smoothness)
            if progress_callback and (i % step_report == 0 or i == total_frames - 1):
                progress_callback(int((i + 1) / total_frames * 100))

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

