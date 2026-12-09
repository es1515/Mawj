"""
High-Performance Video Rendering Engine for Mawj (مَوْج)
Streams rendered visualizer frames directly into FFmpeg via memory pipe.
Supports Image and Video backgrounds, hardware acceleration, and audio multiplexing.
"""

import logging
import os
from typing import Callable, Optional
import numpy as np

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QImage, QColor

from mawj.config import VisualizerSettings, SubtitleSettings, ExportSettings, PRESET_GRADIENTS
from mawj.core.audio_processor import AudioProcessor
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.core.tasks import ProgressReporter, TaskCancelled
from mawj.utils.ffmpeg import FFmpegPipe
from mawj.visualizers import get_visualizer

log = logging.getLogger(__name__)

BACKGROUND_VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
MAX_EXPORT_DIMENSION = 8192


class VideoEngine:
    """Renders composite visualizer and subtitles to MP4 video using FFmpeg stream pipe."""

    def __init__(self):
        self._cancel_requested = False
        self._reporter: Optional[ProgressReporter] = None

    def cancel(self):
        self._cancel_requested = True
        if self._reporter is not None:
            self._reporter.cancel()

    def render_frame_to_image(
        self,
        width: int,
        height: int,
        time_sec: float,
        spectrum: np.ndarray,
        vis_settings: VisualizerSettings,
        sub_settings: SubtitleSettings,
        sub_engine: Optional[SubtitleEngine] = None,
        bg_image: Optional[QImage] = None,
        is_transparent_overlay: bool = False
    ) -> QImage:
        """Render a single composite frame to a QImage."""
        canvas_rect = QRectF(0, 0, width, height)
        frame_img = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)

        if is_transparent_overlay:
            frame_img.fill(QColor(0, 0, 0, 0))  # Transparent alpha canvas for video overlay
        else:
            frame_img.fill(QColor("#0B0C12"))

        painter = QPainter(frame_img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # 1. Background (Only when not transparent overlay)
        if not is_transparent_overlay:
            if bg_image is not None and not bg_image.isNull():
                img_w = bg_image.width()
                img_h = bg_image.height()
                if img_w > 0 and img_h > 0:
                    scale = max(canvas_rect.width() / img_w, canvas_rect.height() / img_h)
                    draw_w = img_w * scale
                    draw_h = img_h * scale
                    draw_x = canvas_rect.center().x() - draw_w / 2.0
                    draw_y = canvas_rect.center().y() - draw_h / 2.0
                    painter.drawImage(QRectF(draw_x, draw_y, draw_w, draw_h), bg_image)
            else:
                # Elegant dark glass gradient
                from PyQt6.QtGui import QLinearGradient
                grad = QLinearGradient(0, 0, width, height)
                grad.setColorAt(0.0, QColor("#0D0E15"))
                grad.setColorAt(0.5, QColor("#141724"))
                grad.setColorAt(1.0, QColor("#090A10"))
                painter.fillRect(canvas_rect, grad)

                # Subtle studio vignette / ambient light
                painter.setPen(Qt.PenStyle.NoPen)
                center_x = width / 2.0
                center_y = height / 2.0
                from PyQt6.QtGui import QRadialGradient
                radial = QRadialGradient(center_x, center_y, max(width, height) * 0.7)
                radial.setColorAt(0.0, QColor(0, 242, 254, 20))
                radial.setColorAt(1.0, QColor(0, 0, 0, 160))
                painter.fillRect(canvas_rect, radial)

        # 2. Audio Visualizer Waveform (only if enabled)
        if vis_settings.enabled:
            vis = get_visualizer(vis_settings.style)
            
            # Determine wave bounding rect based on percentage settings
            wave_w = (vis_settings.width / 100.0) * width
            wave_h = (vis_settings.height / 100.0) * height
            center_x = (vis_settings.pos_x / 100.0) * width
            center_y = (vis_settings.pos_y / 100.0) * height
            
            wave_rect = QRectF(
                center_x - wave_w / 2.0,
                center_y - wave_h / 2.0,
                wave_w,
                wave_h
            )

            # Color palette
            color_hexes = PRESET_GRADIENTS.get(vis_settings.color_preset, {}).get("colors", vis_settings.custom_colors)
            qcolors = [QColor(h) for h in color_hexes]

            vis.render(
                painter=painter,
                rect=wave_rect,
                spectrum=spectrum,
                colors=qcolors,
                glow=vis_settings.glow_intensity,
                time_sec=time_sec
            )

        # 3. Subtitles
        if sub_engine is not None and sub_settings.enabled:
            sub_engine.render_subtitle(painter, canvas_rect, sub_settings, time_sec)

        painter.end()
        return frame_img

    def render_video(
        self,
        audio_processor: AudioProcessor,
        vis_settings: VisualizerSettings,
        sub_settings: SubtitleSettings,
        sub_engine: Optional[SubtitleEngine],
        export_settings: ExportSettings,
        output_path: str,
        background_path: Optional[str] = None,
        progress_callback: Optional[Callable[[int], None]] = None,
        reporter: Optional[ProgressReporter] = None,
    ) -> bool:
        """
        Render the complete video by streaming frames straight into FFmpeg.

        Progress is reported in three stages (spectrum analysis, frame
        rendering, finalizing). If a `reporter` is supplied, cancellation raises
        TaskCancelled; with only the legacy `progress_callback`, cancel() makes
        this return False. A cancelled or failed render never leaves a broken
        half-written video behind.
        """
        external_reporter = reporter is not None
        reporter = reporter if reporter is not None else ProgressReporter()
        self._reporter = reporter
        self._cancel_requested = False

        if audio_processor.audio_data is None or not audio_processor.file_path:
            raise ValueError("No audio loaded in processor.")

        width = int(export_settings.width)
        height = int(export_settings.height)
        fps = int(export_settings.fps)
        if not (2 <= width <= MAX_EXPORT_DIMENSION and 2 <= height <= MAX_EXPORT_DIMENSION):
            raise ValueError(f"Unsupported export size {width}x{height}.")
        if fps not in (24, 25, 30, 50, 60):
            raise ValueError(f"Unsupported frame rate {fps}.")
        width -= width % 2
        height -= height % 2

        duration = audio_processor.duration
        total_frames = int(np.ceil(duration * fps))
        if total_frames <= 0:
            raise ValueError("Audio duration is 0 seconds.")

        out_dir = os.path.dirname(os.path.abspath(output_path))
        if not os.path.isdir(out_dir):
            raise FileNotFoundError(f"Output folder does not exist: {out_dir}")

        # Detect if background is a moving video or a static image
        is_bg_video = False
        bg_image: Optional[QImage] = None
        if background_path and os.path.exists(background_path):
            ext = os.path.splitext(background_path)[1].lower()
            if ext in BACKGROUND_VIDEO_EXTENSIONS:
                is_bg_video = True
            else:
                bg_image = QImage(background_path)

        # Scale static background once (cover + center crop)
        if bg_image is not None and not bg_image.isNull():
            bg_image = bg_image.scaled(
                width, height,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            if bg_image.width() != width or bg_image.height() != height:
                crop_x = (bg_image.width() - width) // 2
                crop_y = (bg_image.height() - height) // 2
                bg_image = bg_image.copy(crop_x, crop_y, width, height)

        stage_count = 3 if vis_settings.enabled else 2
        stage_idx = 1

        # Stage 1: precompute all spectrum frames (only if the waveform is shown)
        if vis_settings.enabled:
            reporter.stage("stage_analyze_spectrum", stage_idx, stage_count)
            stage_idx += 1
            spectrum_frames = audio_processor.precompute_all_frames(
                fps=fps,
                num_bars=vis_settings.bar_count,
                smoothness=vis_settings.smoothness,
                reporter=reporter,
            )
            empty_spectrum = None
        else:
            spectrum_frames = None
            empty_spectrum = np.zeros(vis_settings.bar_count, dtype=np.float32)

        audio_src = audio_processor.file_path

        # Is the background video the very same file as the audio source?
        is_same_source = False
        if is_bg_video and background_path and audio_src:
            try:
                is_same_source = os.path.samefile(background_path, audio_src)
            except OSError:
                is_same_source = os.path.normcase(os.path.abspath(background_path)) == \
                    os.path.normcase(os.path.abspath(audio_src))

        encode_args = [
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "veryfast",
            "-b:v", f"{int(export_settings.bitrate_kbps)}k",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
        ]
        raw_input = [
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{width}x{height}", "-pix_fmt", "bgra", "-r", str(fps),
            "-i", "-",
        ]
        overlay_filter = (
            f"[0:v]fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1[bg];[bg][1:v]overlay=0:0[outv]"
        )

        if is_bg_video and is_same_source:
            # Video with its own native audio: keep 100% native A/V sync
            ffmpeg_args = (["-i", background_path] + raw_input +
                           ["-filter_complex", overlay_filter, "-map", "[outv]", "-map", "0:a:0?"] +
                           encode_args + ["-af", "aresample=async=1000", "-shortest", output_path])
        elif is_bg_video:
            # Separate background video, looped seamlessly under the chosen audio track
            ffmpeg_args = (["-stream_loop", "-1", "-i", background_path] + raw_input +
                           ["-i", audio_src, "-filter_complex", overlay_filter,
                            "-map", "[outv]", "-map", "2:a:0"] +
                           encode_args + ["-af", "aresample=async=1000", "-shortest", output_path])
        else:
            ffmpeg_args = (raw_input + ["-i", audio_src, "-map", "0:v:0", "-map", "1:a:0"] +
                           encode_args + ["-shortest", output_path])

        pipe: Optional[FFmpegPipe] = None
        try:
            reporter.stage("stage_render_frames", stage_idx, stage_count)
            stage_idx += 1
            pipe = FFmpegPipe(ffmpeg_args)
            report_step = max(1, total_frames // 200)
            frame_bytes = width * height * 4

            for frame_idx in range(total_frames):
                if self._cancel_requested or reporter.cancelled:
                    raise TaskCancelled()

                time_sec = frame_idx / float(fps)
                spectrum = spectrum_frames[frame_idx] if spectrum_frames is not None else empty_spectrum

                frame_img = self.render_frame_to_image(
                    width=width,
                    height=height,
                    time_sec=time_sec,
                    spectrum=spectrum,
                    vis_settings=vis_settings,
                    sub_settings=sub_settings,
                    sub_engine=sub_engine,
                    bg_image=None if is_bg_video else bg_image,
                    is_transparent_overlay=is_bg_video
                )

                # QImage ARGB32_Premultiplied == FFmpeg "bgra" on little-endian Windows/x86
                pipe.write(frame_img.bits().asstring(frame_bytes))

                if frame_idx % report_step == 0 or frame_idx == total_frames - 1:
                    done = frame_idx + 1
                    if progress_callback:
                        progress_callback(int(done / total_frames * 100))
                    reporter.progress(done / total_frames, done, total_frames, "frames")

            reporter.stage("stage_finalize", stage_idx, stage_count)
            reporter.busy()
            pipe.finish()
            pipe = None
            reporter.progress(1.0)

            ok = os.path.exists(output_path) and os.path.getsize(output_path) > 0
            log.info("Rendered %s (%dx%d @ %d fps, %d frames)", output_path, width, height, fps, total_frames)
            return ok

        except TaskCancelled:
            log.info("Render cancelled by user")
            self._discard_partial(pipe, output_path)
            if external_reporter:
                raise
            return False
        except BaseException:
            self._discard_partial(pipe, output_path)
            raise
        finally:
            self._cancel_requested = False

    @staticmethod
    def _discard_partial(pipe: Optional[FFmpegPipe], output_path: str):
        if pipe is not None:
            pipe.kill()
        try:
            if os.path.exists(output_path):
                os.remove(output_path)
        except OSError:
            log.warning("Could not remove partial output %s", output_path)
