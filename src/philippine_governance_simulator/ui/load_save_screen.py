"""Save manager with injected persistence actions."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

import pygame

from .backdrop import build_coffee_backdrop
from .hidpi import DESIGN_HEIGHT, DESIGN_WIDTH, interface_scale, logical_size
from .new_game_view import display_character_name, initials_for
from .painter import HudPainter
from .save_view import SaveSummaryView
from .theme import PALETTE, Palette
from .typography import Typography

LOGGER = logging.getLogger(__name__)

MARGIN = 28
RAIL_WIDTH = 310
PANEL_X = MARGIN + RAIL_WIDTH + 24
PANEL_WIDTH = DESIGN_WIDTH - PANEL_X - MARGIN
PANEL_HEIGHT = DESIGN_HEIGHT - 2 * MARGIN
CONTENT_X = PANEL_X + 36
CONTENT_WIDTH = PANEL_WIDTH - 72

SAVE_CARD_HEIGHT = 126
SAVE_CARD_GAP = 14
SAVES_TOP = 150
ACTION_WIDTH = 58
ACTION_HEIGHT = 52
ACTION_GAP = 6


class LoadSaveScreen:
    """Displays paginated save summaries and management actions."""

    def __init__(
        self,
        window_size: tuple[int, int],
        saves: Sequence[SaveSummaryView] = (),
        *,
        on_back: Callable[[], None] | None = None,
        on_action: Callable[[str, str | None], None] | None = None,
        on_new_game: Callable[[], None] | None = None,
    ) -> None:
        self._window_size = window_size
        self._ui_scale = interface_scale(window_size)
        if self._ui_scale <= 0:
            raise ValueError("LoadSaveScreen requires a positive render scale.")
        self._saves = tuple(saves)
        self._on_back = on_back
        self._on_action = on_action
        self._on_new_game = on_new_game
        self._page = 0
        self._typography = Typography()
        self._palette: Palette = PALETTE
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._mouse_position: tuple[int, int] | None = None
        self._notice: str | None = None
        self._notice_until = 0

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
            42,
            42,
        )
        self._new_rect = pygame.Rect(self._rail_rect.x + 24, 350, self._rail_rect.width - 48, 46)
        self._import_rect = pygame.Rect(
            self._rail_rect.x + 24,
            self._rail_rect.bottom - 132,
            self._rail_rect.width - 48,
            46,
        )
        self._page_size = max(1, (self._panel_rect.bottom - 68 - SAVES_TOP + SAVE_CARD_GAP) // (SAVE_CARD_HEIGHT + SAVE_CARD_GAP))
        self._page = min(self._page, max(0, (len(self._saves) - 1) // self._page_size))
        self._export_rect = pygame.Rect(
            self._rail_rect.x + 24,
            self._rail_rect.bottom - 76,
            self._rail_rect.width - 48,
            46,
        )

    @property
    def saves(self) -> tuple[SaveSummaryView, ...]:
        return self._saves

    @property
    def notice(self) -> str | None:
        return self._notice

    def process_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEWHEEL:
            self._page = max(0, min((len(self._saves) - 1) // self._page_size, self._page - event.y))
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_n and self._on_new_game:
            self._on_new_game()
            return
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
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_back()

    def update(self, delta_time: float) -> None:
        del delta_time

    def _mouse_logical(self) -> tuple[int, int] | None:
        if self._mouse_position is None:
            return None
        return (
            round(self._mouse_position[0] / self._ui_scale),
            round(self._mouse_position[1] / self._ui_scale),
        )

    def _card_rects(self) -> list[pygame.Rect]:
        return [
            pygame.Rect(
                CONTENT_X,
                SAVES_TOP + index * (SAVE_CARD_HEIGHT + SAVE_CARD_GAP),
                self._content_width,
                SAVE_CARD_HEIGHT,
            )
            for index in range(len(self._visible_saves()))
        ]

    def _action_rects(
        self, card_rect: pygame.Rect
    ) -> tuple[tuple[str, str, str, pygame.Rect], ...]:
        labels = (
            ("rename", "Rename", "edit"),
            ("download", "Download", "cloud_download"),
            ("delete", "Delete", "delete"),
        )
        width = 3 * ACTION_WIDTH + 2 * ACTION_GAP
        x = card_rect.right - 24 - width
        y = card_rect.centery - ACTION_HEIGHT // 2
        return tuple(
            (
                key,
                label,
                icon,
                pygame.Rect(
                    x + index * (ACTION_WIDTH + ACTION_GAP),
                    y,
                    ACTION_WIDTH,
                    ACTION_HEIGHT,
                ),
            )
            for index, (key, label, icon) in enumerate(labels)
        )

    def _handle_click(self) -> None:
        mouse = self._mouse_logical()
        if mouse is None:
            return
        if self._back_button_rect.inflate(8, 8).collidepoint(mouse):
            self._go_back()
            return
        if self._on_new_game and self._new_rect.collidepoint(mouse):
            self._on_new_game()
            return
        if self._import_rect.collidepoint(mouse):
            self._action("import", None)
            return
        if self._export_rect.collidepoint(mouse):
            self._action("export", None)
            return
        for save, card_rect in zip(self._visible_saves(), self._card_rects()):
            for key, label, _, rect in self._action_rects(card_rect):
                if rect.collidepoint(mouse):
                    self._action(key, save.save_id)
                    LOGGER.info("Save manager placeholder action: %s on %s", key, save.save_id)
                    return
            if card_rect.collidepoint(mouse):
                self._action("load", save.save_id)
                return

    def _go_back(self) -> None:
        if self._on_back is not None:
            self._on_back()

    def _preview_action(self, action: str) -> None:
        self._notice = f"{action} is UI-only in this preview."
        self._notice_until = pygame.time.get_ticks() + 3000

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
                21,
                palette.selected_hover,
            )
        painter.icon(
            "arrow_back",
            24,
            palette.selected_text if back_hovered else palette.tooltip_text,
            self._back_button_rect.center,
            "center",
        )

        painter.icon(
            "save",
            13,
            palette.tooltip_icon,
            (rail.x + 32, rail.y + 112),
            "center",
        )
        painter.text(
            "SAVE LIBRARY",
            9,
            palette.tooltip_text,
            (rail.x + 46, rail.y + 105),
            bold=True,
        )
        painter.text(
            "Save Manager",
            36,
            palette.selected_text,
            (rail.x + 24, rail.y + 124),
            bold=True,
        )
        painter.text(
            "Rename, clean up, and move your saves.",
            10,
            palette.tooltip_text,
            (rail.x + 26, rail.y + 182),
        )

        count_label = (
            f"{len(self._saves)} saved game{'s' if len(self._saves) != 1 else ''}"
            if self._saves
            else "No saved games"
        )
        painter.icon(
            "folder_open",
            18,
            palette.map_label_muted,
            (rail.x + 34, rail.y + 238),
            "center",
        )
        painter.text(
            count_label,
            12,
            palette.selected_text,
            (rail.x + 54, rail.y + 238),
            "midleft",
        )

        if self._on_new_game:
            self._draw_rail_button(painter, self._new_rect, "New game", "play", mouse)
        self._draw_rail_button(
            painter,
            self._import_rect,
            "Import saves",
            "file_open",
            mouse,
        )
        self._draw_rail_button(
            painter,
            self._export_rect,
            "Export saves",
            "file_download",
            mouse,
        )

    def _draw_rail_button(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        label: str,
        icon: str,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        fill = palette.card if hovered else palette.selected_hover
        border = palette.accent if hovered else palette.tooltip_border
        text_color = palette.text if hovered else palette.selected_text
        icon_color = palette.accent
        painter.panel(rect, fill=fill, border=border, radius=14)
        painter.icon(
            icon,
            18,
            icon_color,
            (rect.x + 20, rect.centery),
            "center",
        )
        painter.text(
            label,
            11,
            text_color,
            (rect.x + 38, rect.centery),
            "midleft",
            bold=True,
        )

    def _draw_panel(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        panel = self._panel_rect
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
            "save",
            26,
            palette.accent,
            (CONTENT_X + 13, header_top + 20),
            "center",
        )
        painter.text(
            "Saved games",
            30,
            palette.text,
            (CONTENT_X + 38, header_top),
            bold=True,
        )
        painter.text(
            "Click a card to load. N: new game | Mouse wheel: more saves" if self._on_action else "Preview-only save management. No files are loaded, changed, or written.",
            11,
            palette.text_secondary,
            (CONTENT_X, header_top + 46),
        )

        if not self._saves:
            self._draw_empty_state(painter)
        else:
            for save, card_rect in zip(self._visible_saves(), self._card_rects()):
                self._draw_save_card(painter, save, card_rect, mouse)

        self._draw_footer(painter)

    def _draw_empty_state(self, painter: HudPainter) -> None:
        palette = self._palette
        rect = pygame.Rect(
            CONTENT_X,
            SAVES_TOP + 26,
            self._content_width,
            308,
        )
        painter.panel(rect, fill=palette.card, border=palette.card_border, radius=20)
        painter.icon(
            "folder_open",
            44,
            palette.text_muted,
            (rect.centerx, rect.y + 104),
            "center",
        )
        painter.text(
            "No saved games yet",
            22,
            palette.text,
            (rect.centerx, rect.y + 152),
            "center",
            bold=True,
        )
        painter.text(
            "Start a new game and your progress will appear here.",
            12,
            palette.text_secondary,
            (rect.centerx, rect.y + 190),
            "center",
        )

    def _draw_save_card(
        self,
        painter: HudPainter,
        save: SaveSummaryView,
        rect: pygame.Rect,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        fill = palette.card_raised if hovered else palette.card
        painter.panel(rect, fill=fill, border=palette.card_border, radius=18)

        monogram_rect = pygame.Rect(rect.x + 22, rect.centery - 29, 58, 58)
        painter.circle(monogram_rect.center, 29, palette.selected)
        painter.text(
            initials_for(save.leader_name),
            16,
            palette.selected_text,
            monogram_rect.center,
            "center",
            bold=True,
        )

        text_x = rect.x + 96
        actions_width = 3 * ACTION_WIDTH + 2 * ACTION_GAP
        max_text_width = rect.right - 24 - actions_width - 22 - text_x
        painter.text(
            painter.ellipsize(save.name, 17, max_text_width, bold=True),
            17,
            palette.text,
            (text_x, rect.y + 16),
            bold=True,
        )
        painter.text(
            painter.ellipsize(
                f"{display_character_name(save.leader_name)} | {save.mode_label}",
                10,
                max_text_width,
            ),
            10,
            palette.text_secondary,
            (text_x, rect.y + 46),
        )
        painter.text(
            painter.ellipsize(
                f"{save.settlement_name}, {save.region} | {save.chapter}",
                10,
                max_text_width,
            ),
            10,
            palette.text_secondary,
            (text_x, rect.y + 66),
        )
        painter.text(
            painter.ellipsize(
                f"Last played {save.last_played} | {save.playtime}",
                10,
                max_text_width,
            ),
            10,
            palette.text_muted,
            (text_x, rect.y + 86),
        )

        for key, label, icon, action_rect in self._action_rects(rect):
            self._draw_card_action(
                painter,
                key,
                label,
                icon,
                action_rect,
                mouse,
            )

    def _draw_card_action(
        self,
        painter: HudPainter,
        key: str,
        label: str,
        icon: str,
        rect: pygame.Rect,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        if hovered:
            painter.panel(
                rect,
                fill=palette.card_soft,
                border=palette.card_border,
                radius=12,
            )
        if key == "delete":
            icon_color = palette.coral if hovered else palette.text_secondary
            label_color = palette.coral if hovered else palette.text_secondary
        else:
            icon_color = palette.accent if hovered else palette.text_secondary
            label_color = palette.text if hovered else palette.text_secondary
        painter.icon(
            icon,
            19,
            icon_color,
            (rect.centerx, rect.y + 18),
            "center",
        )
        painter.text(
            label,
            9,
            label_color,
            (rect.centerx, rect.y + 38),
            "center",
            bold=True,
        )

    def _draw_footer(self, painter: HudPainter) -> None:
        palette = self._palette
        now = pygame.time.get_ticks()
        if self._notice is not None and now >= self._notice_until:
            self._notice = None
        message = self._notice or ("Local saves | Rename, import, export, or delete" if self._on_action else "Save actions are placeholders until saves are implemented.")
        painter.icon(
            "info",
            14,
            palette.accent if self._notice else palette.text_muted,
            (CONTENT_X + 7, self._panel_rect.bottom - 39),
            "center",
        )
        painter.text(
            message,
            10,
            palette.accent if self._notice else palette.text_muted,
            (CONTENT_X + 20, self._panel_rect.bottom - 46),
        )

    def _visible_saves(self):
        return self._saves[self._page * self._page_size:(self._page + 1) * self._page_size]

    def set_saves(self, saves):
        self._saves = tuple(saves)
        self._page = min(self._page, max(0, (len(self._saves) - 1) // self._page_size))

    def show_notice(self, message):
        self._notice = message
        self._notice_until = pygame.time.get_ticks() + 5000

    def _action(self, action, save_id):
        if self._on_action:
            self._on_action(action, save_id)
        else:
            label = action.title()
            if save_id:
                label += " (" + next(s.name for s in self._saves if s.save_id == save_id) + ")"
            self._preview_action(label)

    def resize(self, window_size: tuple[int, int]) -> None:
        """Rebuild physical assets while preserving logical screen state."""
        self._layout(window_size)
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._mouse_position = None
