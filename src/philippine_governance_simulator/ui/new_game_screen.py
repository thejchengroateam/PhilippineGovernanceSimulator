"""New-game setup wizard: character, mode, and story/sandbox setup.

This is a presentation-only flow. The controller supplies the character and
settlement generators and receives a :class:`NewGameRequest` when the player
chooses to begin.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pygame

from .backdrop import build_coffee_backdrop
from .hidpi import DESIGN_HEIGHT, DESIGN_WIDTH, interface_scale, logical_size
from .new_game_view import (
    CHARACTER_BACKGROUNDS,
    SERVICE_ICONS,
    SERVICE_LABELS,
    SETTLEMENT_KINDS,
    CharacterDraft,
    NewGameRequest,
    SaveMode,
    SettlementKind,
    SettlementPreview,
    StartingStats,
    display_character_name,
    format_population,
    format_treasury,
    initials_for,
)
from .painter import HudPainter
from .text_layout import wrap_lines
from .text_editor import TextEditor
from .theme import PALETTE, Palette
from .typography import Typography

MARGIN = 28
RAIL_WIDTH = 310
PANEL_X = MARGIN + RAIL_WIDTH + 24
PANEL_WIDTH = DESIGN_WIDTH - PANEL_X - MARGIN
PANEL_HEIGHT = DESIGN_HEIGHT - 2 * MARGIN
CONTENT_X = PANEL_X + 36
CONTENT_WIDTH = PANEL_WIDTH - 72
CONTENT_TOP = 152

SETTLEMENT_ICONS: dict[SettlementKind, str] = {
    "City": "location_city",
    "Municipality": "account_balance",
    "Barangay": "groups",
    "Poblacion": "home",
    "Region": "public",
}

STAT_ICONS = (
    ("cash", "Treasury"),
    ("groups", "Population"),
    ("thumb_up", "Approval"),
)


class NewGameScreen:
    """Character and starting-condition setup wizard."""

    def __init__(
        self,
        window_size: tuple[int, int],
        character: CharacterDraft,
        *,
        initial_stats: StartingStats | None = None,
        allow_sandbox: bool = False,
        on_story_stats: Callable[[SettlementKind], StartingStats] | None = None,
        on_randomize_character: Callable[[], CharacterDraft],
        on_generate_settlement: Callable[[SettlementKind], SettlementPreview],
        on_cancel: Callable[[], None],
        on_begin: Callable[[NewGameRequest], None],
    ) -> None:
        self._window_size = window_size
        self._ui_scale = interface_scale(window_size)
        if self._ui_scale <= 0:
            raise ValueError("NewGameScreen requires a positive render scale.")
        self._typography = Typography()
        self._palette: Palette = PALETTE
        self._backdrop = build_coffee_backdrop(window_size, self._palette)

        self._on_randomize_character = on_randomize_character
        self._on_generate_settlement = on_generate_settlement
        self._on_cancel = on_cancel
        self._on_begin = on_begin
        self._allow_sandbox = allow_sandbox
        self._on_story_stats = on_story_stats

        self._character = character
        self._name_edit = TextEditor(character.name, 40)
        self._age = character.age
        self._age_edit = TextEditor(str(character.age), 2, numeric=True)
        self._age_focused = False
        self._repeat_key = None
        self._repeat_mod = 0
        self._repeat_time = 0.0
        self._background_index = CHARACTER_BACKGROUNDS.index(character.background)
        self._stats = initial_stats or StartingStats()
        self._mode: SaveMode | None = None
        self._settlement_kind: SettlementKind = "City"
        self._settlement_preview: SettlementPreview | None = None
        self._step = 0
        self._name_focused = False
        self._error: str | None = None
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
            42,
            42,
        )
        self._step_rects = [
            pygame.Rect(
                self._rail_rect.x + 20,
                self._rail_rect.y + 208 + index * 66,
                self._rail_rect.width - 40,
                58,
            )
            for index in range(3)
        ]
        self._summary_rect = pygame.Rect(
            self._rail_rect.x + 22,
            self._rail_rect.bottom - 152,
            self._rail_rect.width - 44,
            122,
        )

        self._footer_y = self._panel_height - 64 + MARGIN
        self._back_text_rect = pygame.Rect(CONTENT_X, self._footer_y, 128, 44)
        self._randomize_rect = pygame.Rect(CONTENT_X + 142, self._footer_y, 172, 44)
        self._primary_rect = pygame.Rect(
            CONTENT_X + self._content_width - 196,
            self._footer_y,
            196,
            44,
        )

        self._preview_rect = pygame.Rect(CONTENT_X, CONTENT_TOP + 4, 250, 360)
        self._form_x = CONTENT_X + 278
        form_width = self._content_width - 278
        self._name_field_rect = pygame.Rect(self._form_x, 184, form_width, 50)
        self._age_row_rect = pygame.Rect(self._form_x, 268, form_width, 62)
        self._age_field_rect = pygame.Rect(self._age_adjust_rects()[0][1].x - 102, 280, 88, 38)
        self._background_row_rect = pygame.Rect(self._form_x, 342, form_width, 66)
        self._character_note_rect = pygame.Rect(self._form_x, 436, form_width, 80)

        mode_width = (self._content_width - 20) // 2
        mode_height = self._logical_height - 326
        self._mode_card_rects = (
            pygame.Rect(CONTENT_X, 160, mode_width, mode_height),
            pygame.Rect(CONTENT_X + mode_width + 20, 160, mode_width, mode_height),
        )

        tile_width = (self._content_width - 4 * 10) // 5
        self._type_rects = [
            pygame.Rect(CONTENT_X + index * (tile_width + 10), CONTENT_TOP, tile_width, 56)
            for index in range(5)
        ]
        self._history_rect = pygame.Rect(CONTENT_X, 224, self._content_width, self._logical_height - 368)

        stat_width = (self._content_width - 32) // 3
        self._stat_card_rects = [
            pygame.Rect(CONTENT_X + index * (stat_width + 16), 248, stat_width, 98)
            for index in range(3)
        ]
        service_width = (self._content_width - 12) // 2
        self._service_row_rects = [
            pygame.Rect(
                CONTENT_X + column * (service_width + 12),
                394 + row * 52,
                service_width,
                44,
            )
            for row in range(4)
            for column in range(2)
        ]

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def deactivate(self) -> None:
        self._blur_name()
        self._mouse_position = None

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
            self._repeat_key = None
            if event.type == pygame.WINDOWFOCUSLOST:
                self._blur_name()
            return
        if event.type == pygame.TEXTINPUT:
            editor = self._focused_editor()
            if editor and self._step == 0:
                editor.insert(event.text)
                self._error = None
            return
        if event.type == pygame.KEYUP:
            if event.key == self._repeat_key:
                self._repeat_key = None
            return
        if event.type == pygame.KEYDOWN:
            if getattr(event, "repeat", False):
                return
            self._handle_key(event)
            if self._focused_editor() and event.key in (pygame.K_BACKSPACE, pygame.K_DELETE, pygame.K_LEFT, pygame.K_RIGHT):
                self._repeat_key = event.key
                self._repeat_mod = getattr(event, "mod", 0)
                self._repeat_time = 0.4

    @property
    def _name(self):
        return self._name_edit.text

    @_name.setter
    def _name(self, value):
        self._name_edit.reset(value)

    def _focused_editor(self):
        return self._name_edit if self._name_focused else self._age_edit if self._age_focused else None

    def update(self, delta_time: float) -> None:
        editor = self._focused_editor()
        if editor and self._repeat_key is not None:
            self._repeat_time -= max(0, delta_time)
            while self._repeat_time <= 0:
                editor.key(self._repeat_key, self._repeat_mod)
                self._repeat_time += 0.04

    def _handle_key(self, event: pygame.event.Event) -> None:
        key = event.key
        editor = self._focused_editor()
        if editor:
            if key == pygame.K_ESCAPE:
                if self._age_focused:
                    self._age_edit.reset(str(self._age))
                    self._error = None
                self._blur_name()
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if not self._age_focused or self._commit_age():
                    self._blur_name()
            elif key == pygame.K_TAB:
                target_age = self._name_focused
                if self._age_focused and not self._commit_age():
                    return
                self._blur_name()
                self._focus_field(target_age)
            else:
                editor.key(key, getattr(event, "mod", 0))
                self._error = None
            return
        if key == pygame.K_ESCAPE:
            self._go_back()
        elif key == pygame.K_TAB and self._step == 0:
            self._focus_field(False)

    def _focus_field(self, age):
        self._repeat_key = None
        self._name_focused, self._age_focused = not age, age
        editor = self._age_edit if age else self._name_edit
        editor.cursor = editor.anchor = len(editor.text)
        if age:
            editor.anchor = 0
        pygame.key.start_text_input()
        rect = self._age_field_rect if age else self._name_field_rect
        pygame.key.set_text_input_rect(pygame.Rect(*(round(v * self._ui_scale) for v in rect)))

    def _commit_age(self):
        if not self._age_edit.text or not 21 <= int(self._age_edit.text) <= 80:
            self._error = "Age must be from 21 to 80."
            return False
        self._age = int(self._age_edit.text)
        self._age_edit.reset(str(self._age))
        return True

    def _mouse_logical(self) -> tuple[int, int] | None:
        if self._mouse_position is None:
            return None
        return (
            round(self._mouse_position[0] / self._ui_scale),
            round(self._mouse_position[1] / self._ui_scale),
        )

    def _handle_click(self) -> None:
        mouse = self._mouse_logical()
        if mouse is None:
            return

        if self._back_button_rect.inflate(8, 8).collidepoint(mouse):
            self._blur_name()
            self._go_back()
            return
        for index, rect in enumerate(self._step_rects):
            if index < self._step and rect.collidepoint(mouse):
                self._blur_name()
                self._step = index
                self._error = None
                return

        if self._step == 0 and (self._name_field_rect.collidepoint(mouse) or self._age_field_rect.collidepoint(mouse)):
            self._blur_name()
            self._focus_field(self._age_field_rect.collidepoint(mouse))
            return

        if self._focused_editor():
            self._blur_name()

        if self._step == 0:
            if self._randomize_rect.collidepoint(mouse):
                self._randomize_character()
                return
            for kind, rect in self._age_adjust_rects():
                if rect.collidepoint(mouse):
                    self._adjust_age(1 if kind == "plus" else -1)
                    return
            for kind, rect in self._background_adjust_rects():
                if rect.collidepoint(mouse):
                    self._adjust_background(1 if kind == "next" else -1)
                    return
        elif self._step == 1:
            for index, rect in enumerate(self._mode_card_rects):
                if rect.collidepoint(mouse):
                    if index == 1 and not self._allow_sandbox:
                        self._error = "Sandbox is unavailable during the initial simulation milestone."
                        return
                    self._mode = "story" if index == 0 else "sandbox"
                    self._error = None
                    return
        else:
            for index, rect in enumerate(self._type_rects):
                if rect.collidepoint(mouse):
                    self._select_settlement_kind(SETTLEMENT_KINDS[index])
                    return
            if self._mode == "sandbox":
                for index, rect in enumerate(self._stat_card_rects):
                    for kind, button in self._stat_adjust_rects(rect):
                        if button.collidepoint(mouse):
                            self._adjust_stat(index, 1 if kind == "plus" else -1)
                            return
                for index, rect in enumerate(self._service_row_rects):
                    for kind, button in self._service_adjust_rects(rect):
                        if button.collidepoint(mouse):
                            self._adjust_service(index, 1 if kind == "plus" else -1)
                            return

        if self._back_text_rect.collidepoint(mouse):
            self._go_back()
            return
        if self._step == 0 and self._randomize_rect.collidepoint(mouse):
            self._randomize_character()
            return
        if self._primary_rect.collidepoint(mouse):
            self._advance()
            return

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------

    def _blur_name(self) -> None:
        if self._age_focused:
            self._commit_age()
        if self._name_focused or self._age_focused:
            pygame.key.stop_text_input()
        self._name_focused = self._age_focused = False
        self._repeat_key = None

    def _character_draft(self) -> CharacterDraft:
        if not self._commit_age():
            raise ValueError(self._error)
        return CharacterDraft(
            name=self._name.strip(),
            age=self._age,
            background=CHARACTER_BACKGROUNDS[self._background_index],
        )

    def _randomize_character(self) -> None:
        self._blur_name()
        character = self._on_randomize_character()
        self._character = character
        self._name = character.name
        self._age = character.age
        self._age_edit.reset(str(self._age))
        self._background_index = CHARACTER_BACKGROUNDS.index(character.background)
        self._error = None

    def _adjust_age(self, delta: int) -> None:
        self._age = max(21, min(80, self._age + delta))
        self._age_edit.reset(str(self._age))
        self._error = None

    def _adjust_background(self, delta: int) -> None:
        self._background_index = (self._background_index + delta) % len(
            CHARACTER_BACKGROUNDS
        )

    def _select_settlement_kind(self, kind: SettlementKind) -> None:
        if kind == self._settlement_kind and self._settlement_preview is not None:
            return
        self._settlement_kind = kind
        self._settlement_preview = self._on_generate_settlement(kind)

    def _adjust_stat(self, index: int, delta: int) -> None:
        if index == 0:
            treasury = round(
                max(1.0, min(500.0, self._stats.treasury_millions + delta * 1.0)),
                1,
            )
            self._stats = replace(self._stats, treasury_millions=treasury)
        elif index == 1:
            population = max(
                1_000,
                min(10_000_000, self._stats.population + delta * 10_000),
            )
            self._stats = replace(self._stats, population=population)
        else:
            approval = max(0, min(100, self._stats.approval + delta))
            self._stats = replace(self._stats, approval=approval)

    def _adjust_service(self, index: int, delta: int) -> None:
        values = list(self._stats.services)
        values[index] = max(0, min(100, values[index] + delta))
        self._stats = replace(self._stats, services=tuple(values))

    def _go_back(self) -> None:
        self._blur_name()
        self._error = None
        if self._step == 0:
            self._on_cancel()
            return
        self._step -= 1

    def _advance(self) -> None:
        self._error = None
        if self._step == 0:
            try:
                character = self._character_draft()
            except ValueError as error:
                self._error = str(error)
                return
            self._character = character
            self._step = 1
            self._blur_name()
            return
        if self._step == 1:
            if self._mode is None:
                self._error = "Choose Story Mode or Sandbox Mode to continue."
                return
            self._step = 2
            self._settlement_preview = self._on_generate_settlement(
                self._settlement_kind
            )
            return
        if self._mode is None or self._settlement_preview is None:
            return
        stats = self._stats if self._mode == "sandbox" else (self._on_story_stats(self._settlement_kind) if self._on_story_stats else StartingStats())
        settlement = self._settlement_preview
        if self._mode == "sandbox":
            settlement = replace(settlement, history=())
        request = NewGameRequest(
            character=self._character,
            mode=self._mode,
            settlement=settlement,
            stats=stats,
        )
        self._blur_name()
        self._on_begin(request)

    # ------------------------------------------------------------------
    # Geometry helpers
    # ------------------------------------------------------------------

    def _age_adjust_rects(self) -> tuple[tuple[str, pygame.Rect], ...]:
        row = self._age_row_rect
        plus = pygame.Rect(row.right - 24 - 38, row.centery - 19, 38, 38)
        minus = pygame.Rect(plus.x - 10 - 38, row.centery - 19, 38, 38)
        return (("minus", minus), ("plus", plus))

    def _background_adjust_rects(self) -> tuple[tuple[str, pygame.Rect], ...]:
        row = self._background_row_rect
        next_rect = pygame.Rect(row.right - 24 - 38, row.centery - 19, 38, 38)
        previous = pygame.Rect(next_rect.x - 10 - 38, row.centery - 19, 38, 38)
        return (("previous", previous), ("next", next_rect))

    def _stat_adjust_rects(
        self, card_rect: pygame.Rect
    ) -> tuple[tuple[str, pygame.Rect], ...]:
        plus = pygame.Rect(card_rect.right - 16 - 30, card_rect.y + 16, 30, 30)
        minus = pygame.Rect(plus.x - 8 - 30, card_rect.y + 16, 30, 30)
        return (("minus", minus), ("plus", plus))

    def _service_adjust_rects(
        self, row_rect: pygame.Rect
    ) -> tuple[tuple[str, pygame.Rect], ...]:
        plus = pygame.Rect(row_rect.right - 16 - 28, row_rect.centery - 14, 28, 28)
        minus = pygame.Rect(plus.x - 6 - 28, row_rect.centery - 14, 28, 28)
        return (("minus", minus), ("plus", plus))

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
            "person",
            13,
            palette.tooltip_icon,
            (rail.x + 32, rail.y + 102),
            "center",
        )
        painter.text(
            "NEW ADMINISTRATION",
            9,
            palette.tooltip_text,
            (rail.x + 46, rail.y + 95),
            bold=True,
        )
        painter.text(
            "New Game",
            40,
            palette.selected_text,
            (rail.x + 24, rail.y + 112),
            bold=True,
        )
        painter.text(
            "Set up the leader and the place.",
            10,
            palette.tooltip_text,
            (rail.x + 26, rail.y + 170),
        )

        step_names = ["Character", "Mode", self._setup_step_name()]
        for index, (name, rect) in enumerate(zip(step_names, self._step_rects)):
            active = index == self._step
            completed = index < self._step
            clickable = completed
            hovered = (
                clickable and mouse is not None and rect.collidepoint(mouse)
            )
            if active:
                fill = palette.card
                border = palette.accent
                label_color = palette.text
            elif hovered:
                fill = palette.selected_hover
                border = palette.tooltip_border
                label_color = palette.selected_text
            elif completed:
                fill = None
                border = None
                label_color = palette.tooltip_text
            else:
                fill = None
                border = None
                label_color = palette.map_label_muted
            if fill is not None:
                painter.panel(
                    rect,
                    fill=fill,
                    border=border,
                    radius=14,
                )

            circle_center = (rect.x + 30, rect.centery)
            circle_fill = (
                palette.accent
                if active
                else palette.selected_hover
                if not completed
                else palette.tooltip_bg
            )
            painter.circle(circle_center, 14, circle_fill)
            if completed:
                painter.icon(
                    "check",
                    16,
                    palette.map_accent,
                    circle_center,
                    "center",
                )
            else:
                painter.text(
                    str(index + 1),
                    12,
                    palette.selected_text if active else palette.map_label_muted,
                    circle_center,
                    "center",
                    bold=True,
                )
            painter.text(
                name,
                14,
                label_color,
                (rect.x + 56, rect.centery),
                "midleft",
                bold=True,
            )

        self._draw_summary_card(painter)

    def _setup_step_name(self) -> str:
        if self._mode == "story":
            return "Story Setup"
        if self._mode == "sandbox":
            return "Sandbox Setup"
        return "Setup"

    def _draw_summary_card(self, painter: HudPainter) -> None:
        palette = self._palette
        rect = self._summary_rect
        painter.panel(
            rect,
            fill=palette.selected_hover,
            border=palette.tooltip_border,
            radius=16,
        )
        painter.text(
            "CURRENT DRAFT",
            8,
            palette.tooltip_text,
            (rect.x + 16, rect.y + 14),
            bold=True,
        )
        painter.text(
            painter.ellipsize(self._name.strip() or "Unnamed", 13, rect.width - 32, bold=True),
            13,
            palette.selected_text,
            (rect.x + 16, rect.y + 30),
            bold=True,
        )
        painter.text(
            painter.ellipsize(
                f"Age {self._age} | {CHARACTER_BACKGROUNDS[self._background_index]}",
                9,
                rect.width - 32,
            ),
            9,
            palette.tooltip_text,
            (rect.x + 16, rect.y + 56),
        )
        mode_label = (
            "Story Mode"
            if self._mode == "story"
            else "Sandbox Mode"
            if self._mode == "sandbox"
            else "Mode not chosen"
        )
        painter.text(
            mode_label,
            10,
            palette.selected_text,
            (rect.x + 16, rect.y + 78),
            bold=True,
        )
        place_label = (
            f"{self._settlement_preview.name}"
            if self._settlement_preview is not None
            else "Settlement not generated"
        )
        painter.text(
            painter.ellipsize(place_label, 9, rect.width - 32),
            9,
            palette.tooltip_text,
            (rect.x + 16, rect.y + 98),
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
        title, subtitle, icon = self._header_content()
        header_top = panel.y + 30
        painter.icon(
            icon,
            26,
            palette.accent,
            (CONTENT_X + 13, header_top + 20),
            "center",
        )
        painter.text(
            title,
            30,
            palette.text,
            (CONTENT_X + 38, header_top),
            bold=True,
        )
        painter.text(
            painter.ellipsize(subtitle, 11, self._content_width),
            11,
            palette.text_secondary,
            (CONTENT_X, header_top + 46),
        )

        if self._step == 0:
            self._draw_character_step(painter, mouse)
        elif self._step == 1:
            self._draw_mode_step(painter, mouse)
        else:
            self._draw_setup_step(painter, mouse)

        self._draw_footer(painter, mouse)

    def _header_content(self) -> tuple[str, str, str]:
        if self._step == 0:
            return (
                "Who will lead?",
                "Shape your character's details, or roll a random one.",
                "person",
            )
        if self._step == 1:
            return (
                "How will you begin?",
                "Story begins in an established, stocked settlement. Sandbox is locked." if not self._allow_sandbox else "Story gives you a place with history. Sandbox gives you the controls.",
                "public",
            )
        if self._mode == "story":
            return (
                "Your inheritance",
                "The place is generated with a long history already in place.",
                "history",
            )
        return (
            "Start from scratch",
            "No history. Choose the place and set every starting number.",
            "tune",
        )

    # ------------------------------------------------------------------
    # Character step
    # ------------------------------------------------------------------

    def _draw_character_step(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        self._draw_character_preview(painter)
        palette = self._palette
        form_x = self._form_x
        painter.text("Name", 10, palette.accent, (form_x, 160), bold=True)
        self._draw_name_field(painter)
        helper = self._error or "Click the field to edit. Up to 40 characters."
        painter.text(
            painter.ellipsize(helper, 9, self._name_field_rect.width),
            9,
            palette.coral if self._error else palette.text_muted,
            (form_x, self._name_field_rect.bottom + 8),
        )

        background = CHARACTER_BACKGROUNDS[self._background_index]
        self._draw_stepper_row(
            painter,
            self._age_row_rect,
            "Age",
            "",
            self._age_adjust_rects(),
            mouse,
        )
        self._draw_editor(painter, self._age_field_rect, self._age_edit, self._age_focused, size=13)
        self._draw_stepper_row(
            painter,
            self._background_row_rect,
            "Background",
            background,
            self._background_adjust_rects(),
            mouse,
            value_max_width=270,
        )

        note = self._character_note_rect
        painter.panel(note, fill=palette.card_soft, border=palette.card_border, radius=14)
        painter.icon(
            "info",
            14,
            palette.accent,
            (note.x + 20, note.y + 25),
            "center",
        )
        note_lines = wrap_lines(
            painter,
            "The name and background appear on the home profile. Age is part of the character sheet for now.",
            10,
            note.width - 58,
        )
        line_y = note.y + 17
        for line in note_lines[:3]:
            painter.text(line, 10, palette.text_secondary, (note.x + 36, line_y))
            line_y += 15

    def _draw_character_preview(self, painter: HudPainter) -> None:
        palette = self._palette
        rect = self._preview_rect
        painter.panel(rect, fill=palette.card, border=palette.card_border, radius=20)
        painter.text(
            "CANDIDATE",
            9,
            palette.text_muted,
            (rect.x + 20, rect.y + 18),
            bold=True,
        )
        center = (rect.centerx, rect.y + 118)
        painter.circle(center, 62, palette.accent)
        painter.circle(center, 59, palette.selected)
        painter.text(
            initials_for(self._name),
            26,
            palette.selected_text,
            center,
            "center",
            bold=True,
        )
        display_name = self._name.strip() or "Unnamed"
        painter.text(
            painter.ellipsize(display_name, 16, rect.width - 32, bold=True),
            16,
            palette.text,
            (rect.centerx, rect.y + 198),
            "center",
            bold=True,
        )
        painter.text(
            painter.ellipsize(
                CHARACTER_BACKGROUNDS[self._background_index],
                11,
                rect.width - 32,
            ),
            11,
            palette.accent,
            (rect.centerx, rect.y + 224),
            "center",
        )
        painter.text(
            f"Age {self._age}",
            10,
            palette.text_secondary,
            (rect.centerx, rect.y + 246),
            "center",
        )

    def _draw_name_field(self, painter: HudPainter) -> None:
        self._draw_editor(painter, self._name_field_rect, self._name_edit, self._name_focused)

    def _draw_editor(self, painter, rect, editor, focused, size=16):
        palette = self._palette
        painter.panel(rect, fill=palette.top_bar, border=palette.accent if focused else palette.card_border, radius=10, border_width=2 if focused else 1)
        text_x = rect.x + 12
        width = rect.width - 24
        caret_width = painter.measure(editor.text[:editor.cursor], size, bold=True)[0]
        offset = max(0, caret_width - width + 2) if focused else 0
        old_clip = painter.surface.get_clip()
        painter.surface.set_clip(painter.box(rect.inflate(-16, -8)))
        try:
            if focused:
                low, high = editor.selection
                left = painter.measure(editor.text[:low], size, bold=True)[0]
                right = painter.measure(editor.text[:high], size, bold=True)[0]
                if right > left:
                    painter.panel(pygame.Rect(text_x + left - offset, rect.y + 8, right - left, rect.height - 16), fill=palette.card_raised, border=palette.accent, radius=2)
            painter.text(editor.text or ("Enter a name" if not editor.numeric else "Age"), size, palette.text if editor.text else palette.text_muted, (text_x - offset, rect.centery), "midleft", bold=True)
            if focused and (pygame.time.get_ticks() // 500) % 2 == 0:
                x = text_x + caret_width - offset
                painter.line((x, rect.y + 10), (x, rect.bottom - 10), palette.accent, width=1)
        finally:
            painter.surface.set_clip(old_clip)

    def _draw_stepper_row(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        label: str,
        value: str,
        controls: tuple[tuple[str, pygame.Rect], ...],
        mouse: tuple[int, int] | None,
        *,
        value_max_width: int = 120,
    ) -> None:
        palette = self._palette
        painter.panel(rect, fill=palette.card, border=palette.card_border, radius=14)
        painter.text(
            label,
            12,
            palette.text,
            (rect.x + 18, rect.centery),
            "midleft",
            bold=True,
        )
        control_left = controls[0][1].x
        available = max(40, control_left - rect.x - 140)
        display_value = painter.ellipsize(
            value, 13, min(value_max_width, available), bold=True
        )
        painter.text(
            display_value,
            13,
            palette.text_secondary,
            (control_left - 14, rect.centery),
            "midright",
            bold=True,
        )
        for kind, button in controls:
            if kind == "minus":
                icon = "remove"
            elif kind == "plus":
                icon = "add"
            elif kind == "previous":
                icon = "chevron_left"
            else:
                icon = "chevron_right"
            self._draw_small_icon_button(painter, button, icon, mouse)

    # ------------------------------------------------------------------
    # Mode step
    # ------------------------------------------------------------------

    def _draw_mode_step(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        modes = (
            (
                "story",
                "Story Mode",
                "WITH HISTORY",
                "history",
                "You won the election. Now you govern a place whose long history was written before you arrived.",
                (
                    "Auto-generated settlement and history",
                    "Choose City, Municipality, Barangay, Poblacion, or Region",
                    "Begin inside an established political legacy",
                ),
            ),
            (
                "sandbox",
                "Sandbox Mode" if self._allow_sandbox else "Sandbox (locked)",
                "FROM SCRATCH" if self._allow_sandbox else "UNAVAILABLE",
                "tune",
                "Start with a blank slate. Choose the settlement and set every starting number yourself." if self._allow_sandbox else "Sandbox is restricted while the first city and time engines are developed.",
                (
                    "No inherited history",
                    "Choose the settlement type",
                    "Tune treasury, population, approval, and all eight services",
                ),
            ),
        )
        for index, (key, title, overline, icon, description, bullets) in enumerate(modes):
            rect = self._mode_card_rects[index]
            selected = self._mode == key
            disabled = key == "sandbox" and not self._allow_sandbox
            hovered = not disabled and mouse is not None and rect.collidepoint(mouse)
            fill = palette.card_raised if (selected or hovered) else palette.card
            border = palette.accent if selected else palette.card_border
            painter.panel(
                rect,
                fill=fill,
                border=border,
                radius=20,
                border_width=2 if selected else 1,
            )
            painter.icon(
                icon,
                32,
                palette.accent,
                (rect.x + 40, rect.y + 48),
                "center",
            )
            if selected:
                painter.icon(
                    "check",
                    22,
                    palette.sage,
                    (rect.right - 38, rect.y + 38),
                    "center",
                )
            painter.text(
                overline,
                9,
                palette.accent,
                (rect.x + 32, rect.y + 92),
                bold=True,
            )
            painter.text(
                title,
                24,
                palette.text,
                (rect.x + 32, rect.y + 110),
                bold=True,
            )
            body_lines = wrap_lines(painter, description, 11, rect.width - 64)
            body_y = rect.y + 154
            for line in body_lines:
                painter.text(line, 11, palette.text_secondary, (rect.x + 32, body_y))
                body_y += 17
            body_y += 18
            for bullet in bullets:
                if body_y > rect.bottom - 40:
                    break
                painter.circle((rect.x + 36, body_y + 6), 3, palette.accent)
                lines = wrap_lines(painter, bullet, 10, rect.width - 88)
                for line in lines:
                    painter.text(
                        line,
                        10,
                        palette.text_secondary,
                        (rect.x + 48, body_y),
                    )
                    body_y += 15
                body_y += 4

    # ------------------------------------------------------------------
    # Story / sandbox setup
    # ------------------------------------------------------------------

    def _draw_setup_step(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        self._draw_type_selector(painter, mouse)
        if self._mode == "story":
            self._draw_story_setup(painter)
        else:
            self._draw_sandbox_setup(painter, mouse)

    def _draw_type_selector(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        for index, (kind, rect) in enumerate(zip(SETTLEMENT_KINDS, self._type_rects)):
            selected = kind == self._settlement_kind
            hovered = mouse is not None and rect.collidepoint(mouse)
            fill = palette.card_raised if (selected or hovered) else palette.card
            border = palette.accent if selected else palette.card_border
            painter.panel(
                rect,
                fill=fill,
                border=border,
                radius=13,
                border_width=2 if selected else 1,
            )
            painter.icon(
                SETTLEMENT_ICONS[kind],
                19,
                palette.accent,
                (rect.x + 22, rect.centery),
                "center",
            )
            painter.text(
                kind,
                11,
                palette.text if selected else palette.text_secondary,
                (rect.x + 40, rect.centery),
                "midleft",
                bold=True,
            )

    def _draw_story_setup(self, painter: HudPainter) -> None:
        palette = self._palette
        card = self._history_rect
        painter.panel(card, fill=palette.card, border=palette.card_border, radius=20)
        preview = self._settlement_preview
        if preview is None:
            painter.text(
                "A settlement preview appears here.",
                13,
                palette.text_secondary,
                card.center,
                "center",
            )
            return

        painter.icon(
            "location",
            22,
            palette.accent,
            (card.x + 34, card.y + 34),
            "center",
        )
        painter.text(
            preview.name,
            22,
            palette.text,
            (card.x + 54, card.y + 14),
            bold=True,
        )
        summary = (
            f"{preview.kind} | {preview.region} | You serve as {preview.leader_title}"
        )
        painter.text(
            painter.ellipsize(
                f"{display_character_name(self._name)} - {summary}",
                11,
                card.width - 108,
            ),
            11,
            palette.text_secondary,
            (card.x + 54, card.y + 46),
        )
        painter.line(
            (card.x + 24, card.y + 80),
            (card.right - 24, card.y + 80),
            palette.divider,
        )
        painter.icon(
            "history",
            14,
            palette.accent,
            (card.x + 30, card.y + 101),
            "center",
        )
        painter.text(
            "INHERITED HISTORY",
            9,
            palette.accent,
            (card.x + 42, card.y + 94),
            bold=True,
        )
        text_x = card.x + 24
        text_width = card.width - 48
        y = card.y + 118
        for paragraph in preview.history:
            for line in wrap_lines(painter, paragraph, 11, text_width):
                if y > card.bottom - 18:
                    return
                painter.text(line, 11, palette.text_secondary, (text_x, y))
                y += 16
            y += 8

    def _draw_sandbox_setup(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        preview = self._settlement_preview
        if preview is not None:
            painter.icon(
                "location",
                14,
                palette.accent,
                (CONTENT_X + 7, 230),
                "center",
            )
            painter.text(
                painter.ellipsize(
                    f"Starting conditions for {preview.name}, {preview.region}",
                    11,
                    self._content_width - 24,
                ),
                11,
                palette.text_secondary,
                (CONTENT_X + 20, 223),
            )

        for index, rect in enumerate(self._stat_card_rects):
            self._draw_stat_card(painter, index, rect, mouse)

        painter.icon(
            "grid",
            16,
            palette.accent,
            (CONTENT_X + 8, 375),
            "center",
        )
        painter.text(
            "Public services",
            14,
            palette.text,
            (CONTENT_X + 22, 366),
            bold=True,
        )
        painter.text(
            "Starting availability",
            10,
            palette.text_muted,
            (CONTENT_X + 150, 369),
        )

        for index, rect in enumerate(self._service_row_rects):
            self._draw_service_row(painter, index, rect, mouse)

    def _draw_stat_card(
        self,
        painter: HudPainter,
        index: int,
        rect: pygame.Rect,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        icon, label = STAT_ICONS[index]
        value = (
            format_treasury(self._stats.treasury_millions)
            if index == 0
            else format_population(self._stats.population)
            if index == 1
            else f"{self._stats.approval}%"
        )
        painter.panel(rect, fill=palette.card, border=palette.card_border, radius=14)
        painter.icon(
            icon,
            19,
            palette.accent,
            (rect.x + 26, rect.y + 26),
            "center",
        )
        painter.text(
            label,
            10,
            palette.text_secondary,
            (rect.x + 42, rect.y + 17),
            bold=True,
        )
        painter.text(
            painter.ellipsize(value, 21, 140, bold=True),
            21,
            palette.text,
            (rect.x + 16, rect.y + 44),
            bold=True,
        )
        for kind, button in self._stat_adjust_rects(rect):
            self._draw_small_icon_button(
                painter,
                button,
                "remove" if kind == "minus" else "add",
                mouse,
            )

    def _draw_service_row(
        self,
        painter: HudPainter,
        index: int,
        rect: pygame.Rect,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        painter.panel(rect, fill=palette.card, border=palette.card_border, radius=12)
        painter.icon(
            SERVICE_ICONS[index],
            17,
            palette.accent,
            (rect.x + 19, rect.centery),
            "center",
        )
        controls = self._service_adjust_rects(rect)
        available = controls[0][1].x - (rect.x + 40) - 40
        painter.text(
            painter.ellipsize(SERVICE_LABELS[index], 10, max(80, available), bold=True),
            10,
            palette.text,
            (rect.x + 40, rect.centery),
            "midleft",
            bold=True,
        )
        percent = self._stats.services[index]
        color = (
            palette.sage
            if percent >= 85
            else palette.gold
            if percent >= 65
            else palette.coral
        )
        painter.text(
            f"{percent}%",
            11,
            color,
            (controls[0][1].x - 16, rect.centery),
            "midright",
            bold=True,
        )
        for kind, button in controls:
            self._draw_small_icon_button(
                painter,
                button,
                "remove" if kind == "minus" else "add",
                mouse,
            )

    # ------------------------------------------------------------------
    # Footer buttons
    # ------------------------------------------------------------------

    def _draw_footer(
        self,
        painter: HudPainter,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        primary_label = (
            "Continue"
            if self._step < 2
            else "Begin Story"
            if self._mode == "story"
            else "Begin Sandbox"
        )
        primary_enabled = not (self._step == 1 and self._mode is None)
        self._draw_text_button(
            painter,
            self._back_text_rect,
            "Back",
            "arrow_back",
            mouse,
            primary=False,
        )
        if self._step == 0:
            self._draw_text_button(
                painter,
                self._randomize_rect,
                "Randomize",
                "shuffle",
                mouse,
                primary=False,
            )
        self._draw_text_button(
            painter,
            self._primary_rect,
            primary_label,
            "arrow_forward" if self._step < 2 else "play",
            mouse,
            primary=True,
            enabled=primary_enabled,
        )
        if self._error and self._step == 1:
            painter.text(
                self._error,
                10,
                palette.coral,
                (CONTENT_X, self._panel_rect.bottom - 92),
            )

    def _draw_text_button(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        label: str,
        icon: str,
        mouse: tuple[int, int] | None,
        *,
        primary: bool,
        enabled: bool = True,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        if not enabled:
            fill = palette.card
            border = palette.card_border
            text_color = palette.text_muted
            icon_color = palette.text_muted
        elif primary:
            fill = palette.selected_hover if hovered else palette.selected
            border = palette.accent if hovered else palette.selected
            text_color = palette.selected_text
            icon_color = palette.selected_text
        else:
            fill = palette.card_raised if hovered else palette.top_bar
            border = palette.accent if hovered else palette.card_border
            text_color = palette.text
            icon_color = palette.accent
        painter.panel(rect, fill=fill, border=border, radius=13)
        painter.icon(
            icon,
            17,
            icon_color,
            (rect.x + 22, rect.centery),
            "center",
        )
        painter.text(
            label,
            12,
            text_color,
            (rect.x + 40, rect.centery),
            "midleft",
            bold=True,
        )

    def _draw_small_icon_button(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        icon: str,
        mouse: tuple[int, int] | None,
    ) -> None:
        palette = self._palette
        hovered = mouse is not None and rect.collidepoint(mouse)
        painter.panel(
            rect,
            fill=palette.card_soft if hovered else palette.top_bar,
            border=palette.accent if hovered else palette.card_border,
            radius=9,
        )
        painter.icon(
            icon,
            16,
            palette.accent if hovered else palette.text_secondary,
            rect.center,
            "center",
        )

    def resize(self, window_size: tuple[int, int]) -> None:
        """Rebuild physical assets while preserving logical screen state."""
        self._layout(window_size)
        self._backdrop = build_coffee_backdrop(window_size, self._palette)
        self._mouse_position = None
