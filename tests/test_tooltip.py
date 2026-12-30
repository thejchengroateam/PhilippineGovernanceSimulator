from __future__ import annotations

import pygame

from philippine_governance_simulator.ui import PALETTE
from philippine_governance_simulator.ui.painter import HudPainter
from philippine_governance_simulator.ui.tooltip import TooltipContent, draw_tooltip
from philippine_governance_simulator.ui.typography import Typography


def test_tooltip_draws_inside_the_window() -> None:
    pygame.init()
    try:
        screen = pygame.display.set_mode((640, 480))
        screen.fill((255, 255, 255))
        painter = HudPainter(screen, 1.0, Typography(), PALETTE)
        draw_tooltip(
            painter,
            TooltipContent(
                title="Settings",
                body=("The settings screen will open from here later.",),
                icon="settings",
            ),
            (120, 100),
            (640, 480),
        )

        assert any(
            tuple(screen.get_at((x, y)))[:3] == PALETTE.tooltip_bg
            for x in range(120, 500)
            for y in range(100, 260)
        )
    finally:
        pygame.quit()


def test_tooltip_is_clamped_near_the_screen_edge() -> None:
    pygame.init()
    try:
        screen = pygame.display.set_mode((640, 480))
        screen.fill((255, 255, 255))
        painter = HudPainter(screen, 1.0, Typography(), PALETTE)
        draw_tooltip(
            painter,
            TooltipContent(title="Edge", body=("A tooltip near the edge.",)),
            (638, 478),
            (640, 480),
        )

        assert any(
            tuple(screen.get_at((x, y)))[:3] == PALETTE.tooltip_bg
            for x in range(320, 640)
            for y in range(300, 480)
        )
    finally:
        pygame.quit()
