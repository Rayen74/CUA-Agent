"""Windows-specific implementation of the DesktopAdapter interface.

Uses ``mss`` for fast screen capture, ``Pillow`` for image conversion, and
``PyAutoGUI`` for simulated mouse and keyboard input.

Windows-specific limitations:
- Captures and interacts with the **primary monitor** (``mss.monitors[1]``).
  Multi-monitor setups with negative coordinates or secondary displays are not
  targeted in this foundational implementation.
- ``pyautogui.write()`` only supports standard ASCII characters reliably;
  non-ASCII / Unicode characters may be skipped by PyAutoGUI on Windows.
- High-DPI scaling: if the Python process is not DPI-aware, Windows may report
  scaled logical coordinates rather than physical pixels.
- Elevated (Administrator) windows cannot be controlled by a non-elevated
  Python process due to Windows UIPI (User Interface Privilege Isolation).
"""

from __future__ import annotations

import mss
import pyautogui
from PIL import Image

from cua.platforms.base import (
    DesktopAdapter,
    DesktopAdapterError,
    ScreenSize,
    ScrollDirection,
)

# Preserve PyAutoGUI's emergency fail-safe (moving mouse to top-left corner
# aborts the operation by raising pyautogui.FailSafeException).
pyautogui.FAILSAFE = True


class WindowsDesktopAdapter(DesktopAdapter):
    """Windows desktop interaction adapter built on mss, Pillow, and PyAutoGUI."""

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
        if not isinstance(x, int) or not isinstance(y, int) or isinstance(x, bool) or isinstance(y, bool):
            raise ValueError(f"Coordinates must be integers, got ({x!r}, {y!r}).")
        width, height = self.get_screen_size()
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(
                f"Coordinates ({x}, {y}) are out of screen bounds (0..{width - 1}, 0..{height - 1})."
            )

    def click(self, x: int, y: int) -> None:
        """Perform a left mouse click at ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.click(x=x, y=y)
        except Exception as exc:
            raise DesktopAdapterError(f"Click at ({x}, {y}) failed: {exc}") from exc

    def double_click(self, x: int, y: int) -> None:
        """Perform a left mouse double-click at ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.doubleClick(x=x, y=y)
        except Exception as exc:
            raise DesktopAdapterError(f"Double-click at ({x}, {y}) failed: {exc}") from exc

    def move_mouse(self, x: int, y: int) -> None:
        """Move the mouse cursor to ``(x, y)``."""
        self._validate_coordinates(x, y)
        try:
            pyautogui.moveTo(x=x, y=y)
        except Exception as exc:
            raise DesktopAdapterError(f"Move mouse to ({x}, {y}) failed: {exc}") from exc

    def type_text(self, text: str) -> None:
        """Type ``text`` using simulated keyboard input."""
        if not isinstance(text, str) or not text:
            raise ValueError("Text to type must be a non-empty string.")
        try:
            pyautogui.write(text)
        except Exception as exc:
            raise DesktopAdapterError(f"Typing text failed: {exc}") from exc

    def press_key(self, key: str) -> None:
        """Press and release a single keyboard key."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Key name must be a non-empty string.")
        try:
            pyautogui.press(key)
        except Exception as exc:
            raise DesktopAdapterError(f"Pressing key {key!r} failed: {exc}") from exc

    def hotkey(self, *keys: str) -> None:
        """Execute a keyboard shortcut by pressing ``keys`` together."""
        if not keys or any(not isinstance(k, str) or not k.strip() for k in keys):
            raise ValueError("Hotkey requires at least one non-empty key name.")
        try:
            pyautogui.hotkey(*keys)
        except Exception as exc:
            raise DesktopAdapterError(f"Hotkey {keys!r} failed: {exc}") from exc

    def scroll(self, direction: ScrollDirection, amount: int) -> None:
        """Scroll vertically ``"up"`` or ``"down"`` by ``amount`` clicks."""
        if direction not in ("up", "down"):
            raise ValueError(f"Invalid scroll direction {direction!r}; expected 'up' or 'down'.")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError(f"Scroll amount must be a positive integer, got {amount!r}.")
        clicks = amount if direction == "up" else -amount
        try:
            pyautogui.scroll(clicks)
        except Exception as exc:
            raise DesktopAdapterError(f"Scroll {direction} by {amount} failed: {exc}") from exc
