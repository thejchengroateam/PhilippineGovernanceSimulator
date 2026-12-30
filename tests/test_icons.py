from __future__ import annotations

import pygame

from philippine_governance_simulator.ui.icons import ICON_FONT_PATH, ICON_GLYPHS
from philippine_governance_simulator.ui.theme import PALETTE
from philippine_governance_simulator.ui.typography import Typography


def test_icon_font_is_bundled() -> None:
    assert ICON_FONT_PATH.is_file()
    assert ICON_GLYPHS


def test_every_named_icon_renders() -> None:
    pygame.init()
    try:
        typography = Typography()

        for name in ICON_GLYPHS:
            image = typography.icon(name, 24, PALETTE.accent)
            assert image.get_width() > 0
            assert image.get_height() > 0
    finally:
        pygame.quit()
