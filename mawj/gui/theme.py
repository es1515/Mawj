"""
Modern Dark Glassmorphic Theme & QSS Styles for Mawj (مَوْج)
"""

_THEME_TEMPLATE = """
/* Mawj (مَوْج) Modern Glassmorphic Dark Stylesheet */

/* Base Widget Typography and Palette */
QWidget {
    color: #E2E8F0;
    font-family: '__FONT_FAMILY__', 'IBM Plex Sans Arabic', 'Segoe UI', 'Tahoma', sans-serif;
    font-size: 13px;
    selection-background-color: #00F2FE;
    selection-color: #0D0E15;
}

/* Main Window Background */
QMainWindow {
    background-color: #090A10;
    border: 1px solid #1E2336;
    border-radius: 12px;
}

/* Eliminate all unwanted backgrounds and frames behind text/labels across the entire application */
QLabel {
    background: transparent;
    background-color: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}

QSlider {
    background: transparent;
    background-color: transparent;
}

/* Scroll Area Backgrounds */
QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {
    background: transparent;
    background-color: transparent;
    border: none;
}

/* Eliminate all unwanted backgrounds and frames behind text/labels across the entire application */
QLabel {
    background: transparent;
    background-color: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}

/* Scroll Area Backgrounds */
QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {
    background: transparent;
    background-color: transparent;
    border: none;
}

/* Custom Frameless Title Bar */
QFrame#customTitleBar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #090B12, stop:0.5 #101321, stop:1 #0B0E18);
    border-bottom: 1px solid #1C2337;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
}

QLabel#titleBarBrandText {
    color: #00F2FE;
    font-size: 14px;
    font-weight: 800;
}

QLabel#titleBarProBadge {
    background-color: #0F1424;
    color: #00F2FE;
    font-size: 10px;
    font-weight: 800;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid #00F2FE44;
}

QLabel#titleBarStatusPill {
    background-color: #111422;
    color: #94A3B8;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 18px;
    border-radius: 13px;
    border: 1px solid #22293E;
    min-height: 24px;
    max-height: 24px;
}

QLabel#titleBarStatusPill:hover {
    border-color: #00F2FE55;
    color: #CBD5E1;
}

QPushButton#titleBtnLang, QPushButton#titleBtnGuide {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #15192A, stop:1 #111422);
    border: 1.5px solid #28334E;
    border-radius: 14px;
    color: #E2E8F0;
    font-size: 12px;
    font-weight: 600;
    padding: 2px 14px;
}

QPushButton#titleBtnLang:hover, QPushButton#titleBtnGuide:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1E2540, stop:1 #181E32);
    border-color: #00F2FE;
    color: #00F2FE;
}

QPushButton#titleBtnLang:pressed, QPushButton#titleBtnGuide:pressed {
    background-color: #0E111C;
    border-color: #00C6FF;
}

QPushButton#titleBtnMin, QPushButton#titleBtnMax {
    background-color: transparent;
    border: none;
    border-radius: 0px;
    color: #94A3B8;
    font-size: 14px;
    font-weight: bold;
}

QPushButton#titleBtnMin:hover, QPushButton#titleBtnMax:hover {
    background-color: #1C2338;
    color: #00F2FE;
}

QPushButton#titleBtnClose {
    background-color: transparent;
    border: none;
    border-radius: 0px;
    border-top-right-radius: 12px;
    color: #94A3B8;
    font-size: 14px;
    font-weight: bold;
}

QPushButton#titleBtnClose:hover {
    background-color: #EF4444;
    color: #FFFFFF;
}

/* Panels and Cards */
QFrame#cardFrame, QGroupBox {
    background-color: #141724;
    border: 1px solid #23283B;
    border-radius: 12px;
    margin-top: 12px;
    padding: 12px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 2px 10px;
    color: #00F2FE;
    font-weight: bold;
    font-size: 13px;
    background-color: #141724;
    border-radius: 4px;
    background-color: #141724;
    border-radius: 4px;
}

/* Modern Studio Floating Pill Tab Widget */
QTabWidget::pane {
    border: 1px solid #1E2438;
    background-color: #101321;
    border-radius: 12px;
    padding: 8px;
}

QTabBar {
    background: transparent;
}

QTabBar::tab {
    background-color: #131726;
    color: #94A3B8;
    padding: 7px 18px;
    margin: 2px 4px 4px 4px;
    border-radius: 8px;
    border: 1px solid #1E253A;
    font-weight: 600;
    font-size: 12px;
}

QTabBar::tab:selected {
    background: rgba(0, 242, 254, 0.12);
    color: #00F2FE;
    border: 1px solid #00F2FE;
}

QTabBar::tab:hover:!selected {
    background-color: #1A2035;
    color: #E2E8F0;
    border-color: #2D3958;
}

/* Push Buttons - Sleek modern glassmorphic */
QPushButton {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid #2B344D;
    border-radius: 8px;
    color: #F1F5F9;
    padding: 7px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background: rgba(0, 242, 254, 0.12);
    border-color: #00F2FE;
    color: #00F2FE;
}

QPushButton:pressed {
    background: rgba(0, 242, 254, 0.22);
    border-color: #00C6FF;
    color: #FFFFFF;
}

QPushButton:disabled {
    background: rgba(255, 255, 255, 0.02);
    border-color: #1C2030;
    color: #475569;
}

/* Primary Action Accent Button (Render) */
QPushButton#primaryButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #6366F1);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13px;
    border-radius: 8px;
    padding: 10px 20px;
}

QPushButton#primaryButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0EA5E9, stop:1 #818CF8);
    border-color: #38BDF8;
    color: #FFFFFF;
}

QPushButton#primaryButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369A1, stop:1 #4F46E5);
}

/* Accent Action Button (AI Transcribe) */
QPushButton#accentButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366F1, stop:1 #A855F7);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #FFFFFF;
    font-weight: 700;
    border-radius: 8px;
    padding: 8px 16px;
}

QPushButton#accentButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #818CF8, stop:1 #C084FC);
    border-color: #C084FC;
}

/* Dedicated Playback Control Buttons */
QPushButton#btnPlaybackPlay, QPushButton#btnPlaybackStop {
    background: #141829;
    border: 1px solid #28334E;
    border-radius: 8px;
    color: #E2E8F0;
    font-size: 14px;
    font-weight: bold;
    padding: 0px;
}

QPushButton#btnPlaybackPlay:hover, QPushButton#btnPlaybackStop:hover {
    background: #1F2742;
    border-color: #00F2FE;
    color: #00F2FE;
}

QPushButton#btnPlaybackPlay:pressed, QPushButton#btnPlaybackStop:pressed {
    background: #0E121E;
    border-color: #00C6FF;
}
}

/* Custom Distinctive Dropdown (QComboBox) */
QComboBox {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #181B2B, stop:1 #141624);
    border: 1.5px solid #2B334D;
    border-radius: 8px;
    padding: 6px 14px;
    color: #F1F5F9;
    font-weight: 500;
    min-height: 24px;
}

QComboBox:hover {
    border-color: #00F2FE;
    background-color: #1C2033;
}

QComboBox:on, QComboBox:focus {
    border-color: #00F2FE;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
    border-left: 1px solid #283049;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
    background: #151827;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4.5px solid transparent;
    border-right: 4.5px solid transparent;
    border-top: 5.5px solid #00F2FE;
    width: 0px;
    height: 0px;
    margin-right: 2px;
}

QComboBox::down-arrow:hover {
    border-top: 5.5px solid #FFFFFF;
}

/* Custom Non-Native Dropdown Popup View */
QComboBox QAbstractItemView, QListView#modernComboView {
    background-color: #121422;
    border: 1.5px solid #00F2FE;
    border-radius: 10px;
    padding: 6px;
    color: #E2E8F0;
    selection-background-color: #00F2FE;
    selection-color: #0A0C14;
    outline: none;
}

QComboBox QAbstractItemView::item, QListView#modernComboView::item {
    height: 32px;
    padding: 4px 10px;
    border-radius: 6px;
    margin: 2px 0px;
    color: #E2E8F0;
}

QComboBox QAbstractItemView::item:hover, QListView#modernComboView::item:hover {
    background-color: #212942;
    color: #00F2FE;
}

QComboBox QAbstractItemView::item:selected, QListView#modernComboView::item:selected {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #4FACFE);
    color: #080A10;
    font-weight: bold;
}

/* Line Edits & Spin Boxes */
QLineEdit, QSpinBox, QDoubleSpinBox {
    background-color: #181B2B;
    border: 1.5px solid #2B334D;
    border-radius: 6px;
    padding: 6px 12px;
    color: #F1F5F9;
}

QLineEdit:hover, QSpinBox:hover {
    border-color: #00F2FE;
}

/* Sliders */
QSlider::groove:horizontal {
    border: none;
    height: 6px;
    background: #23283B;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #4FACFE);
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #00F2FE;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #00F2FE;
}

/* Checkbox and Radio Buttons */
QCheckBox, QRadioButton {
    background: transparent;
    background-color: transparent;
    spacing: 8px;
    color: #E2E8F0;
    font-weight: 500;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 1px solid #333C5E;
    border-radius: 4px;
    background-color: #181B2B;
}

QCheckBox::indicator:checked {
    background-color: #00F2FE;
    border-color: #00F2FE;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #10121C;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #282E47;
    min-height: 24px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #00F2FE;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Tables */
QTableWidget {
    background-color: #141724;
    border: 1px solid #23283B;
    border-radius: 8px;
    gridline-color: #1F2437;
    selection-background-color: #232A42;
    selection-color: #00F2FE;
}

QHeaderView::section {
    background-color: #181C2D;
    color: #94A3B8;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #2B324D;
    font-weight: bold;
}

/* Progress Bar */
QProgressBar {
    border: 1px solid #23283B;
    border-radius: 8px;
    background-color: #121420;
    text-align: center;
    color: #FFFFFF;
    font-weight: bold;
    height: 20px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #9B51E0);
    border-radius: 7px;
}

/* Clear Media Button */
QPushButton#btnClearMedia {
    background: rgba(239, 68, 68, 0.12);
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-radius: 11px;
    color: #F87171;
    font-size: 11px;
    font-weight: bold;
    padding: 0px;
}
QPushButton#btnClearMedia:hover {
    background: #EF4444;
    color: #FFFFFF;
    border-color: #EF4444;
}

/* Title Bar & Panel Updates / Guide Buttons */
QPushButton#titleBtnUpdates {
    background: rgba(0, 242, 254, 0.12);
    border: 1px solid rgba(0, 242, 254, 0.4);
    border-radius: 6px;
    color: #00F2FE;
    font-size: 11px;
    font-weight: 700;
    padding: 0 10px;
}
QPushButton#titleBtnUpdates:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #38BDF8);
    color: #0B0E17;
    border-color: #00F2FE;
}

QPushButton#panelBtnUpdates {
    background: rgba(0, 242, 254, 0.10);
    border: 1px solid rgba(0, 242, 254, 0.35);
    border-radius: 7px;
    color: #00F2FE;
    font-size: 11px;
    font-weight: 700;
    padding: 5px 12px;
}
QPushButton#panelBtnUpdates:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #38BDF8);
    color: #0B0E17;
    border-color: #00F2FE;
}

QPushButton#panelBtnGuide {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 7px;
    color: #E2E8F0;
    font-size: 11px;
    font-weight: 600;
    padding: 5px 12px;
}
QPushButton#panelBtnGuide:hover {
    background: rgba(255, 255, 255, 0.12);
    border-color: #00F2FE;
    color: #00F2FE;
}
"""


def get_theme_qss(font_family: str = "Segoe UI") -> str:
    """Return theme stylesheet dynamically customized with active font family."""
    return _THEME_TEMPLATE.replace("__FONT_FAMILY__", font_family)


DARK_THEME_QSS = get_theme_qss("Segoe UI")

