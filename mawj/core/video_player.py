"""
Synchronized Video Background Player for Mawj (مَوْج)
Decodes moving video frames using PyAV (FFmpeg C-libs) and streams QImages to CanvasView
in lockstep with QMediaPlayer playback and interactive seeking.
"""

import os
import time
from typing import Optional

import av
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtGui import QImage


class VideoDecodeWorker(QThread):
    """Background worker thread that decodes frames sequentially at video frame rate."""
    frameReady = pyqtSignal(QImage)

    def __init__(self, video_path: str):
        super().__init__()
        self.video_path = video_path
        self.running = True
        self.is_playing = False
        self.target_seek: Optional[float] = None
        self._container = None
        self._stream = None

    def seek_to(self, target_sec: float):
        self.target_seek = max(0.0, target_sec)

    def set_playing(self, playing: bool):
        self.is_playing = playing

    def run(self):
        try:
            self._container = av.open(self.video_path)
            self._stream = self._container.streams.video[0]
            self._stream.thread_type = "AUTO"
        except Exception as e:
            print(f"[VideoDecodeWorker] Error opening video {self.video_path}: {e}")
            return

        t_base = float(self._stream.time_base) if self._stream.time_base else 1.0 / 30.0
        t_start_wall = None
        curr_frame_time = 0.0

        while self.running:
            # 1. Handle explicit seek
            if self.target_seek is not None:
                seek_time = self.target_seek
                self.target_seek = None
                pts = int(seek_time / t_base)
                try:
                    self._container.seek(pts, any_frame=False, backward=True, stream=self._stream)
                    for f in self._container.decode(self._stream):
                        f_time = float(f.pts * t_base) if f.pts is not None else (f.time or 0.0)
                        if f_time >= seek_time - 0.05:
                            arr = f.to_rgb().to_ndarray()
                            h, w, ch = arr.shape
                            qimg = QImage(arr.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
                            self.frameReady.emit(qimg)
                            curr_frame_time = f_time
                            break
                except Exception:
                    pass
                t_start_wall = time.time() - curr_frame_time
                continue

            # 2. If paused, sleep lightly
            if not self.is_playing:
                time.sleep(0.02)
                continue

            # 3. If playing, decode sequential frames
            if t_start_wall is None:
                t_start_wall = time.time() - curr_frame_time

            try:
                for f in self._container.decode(self._stream):
                    if not self.running or self.target_seek is not None or not self.is_playing:
                        break
                    f_time = float(f.pts * t_base) if f.pts is not None else (f.time or 0.0)
                    curr_frame_time = f_time
                    expected_wall = t_start_wall + f_time
                    now = time.time()
                    if expected_wall > now:
                        time.sleep(min(0.04, expected_wall - now))

                    arr = f.to_rgb().to_ndarray()
                    h, w, ch = arr.shape
                    qimg = QImage(arr.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
                    self.frameReady.emit(qimg)
            except Exception:
                # End of video: loop back to beginning if still playing
                if self.running and self.is_playing:
                    self.target_seek = 0.0

        if self._container:
            try:
                self._container.close()
            except Exception:
                pass


class VideoBackgroundPlayer(QObject):
    """Manages decoding and real-time streaming of moving video backgrounds."""
    frameReady = pyqtSignal(QImage)
    dimensionsDetected = pyqtSignal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_video_path: Optional[str] = None
        self._worker: Optional[VideoDecodeWorker] = None
        self.width = 0
        self.height = 0
        self.duration = 0.0

    def load_video(self, path: str) -> bool:
        self.stop()
        self.close()

        if not path or not os.path.exists(path):
            self.current_video_path = None
            return False

        ext = os.path.splitext(path)[1].lower()
        if ext not in {".mp4", ".mov", ".mkv", ".avi", ".webm"}:
            return False

        try:
            container = av.open(path)
            stream = container.streams.video[0]
            self.width = stream.width
            self.height = stream.height
            self.duration = float(stream.duration * stream.time_base) if (stream.duration and stream.time_base) else 0.0

            first_frame_img = None
            for f in container.decode(stream):
                arr = f.to_rgb().to_ndarray()
                h, w, ch = arr.shape
                first_frame_img = QImage(arr.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
                break
            container.close()

            self.current_video_path = path
            self._worker = VideoDecodeWorker(path)
            self._worker.frameReady.connect(self.frameReady.emit)
            self._worker.start()

            if first_frame_img and not first_frame_img.isNull():
                self.frameReady.emit(first_frame_img)
            if self.width > 0 and self.height > 0:
                self.dimensionsDetected.emit(self.width, self.height)
            return True
        except Exception as e:
            print(f"[VideoBackgroundPlayer] Error probe/load {path}: {e}")
            return False

    def play(self):
        if self._worker:
            self._worker.set_playing(True)

    def pause(self):
        if self._worker:
            self._worker.set_playing(False)

    def stop(self):
        if self._worker:
            self._worker.set_playing(False)
            self._worker.seek_to(0.0)

    def seek(self, time_sec: float):
        if self._worker:
            self._worker.seek_to(time_sec)

    def close(self):
        if self._worker:
            self._worker.running = False
            self._worker.set_playing(False)
            self._worker.wait(400)
            self._worker = None
        self.current_video_path = None

