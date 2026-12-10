"""Unit tests for DesktopAdapter and WindowsDesktopAdapter.

All screen capture, mouse, and keyboard operations are mocked so no real
GUI interactions occur during automated testing.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pyautogui
import pytest
from PIL import Image

from cua.platforms.base import (
    DesktopAdapter,
    DesktopAdapterError,
    EmergencyStopError,
)
from cua.platforms.windows.adapter import WindowsDesktopAdapter


def _make_fake_mss(width: int = 1920, height: int = 1080) -> MagicMock:
    """Create a mock mss context manager returning a synthetic primary monitor."""
    sct = MagicMock()
    sct.monitors = [
        {"left": 0, "top": 0, "width": width, "height": height},
        {"left": 0, "top": 0, "width": width, "height": height},
    ]
    sct.grab.return_value = SimpleNamespace(
        size=(width, height),
        bgra=b"\x00\x00\x00\xff" * (width * height),
    )
    cm = MagicMock()
    cm.__enter__.return_value = sct
    cm.__exit__.return_value = False
    return cm


class TestDesktopAdapterInterface:
    """Verify abstract-method enforcement on DesktopAdapter."""

    def test_cannot_instantiate_abstract_base(self) -> None:
        with pytest.raises(TypeError):
            DesktopAdapter()  # type: ignore[abstract]

    def test_incomplete_subclass_raises_type_error(self) -> None:
        class IncompleteAdapter(DesktopAdapter):
            def get_screen_size(self):
                return (800, 600)

        with pytest.raises(TypeError):
            IncompleteAdapter()  # type: ignore[abstract]

    def test_windows_adapter_implements_desktop_adapter(self) -> None:
        adapter = WindowsDesktopAdapter()
        assert isinstance(adapter, DesktopAdapter)


class TestWindowsDesktopAdapterScreen:
    """Verify screen capture and screen size reporting."""

    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_get_screen_size(self, mock_mss: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        assert adapter.get_screen_size() == (1920, 1080)

    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_capture_screen_returns_rgb_pil_image(self, mock_mss: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1280, 720)
        adapter = WindowsDesktopAdapter()
        img = adapter.capture_screen()
        assert isinstance(img, Image.Image)
        assert img.mode == "RGB"
        assert img.size == (1280, 720)

    @patch("cua.platforms.windows.adapter.mss.mss", side_effect=RuntimeError("display error"))
    def test_capture_screen_wraps_errors(self, _mock_mss: MagicMock) -> None:
        adapter = WindowsDesktopAdapter()
        with pytest.raises(DesktopAdapterError, match="Failed to capture screen"):
            adapter.capture_screen()


class TestWindowsDesktopAdapterMouse:
    """Verify mouse operations, coordinate validation, and fail-safe handling."""

    @patch("cua.platforms.windows.adapter.pyautogui.click")
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_click_valid_coordinates(self, mock_mss: MagicMock, mock_click: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        adapter.click(100, 200)
        mock_click.assert_called_once_with(x=100, y=200)

    @patch("cua.platforms.windows.adapter.pyautogui.doubleClick")
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_double_click_valid_coordinates(
        self, mock_mss: MagicMock, mock_double_click: MagicMock
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        adapter.double_click(300, 400)
        mock_double_click.assert_called_once_with(x=300, y=400)

    @patch("cua.platforms.windows.adapter.pyautogui.moveTo")
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_move_mouse_valid_coordinates(
        self, mock_mss: MagicMock, mock_move: MagicMock
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        adapter.move_mouse(500, 600)
        mock_move.assert_called_once_with(x=500, y=600)

    @pytest.mark.parametrize(
        "x,y",
        [
            (-1, 0),
            (0, -1),
            (1920, 100),
            (100, 1080),
            (True, 100),
            (10.5, 100),
        ],
    )
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_invalid_coordinates_raise_value_error(
        self, mock_mss: MagicMock, x: object, y: object
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError):
            adapter.click(x, y)  # type: ignore[arg-type]

    @patch(
        "cua.platforms.windows.adapter.pyautogui.click",
        side_effect=pyautogui.FailSafeException("corner triggered"),
    )
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_failsafe_raises_emergency_stop_error(
        self, mock_mss: MagicMock, _mock_click: MagicMock
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(EmergencyStopError, match="Emergency fail-safe"):
            adapter.click(10, 10)

    @patch("cua.platforms.windows.adapter.pyautogui.click", side_effect=RuntimeError("io error"))
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_mouse_error_wrapped_in_adapter_error(
        self, mock_mss: MagicMock, _mock_click: MagicMock
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(DesktopAdapterError, match="Click at"):
            adapter.click(10, 10)


class TestWindowsDesktopAdapterKeyboard:
    """Verify keyboard typing, key presses, and hotkeys."""

    @patch("cua.platforms.windows.adapter.pyautogui.write")
    def test_type_text(self, mock_write: MagicMock) -> None:
        adapter = WindowsDesktopAdapter()
        adapter.type_text("hello world")
        mock_write.assert_called_once_with("hello world")

    def test_type_empty_text_raises_value_error(self) -> None:
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError):
            adapter.type_text("")

    @patch("cua.platforms.windows.adapter.pyautogui.press")
    def test_press_key(self, mock_press: MagicMock) -> None:
        adapter = WindowsDesktopAdapter()
        adapter.press_key("enter")
        mock_press.assert_called_once_with("enter")

    def test_press_empty_key_raises_value_error(self) -> None:
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError):
            adapter.press_key("   ")

    @patch("cua.platforms.windows.adapter.pyautogui.hotkey")
    def test_hotkey(self, mock_hotkey: MagicMock) -> None:
        adapter = WindowsDesktopAdapter()
        adapter.hotkey("ctrl", "c")
        mock_hotkey.assert_called_once_with("ctrl", "c")

    def test_hotkey_empty_raises_value_error(self) -> None:
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError):
            adapter.hotkey()


class TestWindowsDesktopAdapterScroll:
    """Verify scroll coordinates, direction, and amount validation."""

    @patch("cua.platforms.windows.adapter.pyautogui.scroll")
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_scroll_up(self, mock_mss: MagicMock, mock_scroll: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        adapter.scroll(500, 500, "up", 5)
        mock_scroll.assert_called_once_with(5, x=500, y=500)

    @patch("cua.platforms.windows.adapter.pyautogui.scroll")
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_scroll_down(self, mock_mss: MagicMock, mock_scroll: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        adapter.scroll(500, 500, "down", 3)
        mock_scroll.assert_called_once_with(-3, x=500, y=500)

    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_scroll_invalid_coordinates_raises_value_error(self, mock_mss: MagicMock) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError):
            adapter.scroll(-10, 500, "up", 3)

    @pytest.mark.parametrize("direction", ["left", "right", "", "UP"])
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_invalid_scroll_direction_raises_value_error(
        self, mock_mss: MagicMock, direction: str
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError, match="Invalid scroll direction"):
            adapter.scroll(500, 500, direction, 3)  # type: ignore[arg-type]

    @pytest.mark.parametrize("amount", [0, -1, True, 1.5])
    @patch("cua.platforms.windows.adapter.mss.mss")
    def test_invalid_scroll_amount_raises_value_error(
        self, mock_mss: MagicMock, amount: object
    ) -> None:
        mock_mss.return_value = _make_fake_mss(1920, 1080)
        adapter = WindowsDesktopAdapter()
        with pytest.raises(ValueError, match="positive integer"):
            adapter.scroll(500, 500, "up", amount)  # type: ignore[arg-type]
