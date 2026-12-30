"""First-run main menu screen."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

from ..settings import LANGUAGE_CODES, LANGUAGE_LABELS
from .backdrop import build_coffee_backdrop
from .city_map import build_city_map_art
from .hidpi import DESIGN_HEIGHT, DESIGN_WIDTH, interface_scale, logical_size
from .painter import HudPainter
from .theme import PALETTE, Palette
from .tooltip import TooltipContent, draw_tooltip
from .typography import Typography


@dataclass(frozen=True, slots=True)
class StartAction:
    key: str
    label: str
    icon: str
    primary: bool
    callback: Callable[[], None] | None = None


class StartScreen:
    """Main menu with save-aware actions and a language shortcut."""

    def __init__(
        self,
        window_size: tuple[int, int],
        save_count: int = 0,
        language_code: str = "en",
        *,
        on_start_new_game: Callable[[], None] | None = None,
        on_continue: Callable[[], None] | None = None,
        on_load: Callable[[], None] | None = None,
        on_settings: Callable[[], None] | None = None,
        on_language: Callable[[], None] | None = None,
        on_quit: Callable[[], None] | None = None,
    ) -> None:
        self._window_size = window_size
        self._ui_scale = interface_scale(window_size)
        self._logical_width, self._logical_height = logical_size(window_size)
        self._vertical_offset = (self._logical_height - DESIGN_HEIGHT) // 2
        if self._ui_scale <= 0:
            raise ValueError("StartScreen requires a positive render scale.")
        if save_count < 0:
            raise ValueError("save_count must not be negative.")
        self._save_count = save_count
        self._language_code = language_code if language_code in LANGUAGE_CODES else "en"
        self._typography = Typography()
        self._palette: Palette = PALETTE
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._mouse_position: tuple[int, int] | None = None
        self._focus = "actions"
        self._focus_action = 0

        actions: list[StartAction] = []
        if save_count:
            actions.append(
                StartAction(
                    key="continue",
                    label="Continue Game",
                    icon="play",
                    primary=True,
                    callback=on_continue,
                )
            )
            actions.append(
                StartAction(
                    key="load",
                    label="Load Game",
                    icon="folder_open",
                    primary=False,
                    callback=on_load,
                )
            )
        else:
            actions.append(
                StartAction(
                    key="start",
                    label="Start Game",
                    icon="play",
                    primary=True,
                    callback=on_start_new_game,
                )
            )
        actions.append(
            StartAction(
                key="settings",
                label="Settings",
                icon="settings",
                primary=False,
                callback=on_settings,
            )
        )
        self._actions = tuple(actions)
        self._on_language = on_language
        self._on_quit = on_quit
        self._confirming_quit = False
        self._confirm_index = 0

        self._map_rect = pygame.Rect(694, 30, self._logical_width - 722, self._logical_height - 60)
        self._map_art = build_city_map_art(
            self._map_rect.size,
            self._ui_scale,
            self._typography,
            self._palette,
        )
        self._language_rect = pygame.Rect(76, 438 + self._vertical_offset, 62, 58)
        self._exit_rect = pygame.Rect(self._language_rect.x, self._language_rect.bottom + 10, 62, 58)
        self._modal_rect = pygame.Rect(0, 0, 464, 222)
        self._modal_rect.center = self._logical_width // 2, self._logical_height // 2
        self._cancel_rect = pygame.Rect(self._modal_rect.x + 28, self._modal_rect.bottom - 70, 198, 44)
        self._quit_rect = pygame.Rect(self._cancel_rect.right + 12, self._cancel_rect.y, 198, 44)
        self._action_rects = tuple(
            pygame.Rect(154, 438 + self._vertical_offset + index * 68, 372, 58)
            for index in range(len(self._actions))
        )

    @property
    def save_count(self) -> int:
        return self._save_count

    @property
    def language_code(self) -> str:
        return self._language_code

    def set_language(self, language_code: str) -> None:
        if language_code in LANGUAGE_CODES:
            self._language_code = language_code

    def process_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._mouse_position = event.pos
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self._mouse_position = event.pos
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_click()
            return
        if event.type in (pygame.WINDOWLEAVE, pygame.WINDOWFOCUSLOST):
            self._mouse_position = None
            return
        if event.type == pygame.KEYDOWN:
            self._handle_key(event.key)

    def update(self, delta_time: float) -> None:
        del delta_time

    def _mouse_logical(self) -> tuple[int, int] | None:
        if self._mouse_position is None:
            return None
        return (
            round(self._mouse_position[0] / self._ui_scale),
            round(self._mouse_position[1] / self._ui_scale),
        )

    def _handle_key(self, key: int) -> None:
        if self._confirming_quit:
            if key == pygame.K_ESCAPE:
                self._confirming_quit = False
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                self._confirm_index = 1 - self._confirm_index
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._confirming_quit = False
                if self._confirm_index == 1:
                    self._quit()
            return
        if key == pygame.K_ESCAPE:
            self._confirming_quit = True
            self._confirm_index = 0
            return
        if key == pygame.K_TAB:
            self._focus = {"actions": "language", "language": "exit", "exit": "actions"}[self._focus]
            return
        if key == pygame.K_LEFT and self._focus == "actions":
            self._focus = "language"
            return
        if key == pygame.K_RIGHT and self._focus in {"language", "exit"}:
            self._focus = "actions"
            return
        if key == pygame.K_DOWN and self._focus == "language":
            self._focus = "exit"
            return
        if key == pygame.K_UP and self._focus == "exit":
            self._focus = "language"
            return
        if key == pygame.K_DOWN and self._focus == "exit":
            self._focus = "actions"
            self._focus_action = 0
            return
        if key == pygame.K_UP:
            if self._focus == "language":
                self._focus = "actions"
                self._focus_action = len(self._actions) - 1
            else:
                self._focus_action = (self._focus_action - 1) % len(self._actions)
            return
        if key == pygame.K_DOWN:
            if self._focus == "language":
                self._focus = "actions"
                self._focus_action = 0
            else:
                self._focus_action = (self._focus_action + 1) % len(self._actions)
            return
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self._focus == "language":
                self._language_requested()
            elif self._focus == "exit":
                self._quit()
            else:
                self._run_action(self._actions[self._focus_action])

    def _handle_click(self) -> None:
        mouse = self._mouse_logical()
        if mouse is None:
            return
        if self._confirming_quit:
            if self._cancel_rect.collidepoint(mouse):
                self._confirming_quit = False
            elif self._quit_rect.collidepoint(mouse):
                self._confirming_quit = False
                self._quit()
            return
        if self._exit_rect.collidepoint(mouse):
            self._focus = "exit"
            self._quit()
            return
        if self._language_rect.inflate(4, 4).collidepoint(mouse):
            self._focus = "language"
            self._language_requested()
            return
        for index, rect in enumerate(self._action_rects):
            if rect.collidepoint(mouse):
                self._focus = "actions"
                self._focus_action = index
                self._run_action(self._actions[index])
                return

    def _run_action(self, action: StartAction) -> None:
        if action.callback is not None:
            action.callback()

    def _language_requested(self) -> None:
        if self._on_language is not None:
            self._on_language()

    def draw(self, surface: pygame.Surface) -> None:
        painter = HudPainter(
            surface,
            self._ui_scale,
            self._typography,
            self._palette,
        )
        palette = self._palette
        mouse = self._mouse_logical()
        surface.blit(self._backdrop, (0, 0))

        self._draw_map(painter)
        self._draw_heading(painter)
        self._draw_language_button(painter, mouse)
        self._draw_actions(painter, mouse)
        self._draw_exit_button(painter, mouse)
        if self._confirming_quit:
            self._draw_quit_confirmation(painter, mouse)
            return

        if mouse is not None and self._language_rect.inflate(4, 4).collidepoint(mouse):
            self._draw_language_tooltip(painter, mouse)

    def _draw_map(self, painter: HudPainter) -> None:
        palette = self._palette
        rect = self._map_rect
        painter.panel(
            rect,
            fill=palette.map_land,
            border=palette.map_road,
            radius=28,
            shadow=True,
            shadow_strength=0.4,
        )
        painter.blit_rounded(self._map_art, rect.topleft, 27)
        painter.draw_rect(rect, palette.map_road, width=1, radius=28)

    def _draw_heading(self, painter: HudPainter) -> None:
        palette = self._palette
        x = 76
        painter.text(
            "A LOCAL GOVERNANCE SIMULATION",
            9,
            palette.accent,
            (x, 88 + self._vertical_offset),
            bold=True,
        )
        title_size = 50
        title_top = 112 + self._vertical_offset
        _, line_height = painter.measure("Philippine", title_size, bold=True)
        painter.text(
            "Philippine",
            title_size,
            palette.text,
            (x, title_top),
            bold=True,
        )
        painter.text(
            "Governance Simulator",
            title_size,
            palette.text,
            (x, title_top + line_height + 2),
            bold=True,
        )
        subtitle_y = title_top + 2 * line_height + 18
        painter.text(
            "Budgets, services, and public trust - one decision at a time.",
            12,
            palette.text_secondary,
            (x, subtitle_y),
        )

    def _draw_language_button(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        rect = self._language_rect
        hovered = mouse is not None and rect.inflate(4, 4).collidepoint(mouse)
        focused = self._focus == "language"
        fill = palette.card_raised if hovered else palette.top_bar
        border = palette.accent if (hovered or focused) else palette.card_border
        painter.panel(
            rect,
            fill=fill,
            border=border,
            radius=16,
            border_width=2 if focused else 1,
        )
        painter.icon(
            "language",
            20,
            palette.accent,
            (rect.centerx, rect.y + 20),
            "center",
        )
        painter.text(
            LANGUAGE_CODES.get(self._language_code, "EN"),
            9,
            palette.text_secondary,
            (rect.centerx, rect.y + 42),
            "center",
            bold=True,
        )

    def _draw_actions(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        for index, (action, rect) in enumerate(zip(self._actions, self._action_rects)):
            self._draw_action_button(painter, action, rect, index, mouse)

    def _draw_action_button(
        self,
        painter: HudPainter,
        action: StartAction,
        rect: pygame.Rect,
        index: int,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        focused = self._focus == "actions" and self._focus_action == index
        if action.primary:
            fill = palette.selected_hover if hovered else palette.selected
            border = palette.accent if (hovered or focused) else palette.selected
            icon_color = palette.selected_text
            label_color = palette.selected_text
        else:
            fill = palette.card_raised if hovered else palette.top_bar
            border = palette.accent if (hovered or focused) else palette.card_border
            icon_color = palette.accent
            label_color = palette.text
        painter.panel(
            rect,
            fill=fill,
            border=border,
            radius=16,
            border_width=2 if focused else 1,
        )
        painter.icon(
            action.icon,
            22,
            icon_color,
            (rect.x + 26, rect.centery),
            "center",
        )
        painter.text(
            action.label,
            16,
            label_color,
            (rect.x + 54, rect.centery),
            "midleft",
            bold=True,
        )

    def _draw_language_tooltip(
        self,
        painter: HudPainter,
        mouse: tuple[int, int],
    ) -> None:
        label = LANGUAGE_LABELS.get(self._language_code, "English")
        draw_tooltip(
            painter,
            TooltipContent(
                title="Language",
                body=(f"{label}. Opens the Languages settings tab.",),
                icon="language",
            ),
            mouse,
            (self._logical_width, self._logical_height),
        )

    @property
    def confirming_quit(self) -> bool:
        return self._confirming_quit

    def _quit(self) -> None:
        if self._on_quit is not None:
            self._on_quit()

    def _draw_exit_button(self, painter, mouse):
        rect, palette = self._exit_rect, self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        focused = self._focus == "exit"
        painter.panel(rect, fill=palette.card_raised if hovered else palette.top_bar, border=palette.coral if hovered or focused else palette.card_border, radius=14, border_width=2 if focused else 1)
        painter.icon("exit", 20, palette.coral, (rect.centerx, rect.y + 20), "center")
        painter.text("Exit", 9, palette.text_secondary, (rect.centerx, rect.y + 42), "center", bold=True)

    def _draw_quit_confirmation(self, painter, mouse):
        palette, modal = self._palette, self._modal_rect
        painter.translucent_rect(pygame.Rect(0, 0, self._logical_width, self._logical_height), palette.selected, 160)
        painter.panel(modal, fill=palette.top_bar, border=palette.card_border, radius=22, shadow=True)
        painter.icon("exit", 24, palette.coral, (modal.x + 38, modal.y + 40), "center")
        painter.text("Exit game?", 23, palette.text, (modal.x + 64, modal.y + 24), bold=True)
        painter.text("Close the application and return to your desktop.", 11, palette.text_secondary, (modal.x + 28, modal.y + 78))
        for index, rect in enumerate((self._cancel_rect, self._quit_rect)):
            active = self._confirm_index == index or (mouse is not None and rect.collidepoint(mouse))
            fill = (palette.coral if index else palette.selected) if active else palette.card_soft
            painter.panel(rect, fill=fill, border=palette.coral if index else palette.card_border, radius=10)
            painter.text("Exit" if index else "Cancel", 12, palette.selected_text if active else palette.text, rect.center, "center", bold=True)
