"""Windows-specific implementation of the DesktopAdapter interface.

Uses ``mss`` for fast screen capture, ``Pillow`` for image conversion, and
``PyAutoGUI`` for simulated mouse and keyboard input.

DPI & Coordinate Alignment:
    On Windows, ``mss`` and ``PyAutoGUI`` can disagree on coordinates when
    display scaling (e.g. 125% or 150%) is enabled unless the Python process is
    marked DPI-aware. ``WindowsDesktopAdapter.__init__`` enables Per-Monitor
    DPI awareness (with a system-DPI fallback) so both libraries operate in
    consistent physical pixel coordinates.

Windows-specific limitations:
- Captures and interacts with the **primary monitor** (``mss.monitors[1]``).
  Multi-monitor setups with negative coordinates or secondary displays are not
  targeted in this foundational implementation.
- ``pyautogui.write()`` only supports standard ASCII characters reliably;
  non-ASCII / Unicode characters may be skipped by PyAutoGUI on Windows.
- Elevated (Administrator) windows cannot be controlled by a non-elevated
  Python process due to Windows UIPI (User Interface Privilege Isolation).
"""

from __future__ import annotations

import ctypes

import mss
import pyautogui
from PIL import Image

from cua.platforms.base import (
    DesktopAdapter,
    DesktopAdapterError,
    EmergencyStopError,
    ScreenSize,
    ScrollDirection,
)

# Preserve PyAutoGUI's emergency fail-safe (moving mouse to top-left corner
# aborts the operation by raising pyautogui.FailSafeException).
pyautogui.FAILSAFE = True


def _enable_windows_dpi_awareness() -> None:
    """Enable DPI awareness on Windows so mss and PyAutoGUI share physical pixels."""
    try:
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class WindowsDesktopAdapter(DesktopAdapter):
    """Windows desktop interaction adapter built on mss, Pillow, and PyAutoGUI."""

    def __init__(self) -> None:
        _enable_windows_dpi_awareness()

    def capture_screen(self) -> Image.Image:
        """Capture the primary Windows monitor and return an RGB PIL Image."""
        try:
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                return Image.frombytes(
                    "RGB",
                    sct_img.size,
                    sct_img.bgra,
                    "raw",
                    "BGRX",
                )
        except Exception as exc:
            raise DesktopAdapterError(f"Failed to capture screen: {exc}") from exc

    def get_screen_size(self) -> ScreenSize:
        """Return the primary Windows monitor dimensions as ``(width, height)``."""
        try:
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                return int(monitor["width"]), int(monitor["height"])
        except Exception as exc:
            raise DesktopAdapterError(f"Failed to get screen size: {exc}") from exc

    def _validate_coordinates(self, x: int, y: int) -> None:
        """Ensure ``(x, y)`` are integers within the primary screen bounds."""
        if (
            not isinstance(x, int)
            or not isinstance(y, int)
            or isinstance(x, bool)
            or isinstance(y, bool)
        ):
            raise ValueError(f"Coordinates must be integers, got ({x!r}, {y!r}).")
        width, height = self.get_screen_size()
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(
                f"Coordinates ({x}, {y}) out of bounds (0..{width - 1}, 0..{height - 1})."
            )

    def click(self, x: int, y: int) -> None:
        """Perform a left mouse click at ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.click(x=x, y=y)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during click.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Click at ({x}, {y}) failed: {exc}") from exc

    def double_click(self, x: int, y: int) -> None:
        """Perform a left mouse double-click at ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.doubleClick(x=x, y=y)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during double_click.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Double-click at ({x}, {y}) failed: {exc}") from exc

    def move_mouse(self, x: int, y: int) -> None:
        """Move the mouse cursor to ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.moveTo(x=x, y=y)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during move_mouse.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Move mouse to ({x}, {y}) failed: {exc}") from exc

    def type_text(self, text: str) -> None:
        """Type ``text`` using simulated keyboard input."""
        if not isinstance(text, str) or not text:
            raise ValueError("Text to type must be a non-empty string.")
        try:
            pyautogui.write(text)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during type_text.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Typing text failed: {exc}") from exc

    def press_key(self, key: str) -> None:
        """Press and release a single keyboard key."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Key name must be a non-empty string.")
        try:
            pyautogui.press(key)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during press_key.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Pressing key {key!r} failed: {exc}") from exc

    def hotkey(self, *keys: str) -> None:
        """Execute a keyboard shortcut by pressing ``keys`` together."""
        if not keys or any(not isinstance(k, str) or not k.strip() for k in keys):
            raise ValueError("Hotkey requires at least one non-empty key name.")
        try:
            pyautogui.hotkey(*keys)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during hotkey.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Hotkey {keys!r} failed: {exc}") from exc

    def scroll(self, x: int, y: int, direction: ScrollDirection, amount: int) -> None:
        """Scroll vertically ``"up"`` or ``"down"`` at ``(x, y)`` by ``amount`` clicks."""
        self._validate_coordinates(x, y)
        if direction not in ("up", "down"):
            raise ValueError(f"Invalid scroll direction {direction!r}; expected 'up' or 'down'.")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError(f"Scroll amount must be a positive integer, got {amount!r}.")
        clicks = amount if direction == "up" else -amount
        try:
            pyautogui.scroll(clicks, x=x, y=y)
        except pyautogui.FailSafeException as exc:
            raise EmergencyStopError("Emergency fail-safe triggered during scroll.") from exc
        except Exception as exc:
            raise DesktopAdapterError(f"Scroll {direction} at ({x}, {y}) failed: {exc}") from exc
