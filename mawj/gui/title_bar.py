"""
Custom Title Bar for Mawj (مَوْج)
Provides a sleek, modern frameless title bar with custom window controls (minimize, maximize, close),
app branding, integrated language switcher, live media status pill, and smooth window dragging.
"""

import os
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton, QFrame
)
from PyQt6.QtGui import QPixmap, QMouseEvent

from mawj.config import APP_NAME
from mawj.utils.asset_helper import get_asset_path


class CustomTitleBar(QFrame):
    """Modern custom window title bar replacing the default OS title bar."""

    languageToggled = pyqtSignal()
    aboutRequested = pyqtSignal()
    updatesRequested = pyqtSignal()

    def __init__(self, parent_window: QWidget):
        super().__init__(parent_window)
        self.parent_window = parent_window
        self._drag_start_pos: QPoint = QPoint()
        self._is_dragging = False
        self.current_lang = "en"  # Default English

        # Fix layout direction so window controls always stay on the top-right corner
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setObjectName("customTitleBar")
        self.setFixedHeight(46)
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 0, 0)
        layout.setSpacing(10)

        # 1. Left Section: Logo & App Branding
        brand_box = QHBoxLayout()
        brand_box.setSpacing(8)
        brand_box.setContentsMargins(0, 0, 0, 0)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(28, 28)
        png_path = get_asset_path("logo.png")
        if os.path.exists(png_path):
            pix = QPixmap(png_path).scaled(
                26, 26,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.lbl_logo.setPixmap(pix)
        brand_box.addWidget(self.lbl_logo)

        self.lbl_title = QLabel(APP_NAME)
        self.lbl_title.setObjectName("titleBarBrandText")
        brand_box.addWidget(self.lbl_title)

        # Pro Badge with Glowing Neon Accent
        self.lbl_badge = QLabel("60 FPS")
        self.lbl_badge.setObjectName("titleBarProBadge")
        brand_box.addWidget(self.lbl_badge)

        layout.addLayout(brand_box)
        layout.addStretch(1)

        # 2. Center Section: Active Media Status Capsule
        self.lbl_status_pill = QLabel("No Media Selected")
        self.lbl_status_pill.setObjectName("titleBarStatusPill")
        self.lbl_status_pill.setFixedHeight(26)
        self.lbl_status_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_status_pill, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(1)

        # Right Section: Updates Button, Guide Button, Language Switcher & Window Controls
        right_box = QHBoxLayout()
        right_box.setSpacing(8)
        right_box.setContentsMargins(0, 0, 0, 0)

        # Check for Updates Button
        self.btn_updates = QPushButton("Updates")
        self.btn_updates.setObjectName("titleBtnUpdates")
        self.btn_updates.setFixedHeight(28)
        self.btn_updates.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_updates.clicked.connect(self.updatesRequested.emit)
        right_box.addWidget(self.btn_updates)

        # Guide & About Button
        self.btn_guide = QPushButton("Guide")
        self.btn_guide.setObjectName("titleBtnGuide")
        self.btn_guide.setFixedHeight(28)
        self.btn_guide.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_guide.clicked.connect(self.aboutRequested.emit)
        right_box.addWidget(self.btn_guide)

        # Modern Glass Language Switcher Button
        self.btn_lang = QPushButton("العربية")
        self.btn_lang.setObjectName("titleBtnLang")
        self.btn_lang.setFixedHeight(28)
        self.btn_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lang.clicked.connect(self.languageToggled.emit)
        right_box.addWidget(self.btn_lang)

        # Window Control Buttons (Minimize, Maximize, Close)
        btn_box = QHBoxLayout()
        btn_box.setSpacing(0)
        btn_box.setContentsMargins(4, 0, 0, 0)

        # Minimize Button
        self.btn_min = QPushButton("—")
        self.btn_min.setObjectName("titleBtnMin")
        self.btn_min.setFixedSize(46, 46)
        self.btn_min.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_min.clicked.connect(self.parent_window.showMinimized)
        btn_box.addWidget(self.btn_min)

        # Maximize / Restore Button
        self.btn_max = QPushButton("□")
        self.btn_max.setObjectName("titleBtnMax")
        self.btn_max.setFixedSize(46, 46)
        self.btn_max.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_max.clicked.connect(self._toggle_maximize)
        btn_box.addWidget(self.btn_max)

        # Close Button
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("titleBtnClose")
        self.btn_close.setFixedSize(46, 46)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.clicked.connect(self.parent_window.close)
        btn_box.addWidget(self.btn_close)

        right_box.addLayout(btn_box)
        layout.addLayout(right_box)

    def set_media_title(self, filename: str, duration_str: str = ""):
        """Update center status pill with loaded track name."""
        if filename:
            name_cut = (filename[:32] + "...") if len(filename) > 35 else filename
            dur_text = f" ({duration_str})" if duration_str else ""
            self.lbl_status_pill.setText(f"{name_cut}{dur_text}")
            self.lbl_status_pill.setStyleSheet(
                "background-color: #111A2E; color: #00F2FE; border: 1px solid #00F2FE55;"
            )
        else:
            self.clear_media()

    def clear_media(self):
        """Reset the center capsule back to 'No Media Selected'."""
        txt = "لم يتم اختيار وسائط" if self.current_lang == "ar" else "No Media Selected"
        self.lbl_status_pill.setText(txt)
        self.lbl_status_pill.setStyleSheet(
            "background-color: #121524; color: #94A3B8; border: 1px solid #232B40;"
        )

    def set_language(self, lang: str):
        self.current_lang = lang
        self.lbl_title.setText(APP_NAME)
        if lang == "ar":
            self.btn_lang.setText("English")
            self.btn_guide.setText("دليل الاستخدام")
            self.btn_updates.setText("فحص التحديثات")
            self.btn_updates.setToolTip("فحص وتنزيل أحدث إصدارات البرنامج")
        else:
            self.btn_lang.setText("العربية")
            self.btn_guide.setText("User Guide")
            self.btn_updates.setText("Updates")
            self.btn_updates.setToolTip("Check for new releases and updates")

    def _toggle_maximize(self):
        if self.parent_window.isMaximized():
            self.parent_window.showNormal()
            self.btn_max.setText("□")
        else:
            self.parent_window.showMaximized()
            self.btn_max.setText("❐")

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = True
            self._drag_start_pos = event.globalPosition().toPoint() - self.parent_window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._is_dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            if self.parent_window.isMaximized():
                self.parent_window.showNormal()
                self.btn_max.setText("□")
                self._drag_start_pos = QPoint(self.parent_window.width() // 2, 20)
            self.parent_window.move(event.globalPosition().toPoint() - self._drag_start_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._is_dragging = False

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_maximize()
            event.accept()
