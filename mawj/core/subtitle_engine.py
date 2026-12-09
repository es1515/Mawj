"""
Subtitle & Caption Engine for Mawj (مَوْج)
Handles speech-to-text audio transcription, SRT/VTT import/export,
timestamp queries, and canvas typography rendering with custom fonts and styles.
"""

import logging
import os
import re
import threading
import unicodedata
from dataclasses import dataclass
from typing import List, Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QPen, QBrush,
    QPainterPath, QFontMetrics
)

try:
    from faster_whisper import WhisperModel
    import ctranslate2
    HAS_FASTER_WHISPER = True
except ImportError:
    HAS_FASTER_WHISPER = False

from mawj.config import SubtitleSettings
from mawj.core.tasks import ProgressReporter, TaskCancelled, ensure_reporter
from mawj.utils.ffmpeg import run_ffmpeg, probe_duration
from mawj.utils.paths import new_temp_path

log = logging.getLogger(__name__)

MAX_SUBTITLE_FILE_BYTES = 20 * 1024 * 1024
_model_cache = {}
_model_cache_lock = threading.Lock()
# Set once a GPU run fails because CUDA libraries are missing/broken (e.g. an NVIDIA card
# without cuBLAS/cuDNN installed). All later runs then go straight to CPU.
_cuda_unusable = False
_GPU_ERROR_HINTS = ("cuda", "cublas", "cudnn", "cannot be loaded", "out of memory", "gpu")


