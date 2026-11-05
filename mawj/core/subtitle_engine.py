"""
Subtitle & Caption Engine for Mawj (مَوْج)
Handles speech-to-text audio transcription, SRT/VTT import/export,
timestamp queries, and canvas typography rendering with custom fonts and styles.
"""

import os
import re
import tempfile
import subprocess
from dataclasses import dataclass
from typing import List, Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QPen, QBrush,
    QPainterPath, QFontMetrics
)
import speech_recognition as sr

try:
    from faster_whisper import WhisperModel
    import ctranslate2
    HAS_FASTER_WHISPER = True
except ImportError:
    HAS_FASTER_WHISPER = False

from mawj.config import SubtitleSettings


@dataclass
class SubtitleItem:
    """Represents a single subtitle block with start/end time and text."""
    start_time: float
    end_time: float
    text: str

    def duration(self) -> float:
        return max(0.1, self.end_time - self.start_time)


class SubtitleEngine:
    """Manages subtitle items, speech-to-text generation, and drawing on canvas."""

    def __init__(self):
        self.items: List[SubtitleItem] = []

    def clear(self):
        self.items.clear()

    def add_item(self, start: float, end: float, text: str):
        self.items.append(SubtitleItem(start_time=start, end_time=end, text=text.strip()))
        self.items.sort(key=lambda x: x.start_time)

    def remove_item(self, index: int):
        if 0 <= index < len(self.items):
            self.items.pop(index)

    def get_subtitle_at(self, time_sec: float) -> Optional[SubtitleItem]:
        """Find active subtitle segment at the given timestamp."""
        for item in self.items:
            if item.start_time <= time_sec <= item.end_time:
                return item
        return None

    def export_srt(self, file_path: str):
        """Export current subtitles to a standard SRT file."""
        with open(file_path, "w", encoding="utf-8") as f:
            for idx, item in enumerate(self.items, 1):
                start_str = self._format_srt_time(item.start_time)
                end_str = self._format_srt_time(item.end_time)
                f.write(f"{idx}\n{start_str} --> {end_str}\n{item.text}\n\n")

    def import_srt(self, file_path: str) -> int:
        """Parse an SRT file and load subtitle items."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"SRT file not found: {file_path}")

        self.clear()
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        # Regular expression for SRT blocks
        pattern = re.compile(
            r"(\d+)\s*\n(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*\n(.*?)(?=\n\s*\n|\Z)",
            re.DOTALL
        )

        matches = pattern.findall(content)
        for _, start_str, end_str, text in matches:
            start_sec = self._parse_srt_time(start_str)
            end_sec = self._parse_srt_time(end_str)
            clean_text = "\n".join([line.strip() for line in text.strip().splitlines() if line.strip()])
            if clean_text:
                self.items.append(SubtitleItem(start_sec, end_sec, clean_text))

        self.items.sort(key=lambda x: x.start_time)
        return len(self.items)

    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        """Convert float seconds to HH:MM:SS,mmm string."""
        hrs = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int(round((seconds - int(seconds)) * 1000))
        return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

    @staticmethod
    def _parse_srt_time(time_str: str) -> float:
        """Parse HH:MM:SS,mmm or HH:MM:SS.mmm to seconds."""
        time_str = time_str.replace(",", ".")
        parts = time_str.strip().split(":")
        hrs = float(parts[0])
        mins = float(parts[1])
        secs = float(parts[2])
        return hrs * 3600.0 + mins * 60.0 + secs

    def auto_transcribe(
        self,
        audio_file_path: str,
        lang: str = "ar-SA",
        chunk_duration: float = 6.0,
        progress_callback=None,
        engine: str = "whisper",
        whisper_model: str = "small"
    ) -> List[SubtitleItem]:
        """
        Transcribe speech from audio file.
        Supports:
          1. 'whisper' (faster-whisper local AI with CUDA GPU acceleration, Silero VAD,
             and deep contextual Arabic understanding without word omission).
          2. 'google' (Google SpeechRecognition cloud fallback).
        """
        if engine == "whisper" and HAS_FASTER_WHISPER:
            try:
                new_items = self._transcribe_whisper(
                    audio_file_path=audio_file_path,
                    lang=lang,
                    model_size=whisper_model,
                    progress_callback=progress_callback
                )
                if new_items:
                    self.items.extend(new_items)
                    self.items.sort(key=lambda x: x.start_time)
                return self.items
            except Exception as e:
                # If local whisper fails for unexpected reason, log and fallback to google
                print(f"[SubtitleEngine] Whisper failed ({e}), attempting Google Speech fallback...")

        return self._transcribe_google(
            audio_file_path=audio_file_path,
            lang=lang,
            chunk_duration=chunk_duration,
            progress_callback=progress_callback
        )

    def _transcribe_whisper(
        self,
        audio_file_path: str,
        lang: str,
        model_size: str = "small",
        progress_callback=None
    ) -> List[SubtitleItem]:
        """
        High-accuracy local transcription using faster-whisper with Silero VAD.
        Supports hardware acceleration (CUDA/NVIDIA) with automatic CPU fallback.
        """
        device = "cuda" if (HAS_FASTER_WHISPER and ctranslate2.get_cuda_device_count() > 0) else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"

        try:
            model = WhisperModel(model_size, device=device, compute_type=compute_type)
        except Exception:
            # Fallback to CPU if CUDA context fails
            model = WhisperModel(model_size, device="cpu", compute_type="int8")

        target_lang = "ar" if lang.startswith("ar") else ("en" if lang.startswith("en") else None)

        # Context prompt prevents word omission and guides Arabic punctuation and morphology
        if target_lang == "ar":
            initial_prompt = "كتابة نص عربي فصيح ودقيق، بالتشكيل وعلامات الترقيم المناسبة وبدون حذف أي كلمة من الحديث."
        else:
            initial_prompt = "Accurate transcription with complete sentences and proper punctuation, without omissions."

        segments, info = model.transcribe(
            audio_file_path,
            language=target_lang,
            task="transcribe",
            beam_size=5,
            best_of=5,
            temperature=0.0,
            condition_on_previous_text=True,
            initial_prompt=initial_prompt,
            vad_filter=True,
            vad_parameters=dict(
                threshold=0.5,
                min_speech_duration_ms=250,
                min_silence_duration_ms=400,
                speech_pad_ms=200
            ),
            word_timestamps=True
        )

        total_duration = max(0.1, info.duration) if (info and hasattr(info, "duration") and info.duration) else 1.0
        new_items: List[SubtitleItem] = []

        for seg in segments:
            # If word timestamps are present, chunk long segments into natural subtitle lines
            if hasattr(seg, "words") and seg.words and len(seg.words) > 6:
                curr_words = []
                chunk_start = None
                for w in seg.words:
                    clean_w = w.word.strip()
                    if not clean_w:
                        continue
                    if chunk_start is None:
                        chunk_start = w.start
                    curr_words.append(clean_w)
                    if len(curr_words) >= 6 or clean_w.endswith((".", "!", "؟", "?", "،", ",")):
                        new_items.append(SubtitleItem(
                            start_time=round(chunk_start, 2),
                            end_time=round(w.end, 2),
                            text=" ".join(curr_words)
                        ))
                        curr_words = []
                        chunk_start = None
                if curr_words:
                    new_items.append(SubtitleItem(
                        start_time=round(chunk_start if chunk_start is not None else seg.start, 2),
                        end_time=round(seg.end, 2),
                        text=" ".join(curr_words)
                    ))
            else:
                text = seg.text.strip()
                if text:
                    new_items.append(SubtitleItem(
                        start_time=round(seg.start, 2),
                        end_time=round(seg.end, 2),
                        text=text
                    ))

            if progress_callback:
                progress_callback(int(min(99, (seg.end / total_duration) * 100)))

        if progress_callback:
            progress_callback(100)

        return new_items

    def _transcribe_google(
        self,
        audio_file_path: str,
        lang: str = "ar-SA",
        chunk_duration: float = 6.0,
        progress_callback=None
    ) -> List[SubtitleItem]:
        """SpeechRecognition Google Web Speech cloud fallback."""
        recognizer = sr.Recognizer()

        # Convert to 16kHz mono WAV for high-accuracy speech recognition
        temp_wav = os.path.join(tempfile.gettempdir(), f"stt_tmp_{os.getpid()}.wav")
        cmd = [
            "ffmpeg", "-y",
            "-i", audio_file_path,
            "-acodec", "pcm_s16le",
            "-ac", "1",
            "-ar", "16000",
            temp_wav
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

        try:
            with sr.AudioFile(temp_wav) as source:
                total_duration = source.DURATION
                new_items: List[SubtitleItem] = []

                curr_offset = 0.0
                while curr_offset < total_duration:
                    segment_len = min(chunk_duration, total_duration - curr_offset)
                    audio_segment = recognizer.record(source, duration=segment_len)

                    try:
                        text = recognizer.recognize_google(audio_segment, language=lang)
                        if text and text.strip():
                            new_items.append(SubtitleItem(
                                start_time=round(curr_offset, 2),
                                end_time=round(curr_offset + segment_len, 2),
                                text=text.strip()
                            ))
                    except (sr.UnknownValueError, sr.RequestError):
                        pass

                    curr_offset += segment_len
                    if progress_callback:
                        progress_callback(int(min(100, (curr_offset / total_duration) * 100)))

            if new_items:
                self.items.extend(new_items)
                self.items.sort(key=lambda x: x.start_time)

            return self.items

        finally:
            if os.path.exists(temp_wav):
                try:
                    os.remove(temp_wav)
                except OSError:
                    pass

    @staticmethod
    def wrap_text(text: str, metrics: QFontMetrics, max_width: float) -> List[str]:
        """Wrap text into multiple lines so that no line exceeds max_width."""
        lines = []
        for raw_line in text.split("\n"):
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            words = raw_line.split()
            if not words:
                continue
            curr_words = []
            for w in words:
                candidate = " ".join(curr_words + [w])
                if metrics.horizontalAdvance(candidate) <= max_width:
                    curr_words.append(w)
                else:
                    if curr_words:
                        lines.append(" ".join(curr_words))
                        curr_words = [w]
                    else:
                        lines.append(w)
                        curr_words = []
            if curr_words:
                lines.append(" ".join(curr_words))
        return lines if lines else [text]

    def render_subtitle(
        self,
        painter: QPainter,
        canvas_rect: QRectF,
        settings: SubtitleSettings,
        time_sec: float
    ):
        """Render active subtitle text with automatic multiline wrapping and styling."""
        if not settings.enabled:
            return

        item = self.get_subtitle_at(time_sec)
        if not item or not item.text:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        font = QFont(settings.font_family, settings.font_size)
        font.setBold(settings.font_bold)
        painter.setFont(font)
        metrics = QFontMetrics(font)

        # 1. Automatic Multiline Word-Wrapping within 85% of canvas width
        max_allowed_w = max(100.0, canvas_rect.width() * 0.85)
        lines = self.wrap_text(item.text, metrics, max_allowed_w)

        line_spacing = float(metrics.lineSpacing()) * 1.15
        total_h = len(lines) * line_spacing
        max_line_w = max(float(metrics.horizontalAdvance(l)) for l in lines)

        # 2. Position calculation (Center X, configured Y %)
        center_x = canvas_rect.center().x()
        pos_y_px = canvas_rect.top() + (settings.pos_y / 100.0) * canvas_rect.height()
        start_y = pos_y_px - (total_h / 2.0)

        # 3. Style: Boxed background container
        if settings.style == "sub_style_boxed":
            padding_x = 24.0
            padding_y = 12.0
            box_rect = QRectF(
                center_x - (max_line_w / 2.0) - padding_x,
                start_y - padding_y,
                max_line_w + (padding_x * 2.0),
                total_h + (padding_y * 2.0)
            )
            box_col = QColor(settings.box_color)
            painter.setBrush(QBrush(box_col))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(box_rect, 12.0, 12.0)

        # 4. Render lines centered
        all_words = item.text.split()
        active_word_idx = -1
        if settings.style == "sub_style_karaoke" and len(all_words) > 0:
            fraction = (time_sec - item.start_time) / item.duration()
            active_word_idx = min(len(all_words) - 1, max(0, int(fraction * len(all_words))))

        word_counter = 0
        for i, line in enumerate(lines):
            line_w = float(metrics.horizontalAdvance(line))
            line_x = center_x - (line_w / 2.0)
            baseline_y = start_y + (i * line_spacing) + float(metrics.ascent())

            if settings.style == "sub_style_karaoke" and active_word_idx >= 0:
                # Render line word-by-word with karaoke highlight
                words_in_line = line.split()
                curr_w_x = line_x
                for w in words_in_line:
                    w_token = w + " "
                    w_adv = float(metrics.horizontalAdvance(w_token))
                    w_path = QPainterPath()
                    w_path.addText(curr_w_x, baseline_y, font, w_token)

                    if settings.stroke_width > 0:
                        pen = QPen(QColor(settings.stroke_color), settings.stroke_width * 2)
                        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                        painter.strokePath(w_path, pen)

                    if word_counter == active_word_idx:
                        painter.fillPath(w_path, QBrush(QColor("#00F2FE")))  # Neon Cyan highlight
                    else:
                        painter.fillPath(w_path, QBrush(QColor(settings.text_color)))

                    curr_w_x += w_adv
                    word_counter += 1
            else:
                line_path = QPainterPath()
                line_path.addText(line_x, baseline_y, font, line)

                # Neon Glow Style
                if settings.style == "sub_style_glow":
                    for g_w in [8, 5, 3]:
                        g_pen = QPen(QColor("#00F2FE88"), g_w)
                        painter.strokePath(line_path, g_pen)

                # Standard Outline / Stroke
                if settings.stroke_width > 0:
                    stroke_pen = QPen(QColor(settings.stroke_color), settings.stroke_width * 2)
                    stroke_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    painter.strokePath(line_path, stroke_pen)

                # Text Fill
                painter.fillPath(line_path, QBrush(QColor(settings.text_color)))

        painter.restore()

