"""Small optional FPS readout drawn above every screen."""

from __future__ import annotations

import pygame

from .painter import HudPainter
from .theme import PALETTE
from .typography import Typography


class FpsOverlay:
    def __init__(self) -> None:
        self._typography = Typography()

    def draw(self, surface: pygame.Surface, ui_scale: float, fps: float) -> None:
        painter = HudPainter(surface, ui_scale, self._typography, PALETTE)
        width = round(surface.get_width() / ui_scale)
        color = PALETTE.text_muted
        text = f"{fps:3.0f} FPS"
        text_width, _ = painter.measure(text, 9, bold=True)
        painter.icon(
            "speed",
            11,
            color,
            (width - 20 - text_width, 7),
            "center",
        )
        painter.text(
            text,
            9,
            color,
            (width - 10, 1),
            "topright",
            bold=True,
        )
