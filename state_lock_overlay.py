import sys
import ctypes
import os
import json

from winreg import (
    ConnectRegistry,
    HKEY_CURRENT_USER,
    OpenKey,
    QueryValueEx,
)

from PyQt6.QtWidgets import QApplication, QWidget, QMenu
from PyQt6.QtCore import Qt, QTimer, QPoint, QRectF
from PyQt6.QtGui import (
    QPainter,
    QColor,
    QBrush,
    QPen,
    QFont,
    QMouseEvent,
)

# ---------------------------------------------------------------------
# Windows virtual-key codes
# ---------------------------------------------------------------------
VK_CAPITAL = 0x14
VK_NUMLOCK = 0x90
VK_SCROLL = 0x91

# ---------------------------------------------------------------------
# Timer intervals (in milliseconds)
# ---------------------------------------------------------------------
KEY_TIMER_MS = 150
THEME_TIMER_MS = 5000
TOP_TIMER_MS = 50
HIDE_TIMER_MS = 3000


class StateLockOverlay(QWidget):
    """
    Floating overlay widget that displays the state of
    Caps Lock, Num Lock and Scroll Lock.
    """

    CONFIG_FILENAME = ".state_lock_settings.json"
    DEFAULT_REL_X = 0.759
    DEFAULT_REL_Y = 0.962

    WIDTH = 130
    HEIGHT = 40

    def __init__(self):
        super().__init__()

        # Path to config file inside user's Documents folder
        self.config_path = os.path.join(
            os.path.expanduser("~"),
            "Documents",
            self.CONFIG_FILENAME
        )

        # -----------------------------------------------------------------
        # Window configuration
        # -----------------------------------------------------------------
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowOpacity(0.9)

        self.resize(self.WIDTH, self.HEIGHT)

        # Dragging state
        self.dragging = False
        self.offset_pos = QPoint()
        self.origin_pos = QPoint()

        # Default persisted values
        self.rel_x = self.DEFAULT_REL_X
        self.rel_y = self.DEFAULT_REL_Y
        self.locked = False
        self.hide_timer_custom = HIDE_TIMER_MS

        # Load saved position and lock state (if available)
        self.load_settings()

        # -----------------------------------------------------------------
        # Visual configuration
        # -----------------------------------------------------------------
        self.accent_color = QColor("#0078D7")
        self.bg_color = QColor("#F3F3F3")
        self.text_off = QColor("#999999")

        self.indicators = [
            {"label": "C", "code": VK_CAPITAL, "x": 10},
            {"label": "N", "code": VK_NUMLOCK, "x": 50},
            {"label": "S", "code": VK_SCROLL,  "x": 90},
        ]

        self.update_cursor()

        # -----------------------------------------------------------------
        # Screen handling
        # -----------------------------------------------------------------
        self.primary_screen = QApplication.primaryScreen()
        self.primary_screen.geometryChanged.connect(
            self.on_resolution_change
        )
        self.update_position_from_relative()

        # -----------------------------------------------------------------
        # Timers
        # -----------------------------------------------------------------
        self.key_timer = QTimer(self)
        self.key_timer.timeout.connect(self.poll_keys_and_maybe_show)
        self.key_timer.start(KEY_TIMER_MS)

        self.theme_timer = QTimer(self)
        self.theme_timer.timeout.connect(self.apply_theme)
        self.theme_timer.start(THEME_TIMER_MS)

        self.top_timer = QTimer(self)
        self.top_timer.timeout.connect(self.raise_)
        self.top_timer.start(TOP_TIMER_MS)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(lambda: self.hide() if self.locked else None)
        self.hide_timer.start(self.hide_timer_custom)

        self.last_states = self.get_lock_states()

        self.apply_theme()

    # -----------------------------------------------------------------
    # Configuration handling (JSON)
    # -----------------------------------------------------------------

    def load_settings(self):
        """Load relative position and lock state from disk."""
        if not os.path.exists(self.config_path):
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.rel_x = data.get("rel_x", self.DEFAULT_REL_X)
                self.rel_y = data.get("rel_y", self.DEFAULT_REL_Y)
                self.locked = data.get("locked", False)
                self.hide_timer_custom = data.get("hide_timer_in_ms", HIDE_TIMER_MS)
        except Exception as e:
            print(f"Failed to load settings: {e}")

    def save_settings(self):
        """Persist relative position and lock state to disk."""
        data = {
            "rel_x": self.rel_x,
            "rel_y": self.rel_y,
            "locked": self.locked,
            "hide_timer_in_ms": self.hide_timer_custom,
        }

        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Failed to save settings: {e}")

    # -----------------------------------------------------------------
    # Positioning logic
    # -----------------------------------------------------------------

    def on_resolution_change(self, _geometry):
        """Recalculate absolute position when screen resolution changes."""
        self.update_position_from_relative()

    def update_position_from_relative(self):
        """Convert relative coordinates into absolute screen position."""
        screen_geo = self.primary_screen.geometry()

        target_x = int(screen_geo.width() * self.rel_x)
        target_y = int(screen_geo.height() * self.rel_y)

        max_x = screen_geo.width() - self.WIDTH
        max_y = screen_geo.height() - self.HEIGHT

        self.move(
            max(0, min(target_x, max_x)),
            max(0, min(target_y, max_y)),
        )

    # -----------------------------------------------------------------
    # Painting
    # -----------------------------------------------------------------

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont("Segoe UI Variable", 10, QFont.Weight.Bold))

        for item in self.indicators:
            is_active = (
                self.getStateKeyFromCode(item["code"]) & 1
            )

            fill_color = self.accent_color if is_active else self.bg_color
            text_color = QColor("white") if is_active else self.text_off

            rect = QRectF(item["x"], 8, 28, 24)

            painter.setPen(
                QPen(
                    fill_color if is_active else self.text_off,
                    2,
                )
            )
            painter.setBrush(QBrush(fill_color))
            painter.drawEllipse(rect)

            painter.setPen(text_color)
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter,
                item["label"],
            )

    # -----------------------------------------------------------------
    # Mouse events
    # -----------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and not self.locked:
            self.dragging = True
            self.offset_pos = event.position().toPoint()
            self.origin_pos = self.pos()

        elif event.button() == Qt.MouseButton.MiddleButton:
            self.toggle_lock()
            if self.locked:
                self.hide_timer.start(HIDE_TIMER_MS)

        elif event.button() == Qt.MouseButton.RightButton:
            self.save_settings()
            QApplication.quit()

    def mouseReleaseEvent(self, _event: QMouseEvent):
        if not self.dragging:
            return

        self.dragging = False
        screen_geo = self.primary_screen.geometry()

        self.rel_x = self.x() / screen_geo.width()
        self.rel_y = self.y() / screen_geo.height()

        self.save_settings()

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self.dragging or self.locked:
            return

        global_pos = event.globalPosition().toPoint()
        target_pos = global_pos - self.offset_pos

        # Axis lock when holding Shift
        if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier:
            if abs(target_pos.x() - self.origin_pos.x()) > abs(
                target_pos.y() - self.origin_pos.y()
            ):
                target_pos.setY(self.origin_pos.y())
            else:
                target_pos.setX(self.origin_pos.x())

        screen_geo = self.primary_screen.geometry()

        x = max(0, min(target_pos.x(), screen_geo.width() - self.WIDTH))
        y = max(0, min(target_pos.y(), screen_geo.height() - self.HEIGHT))

        self.move(x, y)

    # -----------------------------------------------------------------
    # Lock handling
    # -----------------------------------------------------------------

    def toggle_lock(self):
        """Toggle movement lock state."""
        self.locked = not self.locked
        self.update_cursor()
        self.save_settings()

    def update_cursor(self):
        self.setCursor(
            Qt.CursorShape.ArrowCursor
            if self.locked
            else Qt.CursorShape.SizeAllCursor
        )

    # -----------------------------------------------------------------
    # Windows theme detection
    # -----------------------------------------------------------------

    def get_windows_theme(self):
        """
        Detect Windows accent color and dark/light theme.
        Returns: (is_dark: bool, accent_color: str)
        """
        try:
            registry = ConnectRegistry(None, HKEY_CURRENT_USER)

            key_dwm = OpenKey(
                registry,
                r"Software\Microsoft\Windows\DWM"
            )
            color_value = QueryValueEx(
                key_dwm,
                "ColorizationColor"
            )[0]
            accent = f"#{hex(color_value)[4:10]}"

            key_theme = OpenKey(
                registry,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            )
            is_dark = QueryValueEx(
                key_theme,
                "AppsUseLightTheme"
            )[0] == 0

            return is_dark, accent if len(accent) == 7 else "#0078D7"

        except Exception:
            return True, "#0078D7"

    def apply_theme(self):
        """Apply current Windows theme colors."""
        is_dark, accent = self.get_windows_theme()

        self.accent_color = QColor(accent)
        self.bg_color = QColor("#1A1A1A") if is_dark else QColor("#F3F3F3")
        self.text_off = QColor("#666666") if is_dark else QColor("#999999")

        self.update()
        
    # ---------------------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------------------
    
    def getStateKeyFromCode(self, code):
        return ctypes.windll.user32.GetKeyState(code)
    
    def get_lock_states(self) -> dict:
        return {
            VK_CAPITAL: bool(self.getStateKeyFromCode(VK_CAPITAL) & 1),
            VK_NUMLOCK: bool(self.getStateKeyFromCode(VK_NUMLOCK) & 1),
            VK_SCROLL:  bool(self.getStateKeyFromCode(VK_SCROLL) & 1),
        }

    def poll_keys_and_maybe_show(self):
        current = self.get_lock_states()

        changed = any(current[k] != self.last_states.get(k) for k in current.keys())

        if changed:
            self.last_states = current

            self.update()

            if not self.isVisible():
                self.show()
            self.raise_()
            self.activateWindow()

            self.hide_timer.start(HIDE_TIMER_MS)
        else:
            self.update()
            pass


# ---------------------------------------------------------------------
# Application entry point
# ---------------------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = StateLockOverlay()
    overlay.show()
    sys.exit(app.exec())