"""Thin adapter around pygame_gui's UIManager."""

from __future__ import annotations

from typing import Any

import pygame
import pygame_gui


class GuiManager:
    """Creates, updates, and draws the pygame_gui interface."""

    def __init__(
        self,
        window_size: tuple[int, int],
        *,
        theme: dict[str, Any] | None = None,
    ) -> None:
        self._manager = pygame_gui.UIManager(window_size, theme_path=theme)

    @property
    def manager(self) -> pygame_gui.UIManager:
        """The wrapped pygame_gui manager, for adding UI elements."""

        return self._manager

    def process_event(self, event: pygame.event.Event) -> bool:
        return bool(self._manager.process_events(event))

    def update(self, delta_time: float) -> None:
        self._manager.update(delta_time)

    def draw(self, surface: pygame.Surface) -> None:
        self._manager.draw_ui(surface)

    def close(self) -> None:
        self._manager.clear_and_reset()
