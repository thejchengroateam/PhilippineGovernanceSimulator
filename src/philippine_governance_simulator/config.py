"""Application-wide configuration."""

from __future__ import annotations

from dataclasses import dataclass

from . import BUILD_LABEL

APP_TITLE = f"Philippine Governance Simulator - {BUILD_LABEL}"
DEFAULT_WINDOW_WIDTH = 1280
DEFAULT_WINDOW_HEIGHT = 720
DEFAULT_CLEAR_COLOR = (0, 0, 0)


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Immutable startup settings for the game window."""

    title: str = APP_TITLE
    width: int = DEFAULT_WINDOW_WIDTH
    height: int = DEFAULT_WINDOW_HEIGHT
    clear_color: tuple[int, int, int] = DEFAULT_CLEAR_COLOR

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("title must not be blank")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("window dimensions must be positive")
        if len(self.clear_color) != 3 or any(
            isinstance(channel, bool) or not isinstance(channel, int) or not 0 <= channel <= 255
            for channel in self.clear_color
        ):
            raise ValueError("clear_color must contain three integers between 0 and 255")
