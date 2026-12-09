"""
Interactive Canvas View for Mawj (مَوْج)
Displays real-time 60 FPS visualizer preview and allows interactive mouse drag-and-drop placement.
"""

import logging
import os
import time
from typing import Optional
import numpy as np
from PyQt6.QtCore import QRectF, QPointF, Qt, pyqtSignal, QTimer
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import (
    QPainter, QImage, QColor, QCursor, QMouseEvent,
    QPen, QLinearGradient, QRadialGradient
)

from mawj.config import VisualizerSettings, SubtitleSettings, PRESET_GRADIENTS
from mawj.core.audio_processor import AudioProcessor
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.utils.ffmpeg import run_ffmpeg
from mawj.utils.paths import new_temp_path
from mawj.visualizers import get_visualizer

log = logging.getLogger(__name__)


class CanvasView(QWidget):
    """Interactive preview canvas with real-time waveform and subtitle rendering."""

    # Signals emitted when user drags waveform or subtitles
    waveformPositionChanged = pyqtSignal(float, float)  # pos_x_pct, pos_y_pct
    subtitlePositionChanged = pyqtSignal(float)         # pos_y_pct
    imageDimensionsDetected = pyqtSignal(int, int)      # width, height

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(480, 270)

        # Rendering components
        self.audio_processor: Optional[AudioProcessor] = None
        self.subtitle_engine: Optional[SubtitleEngine] = None
        self.vis_settings = VisualizerSettings()
        self.sub_settings = SubtitleSettings()

        # Canvas Virtual Dimensions (Aspect Ratio)
        self.virtual_width = 1920
        self.virtual_height = 1080

        # Background
        self.bg_image: Optional[QImage] = None
        self.bg_path: Optional[str] = None

        # Playback state
        self.current_time: float = 0.0
        self.is_playing: bool = False
        
        # Interactive dragging state
        self.is_dragging_waveform: bool = False
        self.is_dragging_subtitle: bool = False
        self.drag_offset = QPointF(0, 0)

        # 60 FPS animation timer for live preview
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(16)  # ~60 FPS
        self.anim_timer.timeout.connect(self._on_timer_tick)
        self.anim_timer.start()

    def set_aspect_ratio(self, width: int, height: int):
        """Set virtual coordinate system resolution and aspect ratio."""
        self.virtual_width = width
        self.virtual_height = height
        self.update()

    def set_background_image(self, path: Optional[str]):
        """Load and set background image or extract frame if video."""
        self.bg_path = path
        if path and os.path.exists(path):
            ext = os.path.splitext(path)[1].lower()
            if ext in {".mp4", ".mov", ".mkv", ".avi", ".webm"}:
                tmp_bg = new_temp_path(".png", prefix="bg_preview_")
                self.bg_image = None
                for seek in ("1", "0"):  # Very short clips may not have a frame at 1s
                    try:
                        run_ffmpeg(["-ss", seek, "-i", path, "-frames:v", "1", tmp_bg])
                    except Exception as exc:
                        log.warning("Preview frame extraction failed: %s", exc)
                    if os.path.exists(tmp_bg) and os.path.getsize(tmp_bg) > 0:
                        self.bg_image = QImage(tmp_bg)
                        break
                try:
                    os.remove(tmp_bg)
                except OSError:
                    pass
            else:
                self.bg_image = QImage(path)

            if self.bg_image and not self.bg_image.isNull():
                w, h = self.bg_image.width(), self.bg_image.height()
                if w > 0 and h > 0:
                    self.imageDimensionsDetected.emit(w, h)
        else:
            self.bg_image = None
        self.update()

    def set_live_frame(self, frame_img: QImage):
        """Update canvas background live frame during video playback."""
        self.bg_image = frame_img
        self.update()

    def set_audio_processor(self, processor: AudioProcessor):
        self.audio_processor = processor
        self.update()

    def set_subtitle_engine(self, engine: SubtitleEngine):
        self.subtitle_engine = engine
        self.update()

    def set_playback_time(self, time_sec: float):
        self.current_time = max(0.0, time_sec)
        self.update()

    def _on_timer_tick(self):
        """Timer tick to smoothly repaint canvas during playback or preview."""
        if self.isVisible():
            self.update()

    def get_canvas_bounds(self) -> QRectF:
        """Calculate letterboxed aspect-fit rect within the widget size."""
        w_avail = self.width() - 16
        h_avail = self.height() - 16
        
        if w_avail <= 0 or h_avail <= 0:
            return QRectF(0, 0, 100, 100)

        aspect = self.virtual_width / float(self.virtual_height)
        widget_aspect = w_avail / float(h_avail)

        if widget_aspect > aspect:
            # Constrained by height
            canvas_h = h_avail
            canvas_w = h_avail * aspect
        else:
            # Constrained by width
            canvas_w = w_avail
            canvas_h = w_avail / aspect

        x = (self.width() - canvas_w) / 2.0
        y = (self.height() - canvas_h) / 2.0
        return QRectF(x, y, canvas_w, canvas_h)

    def virtual_to_widget_rect(self, v_rect: QRectF, canvas_rect: QRectF) -> QRectF:
        """Map a virtual coordinate rectangle to current widget screen coordinates."""
        scale_x = canvas_rect.width() / self.virtual_width
        scale_y = canvas_rect.height() / self.virtual_height
        return QRectF(
            canvas_rect.left() + v_rect.left() * scale_x,
            canvas_rect.top() + v_rect.top() * scale_y,
            v_rect.width() * scale_x,
            v_rect.height() * scale_y
        )

    def get_waveform_virtual_rect(self) -> QRectF:
        """Get bounding rect of waveform in virtual coordinate system."""
        wave_w = (self.vis_settings.width / 100.0) * self.virtual_width
        wave_h = (self.vis_settings.height / 100.0) * self.virtual_height
        cx = (self.vis_settings.pos_x / 100.0) * self.virtual_width
        cy = (self.vis_settings.pos_y / 100.0) * self.virtual_height
        return QRectF(cx - wave_w / 2.0, cy - wave_h / 2.0, wave_w, wave_h)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # 1. Fill entire widget background with dark slate
        painter.fillRect(self.rect(), QColor("#0B0C12"))

        # 2. Canvas letterbox area
        canvas_rect = self.get_canvas_bounds()

        # Canvas drop shadow and border
        painter.setPen(QPen(QColor("#242B40"), 2.0))
        painter.setBrush(QColor("#12141F"))
        painter.drawRoundedRect(canvas_rect, 8.0, 8.0)

        # Clip inside canvas area
        painter.save()
        painter.setClipRect(canvas_rect)

        # 3. Background Drawing (Aspect-fit/fill to prevent any stretching)
        if self.bg_image and not self.bg_image.isNull():
            img_w = self.bg_image.width()
            img_h = self.bg_image.height()
            if img_w > 0 and img_h > 0:
                scale = max(canvas_rect.width() / img_w, canvas_rect.height() / img_h)
                draw_w = img_w * scale
                draw_h = img_h * scale
                draw_x = canvas_rect.center().x() - draw_w / 2.0
                draw_y = canvas_rect.center().y() - draw_h / 2.0
                painter.drawImage(QRectF(draw_x, draw_y, draw_w, draw_h), self.bg_image)
        else:
            # Default elegant dark space gradient
            bg_grad = QLinearGradient(canvas_rect.topLeft(), canvas_rect.bottomRight())
            bg_grad.setColorAt(0.0, QColor("#10121C"))
            bg_grad.setColorAt(0.5, QColor("#181B2B"))
            bg_grad.setColorAt(1.0, QColor("#0B0C14"))
            painter.fillRect(canvas_rect, bg_grad)

            # Ambient radial glow
            center = canvas_rect.center()
            rad_glow = QRadialGradient(center, canvas_rect.width() * 0.6)
            rad_glow.setColorAt(0.0, QColor(0, 242, 254, 25))
            rad_glow.setColorAt(1.0, QColor(0, 0, 0, 180))
            painter.fillRect(canvas_rect, rad_glow)

        # 4. Fetch FFT Spectrum
        if self.audio_processor and self.audio_processor.audio_data is not None:
            spectrum = self.audio_processor.get_spectrum_at_time(
                self.current_time,
                num_bars=self.vis_settings.bar_count,
                smoothness=self.vis_settings.smoothness
            )
        else:
            # Ambient idle demo wave when no audio is loaded yet
            t = self.current_time if self.current_time > 0 else (time.time() % 1000.0)
            bars = np.zeros(self.vis_settings.bar_count, dtype=np.float32)
            for b in range(self.vis_settings.bar_count):
                bars[b] = 0.2 + 0.35 * (np.sin(t * 3.0 + b * 0.25) * 0.5 + 0.5)
            spectrum = bars

        # 5. Render Audio Waveform (only if enabled)
        if self.vis_settings.enabled:
            v_wave_rect = self.get_waveform_virtual_rect()
            s_wave_rect = self.virtual_to_widget_rect(v_wave_rect, canvas_rect)

            vis = get_visualizer(self.vis_settings.style)
            color_hexes = PRESET_GRADIENTS.get(self.vis_settings.color_preset, {}).get("colors", self.vis_settings.custom_colors)
            qcolors = [QColor(h) for h in color_hexes]

            vis.render(
                painter=painter,
                rect=s_wave_rect,
                spectrum=spectrum,
                colors=qcolors,
                glow=self.vis_settings.glow_intensity,
                time_sec=self.current_time
            )

            # Interactive selection highlight if dragging or hovering
            if self.is_dragging_waveform:
                sel_pen = QPen(QColor("#00F2FE"), 1.5, Qt.PenStyle.DashLine)
                painter.setPen(sel_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(s_wave_rect, 6.0, 6.0)

        # 6. Render Subtitles
        if self.subtitle_engine and self.sub_settings.enabled:
            # Scale font size according to canvas scaling
            scale_factor = canvas_rect.height() / self.virtual_height
            scaled_sub_settings = SubtitleSettings(
                enabled=self.sub_settings.enabled,
                font_family=self.sub_settings.font_family,
                font_size=max(10, int(self.sub_settings.font_size * scale_factor)),
                font_bold=self.sub_settings.font_bold,
                text_color=self.sub_settings.text_color,
                stroke_color=self.sub_settings.stroke_color,
                stroke_width=max(1, int(self.sub_settings.stroke_width * scale_factor)),
                box_color=self.sub_settings.box_color,
                style=self.sub_settings.style,
                pos_y=self.sub_settings.pos_y
            )
            self.subtitle_engine.render_subtitle(painter, canvas_rect, scaled_sub_settings, self.current_time)

        painter.restore()
        painter.end()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            canvas_rect = self.get_canvas_bounds()
            v_wave = self.get_waveform_virtual_rect()
            s_wave = self.virtual_to_widget_rect(v_wave, canvas_rect)

            pos = event.position()
            if s_wave.contains(pos):
                self.is_dragging_waveform = True
                self.drag_offset = pos - s_wave.center()
                self.setCursor(QCursor(Qt.CursorShape.SizeAllCursor))
                self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        canvas_rect = self.get_canvas_bounds()
        pos = event.position()

        if self.is_dragging_waveform:
            # Compute new center relative to canvas bounds
            new_cx = pos.x() - self.drag_offset.x()
            new_cy = pos.y() - self.drag_offset.y()

            # Convert to percentages
            pct_x = ((new_cx - canvas_rect.left()) / canvas_rect.width()) * 100.0
            pct_y = ((new_cy - canvas_rect.top()) / canvas_rect.height()) * 100.0

            pct_x = float(np.clip(pct_x, 10.0, 90.0))
            pct_y = float(np.clip(pct_y, 10.0, 95.0))

            self.vis_settings.pos_x = pct_x
            self.vis_settings.pos_y = pct_y
            self.waveformPositionChanged.emit(pct_x, pct_y)
            self.update()
        else:
            # Hover cursor feedback
            v_wave = self.get_waveform_virtual_rect()
            s_wave = self.virtual_to_widget_rect(v_wave, canvas_rect)
            if s_wave.contains(pos):
                self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            else:
                self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging_waveform = False
            self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
            self.update()

