"""Safe manual smoke-test script for WindowsDesktopAdapter.

Captures the primary screen and verifies screen dimensions before performing
any non-destructive cursor movement. Does not click, type, or modify state.
"""

from __future__ import annotations

from cua.platforms.windows.adapter import WindowsDesktopAdapter


def main() -> None:
    """Run a non-destructive smoke test of screen capture and mouse movement."""
    adapter = WindowsDesktopAdapter()

    width, height = adapter.get_screen_size()
    print(f"Screen size detected: {width}x{height}")
    assert width > 0 and height > 0, "Screen dimensions must be positive."

    screenshot = adapter.capture_screen()
    print(f"Captured screenshot: mode={screenshot.mode}, size={screenshot.size}")
    assert screenshot.size == (width, height), (
        f"Screenshot size {screenshot.size} does not match screen size {(width, height)}."
    )

    center_x, center_y = width // 2, height // 2
    print(f"Moving mouse safely to screen center ({center_x}, {center_y})...")
    adapter.move_mouse(center_x, center_y)
    print("Smoke test completed successfully.")


if __name__ == "__main__":
    main()
