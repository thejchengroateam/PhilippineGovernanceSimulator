"""High-DPI window sizing helpers.

The interface has a minimum 1280×720 logical design space and expands to
match the available aspect ratio. On Windows the
process declares per-monitor DPI awareness and the window is opened at physical
pixel resolution; the HUD and pygame_gui controls are then painted at a larger
scale. If the app stayed DPI-unaware, Windows would stretch the 1280×720 frame
itself, which is what produces the familiar blurry-window look.
"""

from __future__ import annotations

import ctypes
import os
import sys

DESIGN_WIDTH = 1280
DESIGN_HEIGHT = 720

# Leave room for the title bar and taskbar when fitting the window on screen.
_FIT_WIDTH = 0.95
_FIT_HEIGHT = 0.90
_MIN_SCALE = 0.5


def enable_native_high_dpi() -> None:
    """Ask SDL to make this process DPI-aware before pygame is initialized.

    Scaling is handled by the application, not by SDL: SDL's own DPI scaling
    would report a logical window size and make mouse coordinates disagree with
    our physical-pixel controls. The caller opens the window at
    ``logical size × DPI scale`` instead.
    """

    if sys.platform == "win32":
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
        os.environ.setdefault("SDL_WINDOWS_DPI_SCALING", "0")


def system_dpi_scale() -> float:
    """Return the Windows system DPI scale (e.g. 1.75 at 175%)."""

    if sys.platform != "win32":
        return 1.0

    try:
        dpi = int(ctypes.windll.user32.GetDpiForSystem())
    except (AttributeError, OSError):
        return 1.0
    return dpi / 96.0 if dpi > 0 else 1.0


def window_scale(
    *,
    video_driver: str,
    logical_size: tuple[int, int],
    desktop_size: tuple[int, int],
    preferred_scale: float,
) -> float:
    """Choose the HUD scale for a physical window.

    ``preferred_scale`` comes from the operating system. It is capped so the
    physical window still fits on the desktop. The dummy SDL driver used by
    tests always renders at 1×.
    """

    if video_driver == "dummy":
        return 1.0

    logical_width, logical_height = logical_size
    if logical_width <= 0 or logical_height <= 0:
        raise ValueError("logical window dimensions must be positive.")
    if preferred_scale <= 0:
        preferred_scale = 1.0

    fit_width = (desktop_size[0] * _FIT_WIDTH) / logical_width
    fit_height = (desktop_size[1] * _FIT_HEIGHT) / logical_height
    return max(_MIN_SCALE, min(preferred_scale, fit_width, fit_height))


def interface_scale(size: tuple[int, int]) -> float:
    """Uniform font/control scale that fits the minimum logical layout."""
    if min(size) <= 0:
        raise ValueError("Interface dimensions must be positive.")
    return min(size[0] / DESIGN_WIDTH, size[1] / DESIGN_HEIGHT)


def logical_size(size: tuple[int, int]) -> tuple[int, int]:
    """Grow the layout on the extra axis instead of stretching or letterboxing."""
    scale = interface_scale(size)
    return round(size[0] / scale), round(size[1] / scale)
