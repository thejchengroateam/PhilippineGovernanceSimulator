"""Shared warm backdrop for full screens."""

from __future__ import annotations

import pygame

from .drawing import draw_alpha_circle, make_vertical_gradient
from .theme import Palette


def build_coffee_backdrop(size: tuple[int, int], palette: Palette) -> pygame.Surface:
    """Return the cream-to-latte gradient with two soft glows."""

    width, height = size
    backdrop = make_vertical_gradient(
        width,
        height,
        palette.app_bg_top,
        palette.app_bg_bottom,
    )
    draw_alpha_circle(
        backdrop,
        (round(width * 0.10), round(height * 0.02)),
        round(width * 0.33),
        palette.glow_light,
        120,
    )
    draw_alpha_circle(
        backdrop,
        (round(width * 0.93), round(height * 0.96)),
        round(width * 0.26),
        palette.glow_warm,
        32,
    )
    return backdrop
