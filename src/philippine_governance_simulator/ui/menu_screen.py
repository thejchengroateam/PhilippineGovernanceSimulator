"""GTA-style pause / settings menu screen.

The menu is a separate screen from the home HUD. A dark espresso rail carries
the Game, Display, and Controls sections; the cream panel on the right contains
real settings rows. Rows are driven by both mouse and keyboard:

- Up/Down selects a row.
- Left/Right adjusts toggles and choices.
- Enter/Space activates the focused row.
- Tab/Shift+Tab switches sections.
- Escape closes the menu, cancels key capture, or dismisses a confirmation.

Settings are persisted through callbacks supplied by the game entry point.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Literal

import pygame

from .backdrop import build_coffee_backdrop
from .drawing import mix_color
from .hidpi import DESIGN_HEIGHT, DESIGN_WIDTH, interface_scale, logical_size
from .painter import HudPainter
from ..settings import (
    FPS_OPTIONS,
    WINDOW_SIZE_OPTIONS,
    LANGUAGE_LABELS,
    LANGUAGE_OPTIONS,
    GameSettings,
    is_bindable_menu_key,
    menu_key_label,
)
from .theme import PALETTE, Palette
from .typography import Typography

LOGGER = logging.getLogger(__name__)

RowKind = Literal["toggle", "choice", "keybind", "action"]

MARGIN = 28
RAIL_WIDTH = 310
PANEL_GAP = 24
PANEL_X = MARGIN + RAIL_WIDTH + PANEL_GAP
PANEL_WIDTH = DESIGN_WIDTH - PANEL_X - MARGIN
PANEL_HEIGHT = DESIGN_HEIGHT - 2 * MARGIN
CONTENT_X = PANEL_X + 36
CONTENT_WIDTH = PANEL_WIDTH - 72
ROWS_TOP = 178
ROW_HEIGHT = 104
ROW_GAP = 14
TAB_HEIGHT = 64
TAB_GAP = 8
TABS_TOP = MARGIN + 206
BACK_BUTTON_SIZE = 42


@dataclass(frozen=True, slots=True)
class MenuRow:
    key: str
    label: str
    description: str
    icon: str
    kind: RowKind
    choice_values: tuple[str | int, ...] = ()
    choice_labels: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class MenuTab:
    key: str
    title: str
    subtitle: str
    icon: str
    rows: tuple[MenuRow, ...]


MENU_TABS: tuple[MenuTab, ...] = (
    MenuTab(
        key="game",
        title="Game",
        subtitle="Pause behaviour and application actions.",
        icon="tune",
        rows=(
            MenuRow(
                key="pause_on_focus_loss",
                label="Pause when the window loses focus",
                description="Open this menu automatically when you switch away from the game.",
                icon="pause",
                kind="toggle",
            ),
            MenuRow(
                key="confirm_quit",
                label="Confirm before quitting",
                description="Ask before using Quit to desktop in the Game tab.",
                icon="fact_check",
                kind="toggle",
            ),
            MenuRow(
                key="save", label="Save game",
                description="Save the current session now. Automatic saving stays active.",
                icon="save", kind="action",
            ),
            MenuRow(
                key="save_manager", label="Save Manager",
                description="Load, rename, import, export, or delete local saves.",
                icon="folder_open", kind="action",
            ),
            MenuRow(
                key="main_menu", label="Return to main menu",
                description="Leave the dashboard and return to the start screen.",
                icon="home", kind="action",
            ),
            MenuRow(
                key="quit",
                label="Quit to desktop",
                description="Close the application and return to your desktop.",
                icon="exit",
                kind="action",
            ),
        ),
    ),
    MenuTab(
        key="display",
        title="Display",
        subtitle="Window size, fullscreen, and performance readouts.",
        icon="display",
        rows=(
            MenuRow(
                key="fps_limit",
                label="Frame rate limit",
                description="Cap the frame rate to reduce heat and power use.",
                icon="speed",
                kind="choice",
                choice_values=FPS_OPTIONS,
                choice_labels=("30 FPS", "60 FPS", "90 FPS", "120 FPS", "144 FPS", "Uncapped"),
            ),
            MenuRow(
                key="show_fps",
                label="Show FPS counter",
                description="Show a small live frame-rate readout above the interface.",
                icon="visibility",
                kind="toggle",
            ),
            MenuRow(
                key="window_size", label="Window size",
                description="Choose a resolution or Desktop fit for your monitor’s shape.",
                icon="display", kind="choice", choice_values=WINDOW_SIZE_OPTIONS,
                choice_labels=("Auto (DPI)", *WINDOW_SIZE_OPTIONS[1:-1], "Desktop fit"),
            ),
            MenuRow(
                key="fullscreen", label="Fullscreen",
                description="Fill the desktop; turn off to return to the selected window size.",
                icon="display", kind="toggle",
            ),
        ),
    ),
    MenuTab(
        key="controls",
        title="Controls",
        subtitle="Menu shortcuts and the open-menu key.",
        icon="keyboard",
        rows=(
            MenuRow(
                key="menu_key",
                label="Open menu key",
                description="Press Enter, then a letter, Tab, or function key. Escape cancels.",
                icon="keyboard",
                kind="keybind",
            ),
            MenuRow(
                key="reset_menu_key",
                label="Reset menu key",
                description="Restore the open-menu key to Escape.",
                icon="reset",
                kind="action",
            ),
        ),
    ),
    MenuTab(
        key="languages",
        title="Languages",
        subtitle="Preferred language for the interface.",
        icon="language",
        rows=(
            MenuRow(
                key="language",
                label="Interface language",
                description="Preference for future language packs. Text is still English in this preview.",
                icon="language",
                kind="choice",
                choice_values=LANGUAGE_OPTIONS,
                choice_labels=tuple(LANGUAGE_LABELS[code] for code in LANGUAGE_OPTIONS),
            ),
        ),
    ),
)


def _action_label(row_key: str) -> str:
    return {"quit": "Quit", "save": "Save", "save_manager": "Open", "main_menu": "Return"}.get(row_key, "Reset")


class MenuScreen:
    """Owns the pause/settings screen state and its rendering."""

    def __init__(
        self,
        window_size: tuple[int, int],
        settings: GameSettings,
        *,
        on_settings_changed: Callable[[GameSettings], None] | None = None,
        on_close: Callable[[], None] | None = None,
        on_quit: Callable[[], None] | None = None,
        on_game_action: Callable[[str], None] | None = None,
        include_game_tab: bool = True,
        initial_tab: str = "game",
        paused: bool | None = None,
    ) -> None:
        self._paused = include_game_tab if paused is None else paused
        self._window_size = window_size
        self._ui_scale = interface_scale(window_size)
        if self._ui_scale <= 0:
            raise ValueError("MenuScreen requires a positive render scale.")
        self._settings = settings
        self._on_settings_changed = on_settings_changed
        self._on_close = on_close
        self._on_quit = on_quit
        self._on_game_action = on_game_action
        self._notice: str | None = None

        self._typography = Typography()
        self._palette: Palette = PALETTE
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._tabs = tuple(
            replace(tab, rows=tuple(row for row in tab.rows if row.key == "save_manager"))
            if tab.key == "game" and not include_game_tab else tab
            for tab in MENU_TABS
            if include_game_tab or tab.key != "game" or on_game_action is not None
        )
        tab_keys = [tab.key for tab in self._tabs]
        self._tab_index = tab_keys.index(initial_tab) if initial_tab in tab_keys else 0
        self._row_index = 0
        self._capturing_key = False
        self._confirming_quit = False
        self._confirm_index = 0
        self._exit_focused = False
        self._mouse_position: tuple[int, int] | None = None

        self._layout(window_size)

    def _layout(self, window_size: tuple[int, int]) -> None:
        self._window_size = window_size
        self._ui_scale = interface_scale(window_size)
        self._logical_width, self._logical_height = logical_size(window_size)
        self._panel_width = self._logical_width - PANEL_X - MARGIN
        self._panel_height = self._logical_height - 2 * MARGIN
        self._content_width = self._panel_width - 72
        self._rail_rect = pygame.Rect(MARGIN, MARGIN, RAIL_WIDTH, self._panel_height)
        self._panel_rect = pygame.Rect(PANEL_X, MARGIN, self._panel_width, self._panel_height)
        self._back_button_rect = pygame.Rect(
            self._rail_rect.x + 24,
            self._rail_rect.y + 24,
            BACK_BUTTON_SIZE,
            BACK_BUTTON_SIZE,
        )
        self._exit_rect = pygame.Rect(self._rail_rect.x + 24, TABS_TOP + len(self._tabs) * (TAB_HEIGHT + TAB_GAP) - TAB_GAP + 16, self._rail_rect.width - 48, 44)
        self._modal_rect = pygame.Rect(0, 0, 464, 244)
        self._modal_rect.center = self._logical_width // 2, self._logical_height // 2
        self._modal_cancel_rect = pygame.Rect(
            self._modal_rect.right - 28 - 176 - 12 - 176,
            self._modal_rect.bottom - 28 - 44,
            176,
            44,
        )
        self._modal_quit_rect = pygame.Rect(
            self._modal_rect.right - 28 - 176,
            self._modal_rect.bottom - 28 - 44,
            176,
            44,
        )

    @property
    def settings(self) -> GameSettings:
        return self._settings

    @property
    def active_tab(self) -> MenuTab:
        return self._tabs[self._tab_index]

    @property
    def capturing_key(self) -> bool:
        return self._capturing_key

    @property
    def confirming_quit(self) -> bool:
        return self._confirming_quit

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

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
            self._handle_key(event)

    def update(self, delta_time: float) -> None:
        del delta_time

    def _mouse_logical(self) -> tuple[int, int] | None:
        if self._mouse_position is None:
            return None
        return (
            round(self._mouse_position[0] / self._ui_scale),
            round(self._mouse_position[1] / self._ui_scale),
        )

    def _tab_rects(self) -> list[pygame.Rect]:
        rects = []
        for index in range(len(self._tabs)):
            rects.append(
                pygame.Rect(
                    self._rail_rect.x + 20,
                    TABS_TOP + index * (TAB_HEIGHT + TAB_GAP),
                    self._rail_rect.width - 40,
                    TAB_HEIGHT,
                )
            )
        return rects

    def _row_rects(self) -> list[pygame.Rect]:
        rows = self.active_tab.rows
        available = self._panel_rect.bottom - 102 - ROWS_TOP
        height = min(ROW_HEIGHT, (available - ROW_GAP * (len(rows) - 1)) // len(rows))
        return [
            pygame.Rect(
                CONTENT_X,
                ROWS_TOP + index * (height + ROW_GAP),
                self._content_width,
                height,
            )
            for index in range(len(rows))
        ]

    def _choice_rects(
        self, row_rect: pygame.Rect
    ) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
        group_width = 186
        left = row_rect.right - 24 - group_width
        return (
            pygame.Rect(left, row_rect.centery - 22, 38, 44),
            pygame.Rect(left + 38, row_rect.centery - 22, group_width - 76, 44),
            pygame.Rect(row_rect.right - 24 - 38, row_rect.centery - 22, 38, 44),
        )

    def _handle_key(self, event: pygame.event.Event) -> None:
        key = event.key

        if self._confirming_quit:
            if key == pygame.K_ESCAPE:
                self._confirming_quit = False
            elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                self._confirm_index = 1 - self._confirm_index
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate_confirm()
            return

        if self._capturing_key:
            if key == pygame.K_ESCAPE:
                self._capturing_key = False
            elif is_bindable_menu_key(key):
                self._capturing_key = False
                self._update_settings(replace(self._settings, menu_key=key))
            return

        if key == pygame.K_ESCAPE:
            self._close()
            return
        if key == pygame.K_TAB:
            self._cycle_tab(-1 if event.mod & pygame.KMOD_SHIFT else 1)
            return
        if self._exit_focused:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._quit_now()
            return
        if key == pygame.K_UP:
            self._move_row(-1)
        elif key == pygame.K_DOWN:
            self._move_row(1)
        elif key == pygame.K_LEFT:
            self._adjust_row(-1)
        elif key == pygame.K_RIGHT:
            self._adjust_row(1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._activate_row()

    def _handle_click(self) -> None:
        mouse = self._mouse_logical()
        if mouse is None:
            return

        if self._confirming_quit:
            if self._modal_cancel_rect.collidepoint(mouse):
                self._confirming_quit = False
            elif self._modal_quit_rect.collidepoint(mouse):
                self._confirming_quit = False
                self._quit_now()
            elif not self._modal_rect.collidepoint(mouse):
                self._confirming_quit = False
            return

        if self._back_button_rect.inflate(8, 8).collidepoint(mouse):
            self._close()
            return

        if self._exit_rect.collidepoint(mouse):
            self._exit_focused = True
            self._capturing_key = False
            self._quit_now()
            return
        for index, rect in enumerate(self._tab_rects()):
            if rect.collidepoint(mouse):
                self._select_tab(index)
                return

        rows = self.active_tab.rows
        for index, rect in enumerate(self._row_rects()):
            if not rect.collidepoint(mouse):
                continue

            if self._capturing_key:
                self._capturing_key = False

            self._exit_focused = False
            self._row_index = index
            row = rows[index]
            if row.kind == "choice":
                left, _, right = self._choice_rects(rect)
                if left.collidepoint(mouse):
                    self._adjust_choice(row, -1)
                    return
                if right.collidepoint(mouse):
                    self._adjust_choice(row, 1)
                    return
            self._activate_row()
            return

        if self._capturing_key:
            self._capturing_key = False

    # ------------------------------------------------------------------
    # Actions and state changes
    # ------------------------------------------------------------------

    def _close(self) -> None:
        if self._on_close is not None:
            self._on_close()

    def _update_settings(self, settings: GameSettings) -> None:
        if settings == self._settings:
            return
        self._settings = settings
        if self._on_settings_changed is not None:
            self._on_settings_changed(settings)

    def _select_tab(self, index: int) -> None:
        self._exit_focused = False
        self._tab_index = index % len(self._tabs)
        self._row_index = 0
        self._capturing_key = False

    def _cycle_tab(self, step: int) -> None:
        if self._exit_focused:
            self._select_tab(0 if step > 0 else len(self._tabs) - 1)
        elif (self._tab_index == len(self._tabs) - 1 and step > 0) or (self._tab_index == 0 and step < 0):
            self._exit_focused = True
        else:
            self._select_tab(self._tab_index + step)

    def _move_row(self, step: int) -> None:
        count = len(self.active_tab.rows)
        if count:
            self._row_index = (self._row_index + step) % count

    def _activate_row(self) -> None:
        rows = self.active_tab.rows
        if not rows:
            return
        row = rows[self._row_index]
        if row.kind == "toggle":
            self._toggle(row)
        elif row.kind == "choice":
            self._adjust_choice(row, 1)
        elif row.kind == "keybind":
            self._capturing_key = True
        elif row.kind == "action":
            self._run_action(row.key)

    def _adjust_row(self, direction: int) -> None:
        rows = self.active_tab.rows
        if not rows:
            return
        row = rows[self._row_index]
        if row.kind == "toggle":
            target = direction > 0
            if getattr(self._settings, row.key) != target:
                self._update_settings(replace(self._settings, **{row.key: target}))
        elif row.kind == "choice":
            self._adjust_choice(row, direction)

    def _toggle(self, row: MenuRow) -> None:
        current = bool(getattr(self._settings, row.key))
        self._update_settings(replace(self._settings, **{row.key: not current}))

    def _adjust_choice(self, row: MenuRow, direction: int) -> None:
        if not row.choice_values:
            return
        current = getattr(self._settings, row.key)
        try:
            index = row.choice_values.index(current)
        except ValueError:
            index = 0
        value = row.choice_values[(index + direction) % len(row.choice_values)]
        self._update_settings(replace(self._settings, **{row.key: value}))

    def _choice_label(self, row: MenuRow, value: object) -> str:
        try:
            index = row.choice_values.index(value)
        except ValueError:
            return str(value)
        if index < len(row.choice_labels):
            return row.choice_labels[index]
        return str(value)

    def _run_action(self, row_key: str) -> None:
        if row_key == "quit":
            if self._settings.confirm_quit:
                self._confirming_quit = True
                self._confirm_index = 0
            else:
                self._quit_now()
        elif row_key in {"save", "save_manager", "main_menu"}:
            if self._on_game_action is not None:
                self._on_game_action(row_key)
        elif row_key == "reset_menu_key":
            self._update_settings(replace(self._settings, menu_key=pygame.K_ESCAPE))
        else:
            LOGGER.warning("Unhandled menu action: %s", row_key)

    def _activate_confirm(self) -> None:
        if self._confirm_index == 0:
            self._confirming_quit = False
            return
        self._confirming_quit = False
        self._quit_now()

    def _quit_now(self) -> None:
        if self._on_quit is not None:
            self._on_quit()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        painter = HudPainter(
            surface,
            self._ui_scale,
            self._typography,
            self._palette,
        )
        mouse = self._mouse_logical()
        surface.blit(self._backdrop, (0, 0))

        self._draw_rail(painter, mouse)
        self._draw_panel(painter, mouse)
        if self._confirming_quit:
            self._draw_quit_confirm(painter, mouse)

    def _draw_rail(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        rail = self._rail_rect
        painter.panel(
            rail,
            fill=palette.selected,
            border=palette.tooltip_border,
            radius=28,
            shadow=True,
            shadow_strength=0.35,
        )

        back_hovered = (
            mouse is not None
            and self._back_button_rect.inflate(8, 8).collidepoint(mouse)
        )
        if back_hovered:
            painter.circle(
                self._back_button_rect.center,
                BACK_BUTTON_SIZE // 2,
                palette.selected_hover,
            )
        painter.icon(
            "arrow_back",
            24,
            palette.selected_text if back_hovered else palette.tooltip_text,
            self._back_button_rect.center,
            "center",
        )

        overline_y = rail.y + 88
        painter.icon(
            "pause" if self._paused else "settings",
            13,
            palette.tooltip_icon,
            (rail.x + 32, overline_y + 6),
            "center",
        )
        painter.text(
            "PAUSED" if self._paused else "SETTINGS",
            9,
            palette.tooltip_text,
            (rail.x + 46, overline_y),
            bold=True,
        )
        painter.text(
            "Menu",
            44,
            palette.selected_text,
            (rail.x + 24, rail.y + 104),
            bold=True,
        )
        painter.text(
            "Philippine Governance Simulator",
            10,
            palette.tooltip_text,
            (rail.x + 26, rail.y + 168),
        )

        for index, (tab, rect) in enumerate(zip(self._tabs, self._tab_rects())):
            selected = index == self._tab_index and not self._exit_focused
            hovered = mouse is not None and rect.collidepoint(mouse)
            if selected:
                fill = palette.card
                border = palette.accent
                icon_color = palette.accent
                label_color = palette.text
            elif hovered:
                fill = palette.selected_hover
                border = None
                icon_color = palette.map_accent
                label_color = palette.selected_text
            else:
                fill = None
                border = None
                icon_color = palette.map_label_muted
                label_color = palette.tooltip_text

            if fill is not None:
                painter.panel(rect, fill=fill, border=border, radius=16)
            painter.icon(
                tab.icon,
                24,
                icon_color,
                (rect.x + 30, rect.centery),
                "center",
            )
            painter.text(
                tab.title,
                16,
                label_color,
                (rect.x + 58, rect.centery),
                "midleft",
                bold=True,
            )

        rect = self._exit_rect
        hovered = self._exit_focused or (mouse is not None and rect.collidepoint(mouse))
        painter.panel(rect, fill=palette.selected_hover, border=palette.coral if hovered else palette.tooltip_border, radius=12)
        painter.icon("exit", 19, palette.coral, (rect.x + 22, rect.centery), "center")
        painter.text("Exit game", 12, palette.selected_text, (rect.x + 42, rect.centery), "midleft", bold=True)

    def _draw_panel(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        panel = self._panel_rect
        tab = self.active_tab
        painter.panel(
            panel,
            fill=palette.top_bar,
            border=palette.card_border,
            radius=28,
            shadow=True,
            shadow_strength=0.35,
        )

        header_top = panel.y + 30
        painter.icon(
            tab.icon,
            26,
            palette.accent,
            (CONTENT_X + 13, header_top + 20),
            "center",
        )
        painter.text(
            tab.title,
            30,
            palette.text,
            (CONTENT_X + 38, header_top),
            bold=True,
        )
        painter.text(
            tab.subtitle,
            11,
            palette.text_secondary,
            (CONTENT_X, header_top + 46),
        )

        for index, (row, rect) in enumerate(
            zip(tab.rows, self._row_rects())
        ):
            self._draw_row(painter, row, rect, index, mouse)

        footer_y = panel.bottom - 86
        painter.icon(
            "fact_check",
            12,
            palette.accent,
            (CONTENT_X + 7, footer_y + 7),
            "center",
        )
        painter.text(
            self._notice or "Settings are saved automatically.",
            10,
            palette.text_secondary,
            (CONTENT_X + 20, footer_y),
        )

        hint_y = panel.bottom - 42
        if self._capturing_key:
            self._draw_key_hints(painter, hint_y, (("Esc", "Cancel"),))
        else:
            self._draw_key_hints(
                painter,
                hint_y,
                (
                    ("Tab", "Section"),
                    ("Up/Down", "Select"),
                    ("Left/Right", "Adjust"),
                    ("Enter", "Activate"),
                    ("Esc", "Back"),
                ),
            )

    def _draw_key_hints(
        self,
        painter: HudPainter,
        center_y: int,
        hints: tuple[tuple[str, str], ...],
    ) -> None:
        palette = self._palette
        x = CONTENT_X
        for key_label, description in hints:
            key_width, _ = painter.measure(key_label, 9, bold=True)
            key_rect = pygame.Rect(x, center_y - 11, key_width + 16, 22)
            painter.panel(
                key_rect,
                fill=palette.card_soft,
                border=palette.card_border,
                radius=6,
            )
            painter.text(
                key_label,
                9,
                palette.text_secondary,
                key_rect.center,
                "center",
                bold=True,
            )
            x = key_rect.right + 7
            desc_width, _ = painter.measure(description, 9)
            painter.text(
                description,
                9,
                palette.text_muted,
                (x, center_y),
                "midleft",
            )
            x += desc_width + 18

    def _draw_row(
        self,
        painter: HudPainter,
        row: MenuRow,
        rect: pygame.Rect,
        index: int,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        focused = index == self._row_index
        hovered = mouse is not None and rect.collidepoint(mouse)
        if focused:
            fill = palette.card_raised
            border = palette.accent
        elif hovered:
            fill = palette.card_raised
            border = palette.card_border
        else:
            fill = palette.card
            border = palette.card_border
        painter.panel(rect, fill=fill, border=border, radius=18)
        if focused:
            painter.translucent_rect(
                pygame.Rect(rect.x + 1, rect.y + 18, 3, rect.height - 36),
                palette.accent,
                235,
                radius=2,
            )

        icon_color = palette.accent_hover if focused else palette.accent
        if row.key == "quit":
            icon_color = palette.coral
        painter.icon(
            row.icon,
            22,
            icon_color,
            (rect.x + 28, rect.centery),
            "center",
        )

        label_x = rect.x + 54
        control_reserve = (
            190 if row.kind == "choice"
            else 162 if row.kind == "keybind"
            else 104 if row.kind == "action"
            else 118
        )
        text_width = rect.right - control_reserve - label_x - 18
        label = painter.ellipsize(row.label, 14, text_width, bold=True)
        description = painter.ellipsize(row.description, 10, text_width)
        _, label_height = painter.measure(label, 14, bold=True)
        block_height = label_height + 6 + 13
        top = rect.centery - block_height // 2
        painter.text(label, 14, palette.text, (label_x, top), bold=True)
        painter.text(
            description,
            10,
            palette.text_secondary,
            (label_x, top + label_height + 6),
        )

        if row.kind == "toggle":
            self._draw_toggle(
                painter,
                rect,
                bool(getattr(self._settings, row.key)),
                focused,
            )
        elif row.kind == "choice":
            self._draw_choice(painter, rect, row, focused, mouse)
        elif row.kind == "keybind":
            self._draw_keybind(painter, rect, focused)
        elif row.kind == "action":
            self._draw_action_button(painter, rect, row.key, focused, hovered)

    def _draw_toggle(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        enabled: bool,
        focused: bool,
    ) -> None:
        palette = self._palette
        switch = pygame.Rect(rect.right - 28 - 54, rect.centery - 14, 54, 28)
        state_color = palette.sage if enabled else palette.text_muted
        painter.text(
            "On" if enabled else "Off",
            10,
            state_color,
            (switch.x - 10, rect.centery),
            "midright",
            bold=True,
        )
        track = palette.sage if enabled else palette.divider
        painter.translucent_rect(switch, track, 255, radius=14)
        knob_center = (
            switch.right - 15 if enabled else switch.x + 15,
            switch.centery,
        )
        painter.circle(knob_center, 10, palette.top_bar)
        if focused:
            painter.draw_rect(switch, palette.accent, width=1, radius=14)

    def _draw_choice(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        row: MenuRow,
        focused: bool,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        left, center, right = self._choice_rects(rect)
        mouse_left = mouse is not None and left.collidepoint(mouse)
        mouse_right = mouse is not None and right.collidepoint(mouse)
        base_color = palette.accent if focused else palette.text_secondary
        painter.icon(
            "chevron_left",
            20,
            palette.accent_hover if mouse_left else base_color,
            left.center,
            "center",
        )
        painter.icon(
            "chevron_right",
            20,
            palette.accent_hover if mouse_right else base_color,
            right.center,
            "center",
        )
        painter.text(
            self._choice_label(row, getattr(self._settings, row.key)),
            13,
            palette.text,
            center.center,
            "center",
            bold=True,
        )

    def _draw_keybind(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        focused: bool,
    ) -> None:
        palette = self._palette
        key_rect = pygame.Rect(rect.right - 28 - 142, rect.centery - 21, 142, 42)
        capturing = self._capturing_key and focused
        label = (
            "Press a key..."
            if capturing
            else menu_key_label(self._settings.menu_key)
        )
        label = painter.ellipsize(label, 11, key_rect.width - 16, bold=True)
        painter.panel(
            key_rect,
            fill=palette.card_soft,
            border=palette.accent if (focused or capturing) else palette.card_border,
            radius=10,
            border_width=2 if capturing else 1,
        )
        painter.text(
            label,
            11,
            palette.accent if capturing else palette.text,
            key_rect.center,
            "center",
            bold=True,
        )

    def _draw_action_button(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        row_key: str,
        focused: bool,
        hovered: bool,
    ) -> None:
        palette = self._palette
        button = pygame.Rect(rect.right - 28 - 104, rect.centery - 20, 104, 40)
        if row_key == "quit":
            fill = (
                palette.coral
                if (hovered or focused)
                else palette.tooltip_bg
            )
            border = palette.coral
            text_color = (
                palette.selected_text if (hovered or focused) else palette.coral
            )
        else:
            fill = palette.card_soft
            border = palette.accent if (focused or hovered) else palette.card_border
            text_color = palette.accent
        painter.panel(button, fill=fill, border=border, radius=10)
        painter.text(
            _action_label(row_key),
            11,
            text_color,
            button.center,
            "center",
            bold=True,
        )

    def _draw_quit_confirm(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        painter.translucent_rect(
            pygame.Rect(0, 0, self._logical_width, self._logical_height),
            palette.selected,
            150,
        )
        modal = self._modal_rect
        painter.panel(
            modal,
            fill=palette.top_bar,
            border=palette.card_border,
            radius=24,
            shadow=True,
            shadow_strength=0.6,
        )
        painter.icon(
            "exit",
            26,
            palette.coral,
            (modal.x + 38, modal.y + 40),
            "center",
        )
        painter.text(
            "Quit to desktop?",
            24,
            palette.text,
            (modal.x + 64, modal.y + 24),
            bold=True,
        )
        painter.text(
            "The application will close. Settings are already saved.",
            11,
            palette.text_secondary,
            (modal.x + 28, modal.y + 74),
        )

        for index, button in enumerate(
            (self._modal_cancel_rect, self._modal_quit_rect)
        ):
            selected = index == self._confirm_index
            hovered = mouse is not None and button.collidepoint(mouse)
            is_quit = index == 1
            if is_quit:
                if selected or hovered:
                    fill = palette.coral
                    text_color = palette.selected_text
                else:
                    fill = mix_color(palette.card, palette.coral, 0.18)
                    text_color = palette.coral
                border = palette.coral
            else:
                fill = palette.selected if (selected or hovered) else palette.card_soft
                border = palette.selected if (selected or hovered) else palette.card_border
                text_color = palette.selected_text if (selected or hovered) else palette.text
            painter.panel(button, fill=fill, border=border, radius=11)
            painter.text(
                "Quit" if is_quit else "Cancel",
                12,
                text_color,
                button.center,
                "center",
                bold=True,
            )

    def resize(self, window_size: tuple[int, int]) -> None:
        """Rebuild physical assets while preserving logical screen state."""
        self._layout(window_size)
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._mouse_position = None

    def set_notice(self, message: str) -> None:
        self._notice = message