def _is_gpu_runtime_error(exc: BaseException) -> bool:
    msg = str(exc).lower()
    return isinstance(exc, (RuntimeError, OSError)) and any(h in msg for h in _GPU_ERROR_HINTS)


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
        """Parse an SRT or WebVTT file and load subtitle items (replaces current items)."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"SRT file not found: {file_path}")
        if os.path.getsize(file_path) > MAX_SUBTITLE_FILE_BYTES:
            raise ValueError("Subtitle file is too large (limit is 20 MB).")

        with open(file_path, "r", encoding="utf-8-sig", errors="replace") as f:
            content = f.read().replace("\r\n", "\n").replace("\r", "\n")

        # Cue timing line: SRT "00:00:01,000 --> 00:00:02,000" or VTT "00:01.000 --> 00:02.000"
        time_re = r"((?:\d{1,2}:)?\d{1,2}:\d{2}[,\.]\d{1,3})"
        pattern = re.compile(
            time_re + r"\s*-->\s*" + time_re + r"[^\n]*\n(.*?)(?=\n\s*\n|\Z)",
            re.DOTALL
        )

        new_items: List[SubtitleItem] = []
        for start_str, end_str, text in pattern.findall(content):
            try:
                start_sec = self._parse_srt_time(start_str)
                end_sec = self._parse_srt_time(end_str)
            except ValueError:
                continue
            if end_sec < start_sec:
                continue
            lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
            clean_text = "\n".join(re.sub(r"<[^>]+>", "", ln) for ln in lines).strip()
            if clean_text:
                new_items.append(SubtitleItem(start_sec, end_sec, clean_text))

        self.items = sorted(new_items, key=lambda x: x.start_time)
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
        """Parse HH:MM:SS,mmm, HH:MM:SS.mmm or MM:SS.mmm to seconds."""
        parts = time_str.strip().replace(",", ".").split(":")
        if len(parts) == 2:
            parts.insert(0, "0")
        if len(parts) != 3:
            raise ValueError(f"Invalid timestamp: {time_str}")
        hrs, mins, secs = float(parts[0]), float(parts[1]), float(parts[2])
        return hrs * 3600.0 + mins * 60.0 + secs

    def auto_transcribe(
        self,
        audio_file_path: str,
        lang: str = "ar-SA",
        chunk_duration: float = 6.0,
        progress_callback=None,
        engine: str = "whisper",
        whisper_model: str = "small",
        reporter: Optional[ProgressReporter] = None,
    ) -> List[SubtitleItem]:
        """Transcribe and merge the result into this engine's items (returns all items)."""
        new_items = self.transcribe(
            audio_file_path, lang=lang, chunk_duration=chunk_duration,
            progress_callback=progress_callback, engine=engine,
            whisper_model=whisper_model, reporter=reporter,
        )
        self.merge_items(new_items)
        return self.items

    def merge_items(self, new_items: List[SubtitleItem]):
        if new_items:
            self.items.extend(new_items)
            self.items.sort(key=lambda x: x.start_time)

    def transcribe(
        self,
        audio_file_path: str,
        lang: str = "ar-SA",
        chunk_duration: float = 6.0,
        progress_callback=None,
        engine: str = "whisper",
        whisper_model: str = "small",
        reporter: Optional[ProgressReporter] = None,
    ) -> List[SubtitleItem]:
        """
        Transcribe speech and return NEW subtitle items without touching
        self.items (safe to call from a worker thread).

          * 'whisper' — local faster-whisper (CUDA when available, else CPU int8),
            Silero VAD and an Arabic-aware prompt. Audio never leaves the device.
          * 'google'  — online Google Web Speech. Only used when explicitly chosen;
            a Whisper failure is reported instead of silently uploading audio.
        """
        reporter = ensure_reporter(reporter)
        if progress_callback is not None:
            original = reporter._on_progress

            def _bridge(info, _orig=original):
                if _orig:
                    _orig(info)
                if info.fraction is not None and reporter.current_stage and \
                        reporter.current_stage.key in ("stage_transcribe", "stage_upload_google"):
                    progress_callback(int(info.fraction * 100))
            reporter._on_progress = _bridge

        if engine == "google":
            return self._transcribe_google(audio_file_path, lang, chunk_duration, reporter)
        if not HAS_FASTER_WHISPER:
            raise RuntimeError("faster-whisper is not installed; local AI transcription is unavailable.")
        return self._transcribe_whisper(audio_file_path, lang, whisper_model, reporter)

    @staticmethod
    def _load_whisper(model_path: str):
        """Load (and cache) a Whisper model on CUDA when usable, otherwise CPU int8. Returns (model, device)."""
        use_cuda = not _cuda_unusable and ctranslate2.get_cuda_device_count() > 0
        device = "cuda" if use_cuda else "cpu"
        compute_type = "float16" if use_cuda else "int8"
        key = (model_path, device, compute_type)
        with _model_cache_lock:
            if key in _model_cache:
                return _model_cache[key], device
            try:
                model = WhisperModel(model_path, device=device, compute_type=compute_type)
            except Exception as exc:
                if device == "cpu":
                    raise
                log.warning("Whisper on CUDA failed (%s); falling back to CPU int8", exc)
                device, key = "cpu", (model_path, "cpu", "int8")
                model = WhisperModel(model_path, device="cpu", compute_type="int8")
            _model_cache.clear()  # keep at most one model in memory
            _model_cache[key] = model
            return model, device

    def _transcribe_whisper(
        self,
        audio_file_path: str,
        lang: str,
        model_size: str,
        reporter: ProgressReporter,
    ) -> List[SubtitleItem]:
        from mawj.core.model_manager import ensure_model, local_model_path

        cached = local_model_path(model_size)
        count = 2 if cached else 3
        idx = 1
        if cached:
            model_path = cached
        else:
            model_path = ensure_model(model_size, reporter, stage_index=idx, stage_count=count)
            idx += 1

        reporter.stage("stage_load_model", idx, count, model=model_size)
        reporter.busy()
        model, device = self._load_whisper(model_path)
        idx += 1
        reporter.check_cancelled()

        reporter.stage("stage_transcribe", idx, count)
        try:
            return self._decode_whisper(model, audio_file_path, lang, reporter)
        except TaskCancelled:
            raise
        except Exception as exc:
            if device != "cuda" or not _is_gpu_runtime_error(exc):
                raise
            # CUDA was detected but its runtime libraries are unusable: retry transparently on CPU.
            global _cuda_unusable
            _cuda_unusable = True
            log.warning("Whisper GPU decoding failed (%s); retrying on CPU", exc)
            with _model_cache_lock:
                _model_cache.clear()
            reporter.stage("stage_load_model", idx - 1, count, model=model_size)
            reporter.busy()
            model, _device = self._load_whisper(model_path)
            reporter.stage("stage_transcribe", idx, count)
            return self._decode_whisper(model, audio_file_path, lang, reporter)

    @staticmethod
    def _decode_whisper(model, audio_file_path: str, lang: str, reporter: ProgressReporter) -> List[SubtitleItem]:
        reporter.check_cancelled()

        target_lang = "ar" if lang.startswith("ar") else ("en" if lang.startswith("en") else None)

        # Context prompt prevents word omission and guides Arabic punctuation and morphology
        if target_lang == "ar":
            initial_prompt = "كتابة نص عربي فصيح ودقيق، بالتشكيل وعلامات الترقيم المناسبة وبدون حذف أي كلمة من الحديث."
        else:
            initial_prompt = "Accurate transcription with complete sentences and proper punctuation, without omissions."

        reporter.progress(0.0)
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

        total_duration = max(0.1, info.duration) if (info and getattr(info, "duration", None)) else None
        new_items: List[SubtitleItem] = []

        for seg in segments:  # Generator: decoding happens lazily here
            if reporter.cancelled:
                raise TaskCancelled()
            # If word timestamps are present, chunk long segments into natural subtitle lines
            if getattr(seg, "words", None) and len(seg.words) > 6:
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

            if total_duration:
                reporter.progress(min(0.99, seg.end / total_duration), seg.end, total_duration, "seconds")

        reporter.progress(1.0, total_duration, total_duration, "seconds")
        return new_items

    def _transcribe_google(
        self,
        audio_file_path: str,
        lang: str,
        chunk_duration: float,
        reporter: ProgressReporter,
    ) -> List[SubtitleItem]:
        """SpeechRecognition Google Web Speech (online; only when the user chose it)."""
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        temp_wav = new_temp_path(".wav", prefix="stt_")

        reporter.stage("stage_decode_audio", 1, 2)
        run_ffmpeg(
            ["-i", audio_file_path, "-vn", "-acodec", "pcm_s16le", "-ac", "1", "-ar", "16000", temp_wav],
            reporter=reporter, duration=probe_duration(audio_file_path),
        )

        try:
            reporter.stage("stage_upload_google", 2, 2)
            new_items: List[SubtitleItem] = []
            with sr.AudioFile(temp_wav) as source:
                total_duration = source.DURATION
                curr_offset = 0.0
                while curr_offset < total_duration:
                    reporter.check_cancelled()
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
                    except sr.UnknownValueError:
                        pass
                    except sr.RequestError as exc:
                        raise RuntimeError(f"Google Speech is unreachable: {exc}") from exc

                    curr_offset += segment_len
                    reporter.progress(min(1.0, curr_offset / total_duration), curr_offset, total_duration, "seconds")
            return new_items
        finally:
            try:
                os.remove(temp_wav)
            except OSError:
                pass

    @staticmethod
    def is_rtl_text(text: str) -> bool:
        """True when the first strong-direction character is Arabic/Hebrew (right-to-left)."""
        for ch in text:
            bidi = unicodedata.bidirectional(ch)
            if bidi in ("R", "AL"):
                return True
            if bidi == "L":
                return False
        return False

    @staticmethod
    def karaoke_word_positions(words: List[str], advances: List[float], space: float,
                               line_x: float, line_w: float, rtl: bool) -> List[float]:
        """Left x of each word (in reading order) so karaoke lines read correctly in RTL and LTR."""
        xs = []
        if rtl:
            x = line_x + line_w
            for adv in advances:
                x -= adv
                xs.append(x)
                x -= space
        else:
            x = line_x
            for adv in advances:
                xs.append(x)
                x += adv + space
        return xs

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
                advances = [float(metrics.horizontalAdvance(w)) for w in words_in_line]
                xs = self.karaoke_word_positions(
                    words_in_line, advances, float(metrics.horizontalAdvance(" ")),
                    line_x, line_w, self.is_rtl_text(line))
                for w, w_x in zip(words_in_line, xs):
                    w_path = QPainterPath()
                    w_path.addText(w_x, baseline_y, font, w)

                    if settings.stroke_width > 0:
                        pen = QPen(QColor(settings.stroke_color), settings.stroke_width * 2)
                        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                        painter.strokePath(w_path, pen)

                    if word_counter == active_word_idx:
                        painter.fillPath(w_path, QBrush(QColor("#00F2FE")))  # Neon Cyan highlight
                    else:
                        painter.fillPath(w_path, QBrush(QColor(settings.text_color)))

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

