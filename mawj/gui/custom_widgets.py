"""
Custom UI Widgets for Mawj (مَوْج)
Includes ModernComboBox with non-native, distinct glassmorphic dropdown styling.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QListView


class ModernComboBox(QComboBox):
    """
    A custom-designed ComboBox that overrides default operating system styling
    with a sleek, modern glassmorphic dropdown popup, custom item heights,
    hover highlights, and smooth borders.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Crucial for non-native custom dropdown rendering in Qt:
        list_view = QListView(self)
        list_view.setObjectName("modernComboView")
        self.setView(list_view)
        
        # Ensure focus policy looks clean
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def showPopup(self):
        """Enhance popup positioning and display."""
        super().showPopup()
        popup = self.view().window()
        if popup:
            popup.setWindowFlags(popup.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
            # Re-apply geometry to update cleanly
            popup.show()

