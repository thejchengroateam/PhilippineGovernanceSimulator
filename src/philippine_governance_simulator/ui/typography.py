"""Font loading and cached text rendering for the custom HUD."""

from __future__ import annotations

from pathlib import Path

import pygame
import pygame_gui

from .icons import ICON_FONT_PATH, ICON_GLYPHS
from .theme import RGB


class Typography:
    """Loads the Noto Sans fonts bundled with pygame_gui and caches renders."""

    _FONT_FILES = {
        (False, False): "NotoSans-Regular.ttf",
        (True, False): "NotoSans-Bold.ttf",
        (False, True): "NotoSans-Italic.ttf",
        (True, True): "NotoSans-BoldItalic.ttf",
    }

    def __init__(self) -> None:
        self._font_dir = Path(pygame_gui.__file__).resolve().parent / "data"
        self._fonts: dict[tuple[int, bool, bool], pygame.font.Font] = {}
        self._cache: dict[tuple[str, int, RGB, bool, bool], pygame.Surface] = {}
        self._icon_fonts: dict[int, pygame.font.Font] = {}
        self._icon_cache: dict[tuple[str, int, RGB], pygame.Surface] = {}

    def font(self, size: int, *, bold: bool = False, italic: bool = False) -> pygame.font.Font:
        key = (size, bold, italic)
        font = self._fonts.get(key)
        if font is None:
            path = self._font_dir / self._FONT_FILES[(bold, italic)]
            font = pygame.font.Font(str(path), size)
            self._fonts[key] = font
        return font

    def render(
        self,
        text: str,
        size: int,
        color: RGB,
        *,
        bold: bool = False,
        italic: bool = False,
        cache: bool = True,
    ) -> pygame.Surface:
        key = (text, size, color, bold, italic)
        if cache:
            cached = self._cache.get(key)
            if cached is not None:
                return cached

        image = self.font(size, bold=bold, italic=italic).render(text, True, color)
        if cache:
            self._cache[key] = image
        return image

    def measure(
        self,
        text: str,
        size: int,
        *,
        bold: bool = False,
        italic: bool = False,
    ) -> tuple[int, int]:
        return self.font(size, bold=bold, italic=italic).size(text)

    def icon(
        self,
        name: str,
        size: int,
        color: RGB,
        *,
        cache: bool = True,
    ) -> pygame.Surface:
        """Render an outlined icon from the bundled Material icon font."""

        key = (name, size, color)
        if cache:
            cached = self._icon_cache.get(key)
            if cached is not None:
                return cached

        font = self._icon_fonts.get(size)
        if font is None:
            font = pygame.font.Font(str(ICON_FONT_PATH), size)
            self._icon_fonts[size] = font
        image = font.render(ICON_GLYPHS[name], True, color)
        if cache:
            self._icon_cache[key] = image
        return image

    def ellipsize(
        self,
        text: str,
        size: int,
        max_width: int,
        *,
        bold: bool = False,
        italic: bool = False,
    ) -> str:
        """Shorten text with an ellipsis until it fits ``max_width``."""

        if self.measure(text, size, bold=bold, italic=italic)[0] <= max_width:
            return text

        ellipsis = "…"
        shortened = text
        while shortened and self.measure(
            shortened + ellipsis, size, bold=bold, italic=italic
        )[0] > max_width:
            shortened = shortened[:-1]
        return shortened.rstrip() + ellipsis
