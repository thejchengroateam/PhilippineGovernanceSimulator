"""Home-screen concept UI.

The HUD is a warm mocha-and-espresso composition: icon-led status groups in the
top and bottom bars, a dark-roast illustrative map, and a grid of toggleable
department tiles in the Action Center. Icons carry the visual labels; hovering
an icon, group, tile, or the gear opens a custom tooltip with the longer
context. Hidden pygame_gui buttons provide the click/toggle targets.

No simulation state is read or changed here.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import pygame
import pygame_gui
from pygame_gui.core import ObjectID

from .avatar import load_circular_avatar
from .backdrop import build_coffee_backdrop
from .city_map import build_city_map_art
from .simulation_map import build_simulation_map, district_rects, LABELS
from .drawing import RGB, mix_color
from .gui import GuiManager
from .hidpi import interface_scale, logical_size
from .home_view import ActionSectionView, HomeView
from .painter import HudPainter
from .theme import PALETTE, Palette
from .tooltip import TooltipContent, draw_tooltip
from .typography import Typography

LOGGER = logging.getLogger(__name__)

ACTION_HEADER_HEIGHT = 28
ACTION_HEADER_GAP = 8
ACTION_GRID_GAP = 10

AVATAR_SIZE = 44
PROFILE_REGION_WIDTH = 306
MENU_BUTTON_SIZE = 40

TOP_INFO_WIDTHS = {
    "info.location": 224,
    "info.datetime": 136,
    "info.weather": 196,
    "info.days": 126,
}

SERVICE_ICONS = (
    "bolt",
    "water_drop",
    "telecom",
    "health",
    "food",
    "shield",
    "trash",
    "water",
)

WEATHER_ICONS = {
    "sunny": "sunny",
    "partly_cloudy": "partly_cloudy",
    "cloudy": "cloudy",
    "rainy": "umbrella",
}

_SERVICE_COUNT = 8
_SECTION_COUNT = 10


def format_clock(moment: datetime) -> tuple[str, str]:
    """Format a moment as ``MM/DD/YYYY`` and 12-hour ``HH:MM:SS AM/PM``."""

    return moment.strftime("%m/%d/%Y"), moment.strftime("%I:%M:%S %p")


@dataclass(frozen=True, slots=True)
class HomeLayout:
    """Top-level rectangles for the adaptive home-screen composition."""

    screen: pygame.Rect
    top_bar: pygame.Rect
    map_panel: pygame.Rect
    action_panel: pygame.Rect
    bottom_bar: pygame.Rect

    @classmethod
    def for_size(cls, width: int, height: int) -> HomeLayout:
        margin = 16
        gap = 10
        top_height = 80
        bottom_height = 96
        map_share = 0.60
        split_gap = 12

        screen = pygame.Rect(0, 0, width, height)
        top_bar = pygame.Rect(margin, margin, width - 2 * margin, top_height)
        bottom_bar = pygame.Rect(
            margin,
            height - margin - bottom_height,
            width - 2 * margin,
            bottom_height,
        )
        center_top = top_bar.bottom + gap
        center_height = bottom_bar.top - gap - center_top
        usable_width = width - 2 * margin - split_gap
        map_width = round(usable_width * map_share)

        return cls(
            screen=screen,
            top_bar=top_bar,
            map_panel=pygame.Rect(margin, center_top, map_width, center_height),
            action_panel=pygame.Rect(
                margin + map_width + split_gap,
                center_top,
                usable_width - map_width,
                center_height,
            ),
            bottom_bar=bottom_bar,
        )


class HomeScreen:
    """Builds and draws the home-screen mockup from a :class:`HomeView`."""

    def __init__(
        self,
        gui: GuiManager,
        view: HomeView,
        *,
        clock: Callable[[], datetime] = datetime.now,
        on_open_menu: Callable[[], None] | None = None,
        on_selection_changed: Callable[[str], bool] | None = None,
        on_time_control: Callable[[int | None], bool] | None = None,
        on_expand: Callable[[], None] | None = None,
    ) -> None:
        if len(view.sections) != _SECTION_COUNT:
            raise ValueError(
                "HomeScreen expects ten action sections for its adaptive tile grid."
            )
        if len(view.services) != _SERVICE_COUNT:
            raise ValueError("HomeScreen expects eight city services.")

        self._gui = gui
        self._manager = gui.manager
        self._view = view
        self._clock = clock
        self._on_open_menu = on_open_menu
        self._on_selection_changed = on_selection_changed
        self._on_time_control = on_time_control
        self._on_expand = on_expand
        self._controls_visible = True
        self._palette: Palette = PALETTE
        self._typography = Typography()
        self._ui_scale = interface_scale(self._manager.window_resolution)
        self._logical_size = logical_size(self._manager.window_resolution)
        if self._ui_scale <= 0:
            raise ValueError("HomeScreen requires a positive render scale.")
        self._layout = HomeLayout.for_size(*self._logical_size)
        self._selected_key = view.selected_section
        self._hovered_key: str | None = None
        self._mouse_position: tuple[int, int] | None = None

        avatar_size = max(1, round(AVATAR_SIZE * self._ui_scale))
        self._avatar = load_circular_avatar(view.profile.avatar_path, avatar_size)
        self._monogram = (
            self._make_monogram(view.profile.initials, avatar_size)
            if self._avatar is None
            else None
        )
        self._backdrop = build_coffee_backdrop(
            self._manager.window_resolution, self._palette
        )
        self._map_art = (build_simulation_map(view.city,self._layout.map_panel.size,self._ui_scale,self._typography,self._palette) if view.city is not None else build_city_map_art(self._layout.map_panel.size,self._ui_scale,self._typography,self._palette))
        self._map_scrim = self._build_map_scrim(
            (
                round(self._layout.map_panel.width * self._ui_scale),
                round(self._layout.map_panel.height * self._ui_scale),
            )
        )

        bar = self._layout.top_bar
        self._menu_rect = pygame.Rect(
            bar.right - 24 - MENU_BUTTON_SIZE,
            bar.centery - MENU_BUTTON_SIZE // 2,
            MENU_BUTTON_SIZE,
            MENU_BUTTON_SIZE,
        )

        self._action_inner = self._layout.action_panel.inflate(-28, -28)
        self._nav_rects, self._expand_rect = self._build_nav_rects()
        self._top_info_rects = self._build_top_info_rects()
        self._bottom_groups = self._build_bottom_groups()
        self._service_rects = self._build_service_rects()
        self._map_info_rect = pygame.Rect(
            self._layout.map_panel.right - 48,
            self._layout.map_panel.y + 14,
            34,
            34,
        )

        self._hover_zones = self._build_hover_zones()
        self._tooltips = self._build_tooltips()

        self._nav_buttons: dict[str, pygame_gui.elements.UIButton] = {}
        self._expand_button: pygame_gui.elements.UIButton | None = None
        self._menu_button: pygame_gui.elements.UIButton | None = None
        self._time_buttons = {}
        self._section_back_button = None
        self._section_back_rect = pygame.Rect(self._action_inner.x, self._action_inner.y, self._action_inner.width, 44)
        group=self._bottom_groups["time"]
        self._time_rects = {str(speed): pygame.Rect(group.x + 36*(index+1), group.y+25, 32, 32) for index,speed in enumerate((1,5,30,120))}
        self._time_rects["pause"] = pygame.Rect(group.x,group.y+25,32,32)
        self._build_controls()

    @property
    def selected_section_key(self) -> str:
        return self._selected_key

    @property
    def layout(self) -> HomeLayout:
        return self._layout

    @property
    def ui_scale(self) -> float:
        return self._ui_scale

    def process_event(self, event: pygame.event.Event) -> None:
        """Track pointer position and apply button presses for this screen."""

        if event.type == pygame.MOUSEMOTION:
            self._mouse_position = event.pos
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self._mouse_position = event.pos
            return
        if event.type in (pygame.WINDOWLEAVE, pygame.WINDOWFOCUSLOST):
            self._mouse_position = None
            return
        if event.type != pygame_gui.UI_BUTTON_PRESSED:
            return
        element = getattr(event, "ui_element", None)
        if element is self._menu_button:
            LOGGER.info("Menu button clicked.")
            if self._on_open_menu is not None:
                self._on_open_menu()
            return
        if element is self._expand_button:
            if self._on_expand is not None:
                self._on_expand()
            return
        if element is self._section_back_button:
            self.select_section("overview")
            return
        for key, button in self._time_buttons.items():
            if element is button:
                if self._on_time_control is not None:
                    self._on_time_control(None if key == "pause" else int(key))
                return
        for key, button in self._nav_buttons.items():
            if element is button:
                self.select_section(key)
                return

    def update(self, delta_time: float) -> None:
        """Presentation update; city/time stepping belongs to the controller."""

        del delta_time

    def set_controls_visible(self, visible: bool) -> None:
        """Enable or suspend the transparent pygame_gui hit targets."""

        self._controls_visible = visible
        for button in [self._menu_button,*self._time_buttons.values()]:
            (button.show if visible else button.hide)()
        for button in [self._expand_button,*self._nav_buttons.values()]:
            (button.show if visible and self._selected_key == "overview" else button.hide)()
        (self._section_back_button.show if visible and self._selected_key != "overview" else self._section_back_button.hide)()

    def clear_hover(self) -> None:
        """Dismiss any hover highlight or tooltip when leaving the screen."""

        self._mouse_position = None
        self._hovered_key = None

    def dispose(self) -> None:
        """Remove this screen's pygame_gui hit targets."""

        buttons = [self._menu_button, self._expand_button, self._section_back_button, *self._time_buttons.values(), *self._nav_buttons.values()]
        for button in buttons:
            if button is not None:
                button.kill()
        self._menu_button = None
        self._expand_button = None
        self._nav_buttons.clear()

    def select_section(self, key: str) -> None:
        """Toggle a department panel; government actions are not implemented."""

        if key not in (*self._nav_rects, "overview"):
            raise KeyError(key)
        if key == self._selected_key:
            key = "overview"

        if self._on_selection_changed is not None and not self._on_selection_changed(key):
            return
        previous = self._nav_buttons.get(self._selected_key)
        if previous is not None:
            previous.unselect()
        self._selected_key = key
        if key in self._nav_buttons:
            self._nav_buttons[key].select()
        self.set_controls_visible(self._controls_visible)
        LOGGER.info("Home action section selected: %s", key)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the HUD. pygame_gui's invisible hit targets are drawn afterward."""

        painter = HudPainter(
            surface,
            self._ui_scale,
            self._typography,
            self._palette,
        )
        mouse_logical = (
            (
                round(self._mouse_position[0] / self._ui_scale),
                round(self._mouse_position[1] / self._ui_scale),
            )
            if self._mouse_position is not None
            else None
        )
        self._hovered_key = (
            self._zone_at(mouse_logical) if mouse_logical is not None else None
        )

        surface.blit(self._backdrop, (0, 0))
        self._draw_top_bar(painter)
        self._draw_bottom_bar(painter)
        self._draw_map_panel(painter)
        self._draw_action_panel(painter)

        if self._hovered_key in self._tooltips and mouse_logical is not None:
            draw_tooltip(
                painter,
                self._tooltips[self._hovered_key],
                mouse_logical,
                self._logical_size,
            )

    # ------------------------------------------------------------------
    # Construction helpers
    # ------------------------------------------------------------------

    def _build_controls(self) -> None:
        hit_id = ObjectID(class_id="@hit_button")
        self._menu_button = pygame_gui.elements.UIButton(
            relative_rect=self._physical_rect(self._menu_rect),
            text="",
            manager=self._manager,
            object_id=hit_id,
        )

        for section in self._view.sections:
            self._nav_buttons[section.key] = pygame_gui.elements.UIButton(
                relative_rect=self._physical_rect(self._nav_rects[section.key]),
                text="",
                manager=self._manager,
                object_id=hit_id,
            )

        self._expand_button = pygame_gui.elements.UIButton(
            relative_rect=self._physical_rect(self._expand_rect),
            text="",
            manager=self._manager,
            object_id=hit_id,
        )
        if self._selected_key in self._nav_buttons:
            self._nav_buttons[self._selected_key].select()
        self._section_back_button = pygame_gui.elements.UIButton(relative_rect=self._physical_rect(self._section_back_rect),text="",manager=self._manager,object_id=hit_id)
        for key,rect in self._time_rects.items():
            self._time_buttons[key] = pygame_gui.elements.UIButton(relative_rect=self._physical_rect(rect),text="",manager=self._manager,object_id=hit_id)
        self.set_controls_visible(True)
        self.update_view(self._view)

    def _physical_rect(self, rect: pygame.Rect) -> pygame.Rect:
        return pygame.Rect(
            round(rect.x * self._ui_scale),
            round(rect.y * self._ui_scale),
            max(1, round(rect.width * self._ui_scale)),
            max(1, round(rect.height * self._ui_scale)),
        )

    def _build_nav_rects(self) -> tuple[dict[str, pygame.Rect], pygame.Rect]:
        self._nav_columns = 4 if self._action_inner.width >= 610 else 3
        rows = 12 // self._nav_columns
        tile_width = (self._action_inner.width - ACTION_GRID_GAP * (self._nav_columns - 1)) // self._nav_columns
        nav_top = self._action_inner.y + ACTION_HEADER_HEIGHT + ACTION_HEADER_GAP
        tile_height = min(80, (self._action_inner.bottom - nav_top - ACTION_GRID_GAP * (rows - 1)) // rows)
        rects = {}
        for index, section in enumerate(self._view.sections):
            row, column = divmod(index, self._nav_columns)
            rects[section.key] = pygame.Rect(self._action_inner.x + column * (tile_width + ACTION_GRID_GAP), nav_top + row * (tile_height + ACTION_GRID_GAP), tile_width, tile_height)
        row, column = divmod(len(self._view.sections), self._nav_columns)
        expand_rect = pygame.Rect(self._action_inner.x + column * (tile_width + ACTION_GRID_GAP), nav_top + row * (tile_height + ACTION_GRID_GAP), 2 * tile_width + ACTION_GRID_GAP, tile_height)
        detail_y = expand_rect.bottom + 12
        self._department_detail_rect = pygame.Rect(self._action_inner.x, detail_y, self._action_inner.width, max(0, self._action_inner.bottom - detail_y))
        return rects, expand_rect

    def _build_top_info_rects(self) -> dict[str, pygame.Rect]:
        bar = self._layout.top_bar
        content_left = bar.x + 24
        available = self._menu_rect.x - 24 - content_left
        remaining = available - PROFILE_REGION_WIDTH - sum(TOP_INFO_WIDTHS.values())
        gap = max(12, remaining // len(TOP_INFO_WIDTHS))

        rects: dict[str, pygame.Rect] = {}
        previous_end = content_left + PROFILE_REGION_WIDTH
        for key, width in TOP_INFO_WIDTHS.items():
            group_x = previous_end + gap
            rects[key] = pygame.Rect(group_x, bar.y + 8, width, bar.height - 16)
            previous_end = group_x + width
        return rects

    def _build_bottom_groups(self) -> dict[str, pygame.Rect]:
        bar = self._layout.bottom_bar
        inner = pygame.Rect(bar.x + 24, bar.y + 12, bar.width - 48, bar.height - 24)
        gap = 16
        cash_width = 148
        population_width = 104
        approval_width = 104
        time_width = 196
        services_width = (
            inner.width
            - cash_width
            - population_width
            - approval_width
            - time_width
            - 4 * gap
        )

        cash = pygame.Rect(inner.x, inner.y, cash_width, inner.height)
        services = pygame.Rect(
            cash.right + gap, inner.y, services_width, inner.height
        )
        population = pygame.Rect(
            services.right + gap, inner.y, population_width, inner.height
        )
        approval = pygame.Rect(
            population.right + gap, inner.y, approval_width, inner.height
        )
        return {
            "cash": cash,
            "services": services,
            "population": population,
            "approval": approval,
            "time": pygame.Rect(approval.right+gap,inner.y,time_width,inner.height),
        }

    def _build_service_rects(self) -> list[pygame.Rect]:
        services = self._bottom_groups["services"]
        rects = []
        for index in range(_SERVICE_COUNT):
            left = round(index * services.width / _SERVICE_COUNT)
            right = round((index + 1) * services.width / _SERVICE_COUNT)
            rects.append(
                pygame.Rect(
                    services.x + left,
                    services.y,
                    right - left,
                    services.height,
                )
            )
        return rects

    def _build_hover_zones(self) -> tuple[tuple[str, pygame.Rect], ...]:
        zones: list[tuple[str, pygame.Rect]] = []
        zones.extend(self._top_info_rects.items())
        zones.append(("menu", self._menu_rect.inflate(6, 6)))
        zones.append(("map.info", self._map_info_rect.inflate(4, 4)))
        zones.extend(
            (f"tile.{section.key}", self._nav_rects[section.key])
            for section in self._view.sections
        )
        zones.append(("tile.expand", self._expand_rect))
        if self._view.city is not None:
            zones.extend((f"district.{i}",r.move(self._layout.map_panel.topleft)) for i,r in enumerate(district_rects(self._layout.map_panel.size)))
        zones.append(("stat.cash", self._bottom_groups["cash"]))
        zones.extend(
            (f"service.{index}", rect)
            for index, rect in enumerate(self._service_rects)
        )
        zones.append(("stat.population", self._bottom_groups["population"]))
        zones.append(("stat.approval", self._bottom_groups["approval"]))
        return tuple(zones)

    def _zone_at(self, position: tuple[int, int]) -> str | None:
        for key, rect in self._hover_zones:
            if key.startswith("tile.") and self._selected_key != "overview":
                continue
            if rect.collidepoint(position):
                return key
        return None

    def _build_tooltips(self) -> dict[str, TooltipContent]:
        view = self._view
        services = {
            f"service.{index}": TooltipContent(
                title=service.label,
                body=(f"{service.percent}% availability.",),
                icon=SERVICE_ICONS[index],
            )
            for index, service in enumerate(view.services)
        }
        tiles = {
            f"tile.{section.key}": TooltipContent(
                title=section.title,
                body=(),
                icon=section.icon,
            )
            for section in view.sections
        }

        tooltips: dict[str, TooltipContent] = {
            "info.location": TooltipContent(
                title="Location",
                body=("The barangay or city you are governing.",),
                icon="location",
            ),
            "info.datetime": TooltipContent(
                title="Date & time",
                body=("Simulation calendar. Normal speed: one game minute per real second.",),
                icon="calendar",
            ),
            "info.weather": TooltipContent(
                title="Weather",
                body=(
                    f"Conditions in {view.place.name}.",
                    f"Humidity {view.weather.humidity_percent}%.",
                ),
                icon=WEATHER_ICONS[view.weather.icon],
            ),
            "info.days": TooltipContent(
                title="Days in office",
                body=(
                    f"{view.days_in_office} days since {view.taken_office_label}.",
                ),
                icon="hourglass",
            ),
            "menu": TooltipContent(
                title="Menu",
                body=("Open the pause and settings menu.",),
                icon="menu",
            ),
            "map.info": TooltipContent(
                title="Illustrative map",
                body=(
                    "A drawn placeholder for the map view.",
                    "Map generation and geodata are not connected yet.",
                ),
                icon="info",
            ),
            "stat.cash": TooltipContent(
                title="Liquid cash",
                body=(
                    f"{view.liquid_cash.amount} available to your administration.",
                    f"{view.liquid_cash.period_change}.",
                ),
                icon="cash",
            ),
            "stat.population": TooltipContent(
                title="Population",
                body=(
                    f"{view.population.total} residents.",
                    f"Density {view.population.density}. "
                    f"Growth {view.population.growth}.",
                ),
                icon="population",
            ),
            "stat.approval": TooltipContent(
                title="Approval rating",
                body=(
                    f"{view.approval.percent}% of residents approve.",
                    f"{view.approval.trend}.",
                ),
                icon="approval",
            ),
            "tile.expand": TooltipContent(title="Departments",body=(),icon="expand"),
        }
        tooltips.update(services)
        tooltips.update(tiles)
        return tooltips

    # ------------------------------------------------------------------
    # Shared drawing helpers
    # ------------------------------------------------------------------

    def _draw_group_text(
        self,
        painter: HudPainter,
        x: int,
        center_y: int,
        lines: tuple[tuple[str, int, RGB, bool], ...],
        max_width: int,
        *,
        cache_lines: bool = True,
    ) -> None:
        entries: list[tuple[str, int, RGB, bool, int]] = []
        for text, size, color, bold in lines:
            fitted = painter.ellipsize(text, size, max_width, bold=bold)
            _, height = painter.measure(fitted, size, bold=bold)
            entries.append((fitted, size, color, bold, height))
        total_height = sum(height for *_, height in entries) + 2 * (len(entries) - 1)
        y = center_y - total_height // 2
        for text, size, color, bold, height in entries:
            painter.text(
                text,
                size,
                color,
                (x, y),
                bold=bold,
                cache=cache_lines,
            )
            y += height + 2

    # ------------------------------------------------------------------
    # Top bar
    # ------------------------------------------------------------------

    def _info_group_specs(
        self,
    ) -> list[tuple[str, str, tuple[tuple[str, int, RGB, bool], ...], int]]:
        palette = self._palette
        view = self._view
        date_text, time_text = format_clock(self._view.game_time or self._clock())
        weather_icon = WEATHER_ICONS[view.weather.icon]
        return [
            (
                "info.location",
                "location",
                (
                    (view.place.name, 16, palette.text, True),
                    (view.place.region, 11, palette.text_secondary, False),
                ),
                TOP_INFO_WIDTHS["info.location"],
            ),
            (
                "info.datetime",
                "calendar",
                (
                    (date_text, 13, palette.text, True),
                    (time_text, 13, palette.text, True),
                ),
                TOP_INFO_WIDTHS["info.datetime"],
            ),
            (
                "info.weather",
                weather_icon,
                (
                    (
                        f"{view.weather.temperature_c}°C | {view.weather.condition}",
                        13,
                        palette.text,
                        True,
                    ),
                    (
                        f"Humidity {view.weather.humidity_percent}%",
                        11,
                        palette.text_secondary,
                        False,
                    ),
                ),
                TOP_INFO_WIDTHS["info.weather"],
            ),
            (
                "info.days",
                "hourglass",
                (
                    (f"{view.days_in_office}", 22, palette.accent, True),
                    (
                        f"since {view.taken_office_label}",
                        10,
                        palette.text_secondary,
                        False,
                    ),
                ),
                TOP_INFO_WIDTHS["info.days"],
            ),
        ]

    def _draw_top_bar(self, painter: HudPainter) -> None:
        palette = self._palette
        bar = self._layout.top_bar
        painter.panel(
            bar,
            fill=palette.top_bar,
            border=palette.card_border,
            radius=24,
            shadow=True,
            shadow_strength=0.35,
        )

        avatar_rect = pygame.Rect(
            bar.x + 24,
            bar.centery - AVATAR_SIZE // 2,
            AVATAR_SIZE,
            AVATAR_SIZE,
        )
        avatar = self._avatar or self._monogram
        if avatar is not None:
            painter.blit(avatar, avatar_rect.topleft)
        painter.circle(
            avatar_rect.center,
            AVATAR_SIZE // 2,
            palette.card_border,
            width=1,
        )

        name_x = avatar_rect.right + 16
        name = painter.ellipsize(
            self._view.profile.name, 16, PROFILE_REGION_WIDTH - AVATAR_SIZE - 16, bold=True
        )
        position = painter.ellipsize(
            self._view.profile.position,
            10,
            PROFILE_REGION_WIDTH - AVATAR_SIZE - 16,
        )
        _, name_height = painter.measure(name, 16, bold=True)
        _, position_height = painter.measure(position, 10)
        profile_height = name_height + 4 + position_height
        profile_top = bar.centery - profile_height // 2
        painter.text(name, 16, palette.text, (name_x, profile_top), bold=True)
        painter.text(
            position,
            10,
            palette.accent,
            (name_x, profile_top + name_height + 4),
        )

        for key, icon, lines, width in self._info_group_specs():
            rect = self._top_info_rects[key]
            hovered = self._hovered_key == key
            painter.icon(
                icon,
                22,
                palette.accent_hover if hovered else palette.accent,
                (rect.x + 11, rect.centery),
                "center",
            )
            self._draw_group_text(
                painter,
                rect.x + 32,
                rect.centery,
                lines,
                width - 32,
                cache_lines=key != "info.datetime",
            )

        center = self._menu_rect.center
        if self._hovered_key == "menu":
            painter.circle(center, MENU_BUTTON_SIZE // 2, palette.card_soft)
        painter.icon(
            "menu",
            22,
            palette.accent_hover if self._hovered_key == "menu" else palette.accent,
            center,
            "center",
        )

    # ------------------------------------------------------------------
    # Bottom bar
    # ------------------------------------------------------------------

    def _draw_bottom_bar(self, painter: HudPainter) -> None:
        palette = self._palette
        bar = self._layout.bottom_bar
        painter.panel(
            bar,
            fill=palette.bottom_bar,
            border=palette.card_border,
            radius=24,
            shadow=True,
            shadow_strength=0.35,
        )

        groups = self._bottom_groups
        divider_height = 44
        for left_key, right_key in (
            ("cash", "services"),
            ("services", "population"),
            ("population", "approval"),
        ):
            divider_x = groups[left_key].right + 12
            painter.line(
                (divider_x, bar.centery - divider_height // 2),
                (divider_x, bar.centery + divider_height // 2),
                palette.divider,
            )

        self._draw_cash_group(painter, groups["cash"])
        self._draw_services_group(painter, groups["services"])
        self._draw_population_group(painter, groups["population"])
        self._draw_approval_group(painter, groups["approval"])
        self._draw_time_controls(painter, groups["time"])

    def _draw_icon_stat(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        *,
        icon: str,
        lines: tuple[tuple[str, int, RGB, bool], ...],
        icon_color: RGB,
    ) -> None:
        palette = self._palette
        painter.icon(icon, 20, icon_color, (rect.x + 12, rect.centery), "center")
        self._draw_group_text(
            painter,
            rect.x + 34,
            rect.centery,
            lines,
            rect.width - 38,
        )

    def _draw_cash_group(self, painter: HudPainter, rect: pygame.Rect) -> None:
        palette = self._palette
        cash = self._view.liquid_cash
        self._draw_icon_stat(
            painter,
            rect,
            icon="cash",
            lines=(
                (cash.amount, 16, palette.text, True),
                (
                    cash.period_change,
                    10,
                    palette.sage if cash.trend_up else palette.coral,
                    False,
                ),
            ),
            icon_color=palette.accent,
        )

    def _draw_services_group(self, painter: HudPainter, rect: pygame.Rect) -> None:
        palette = self._palette
        del rect
        for index, (service, tile) in enumerate(
            zip(self._view.services, self._service_rects)
        ):
            color = self._service_color(service.percent)
            percent = f"{service.percent}%"
            _, percent_height = painter.measure(percent, 12, bold=True)
            block_height = 20 + 3 + percent_height + 4 + 3
            top = tile.centery - block_height // 2

            if self._hovered_key == f"service.{index}":
                painter.translucent_rect(
                    tile.inflate(-4, -8),
                    palette.card_soft,
                    180,
                    radius=12,
                )

            painter.icon(
                SERVICE_ICONS[index],
                20,
                color,
                (tile.centerx, top + 10),
                "center",
            )
            painter.text(
                percent,
                12,
                palette.text,
                (tile.centerx, top + 23 + percent_height // 2),
                "center",
                bold=True,
            )
            painter.bar(
                pygame.Rect(tile.centerx - 21, top + 27 + percent_height, 42, 3),
                service.percent / 100,
                color,
                palette.track,
            )

    def _draw_population_group(self, painter: HudPainter, rect: pygame.Rect) -> None:
        palette = self._palette
        population = self._view.population
        self._draw_icon_stat(
            painter,
            rect,
            icon="population",
            lines=(
                (population.total, 16, palette.text, True),
                (
                    population.growth,
                    10,
                    palette.sage if population.growth_up else palette.coral,
                    False,
                ),
            ),
            icon_color=palette.accent,
        )

    def _draw_approval_group(self, painter: HudPainter, rect: pygame.Rect) -> None:
        palette = self._palette
        approval = self._view.approval
        self._draw_icon_stat(
            painter,
            rect,
            icon="approval",
            lines=(
                (f"{approval.percent}%", 16, palette.text, True),
                (
                    approval.trend,
                    10,
                    palette.sage if approval.trend_up else palette.coral,
                    False,
                ),
            ),
            icon_color=self._approval_color(approval.percent),
        )

    # ------------------------------------------------------------------
    # Map panel
    # ------------------------------------------------------------------

    def _draw_map_panel(self, painter: HudPainter) -> None:
        palette = self._palette
        panel = self._layout.map_panel
        painter.panel(
            panel,
            fill=palette.map_land,
            border=palette.map_road,
            radius=24,
            shadow=True,
            shadow_strength=0.35,
        )
        painter.blit_rounded(self._map_art, panel.topleft, 23)
        painter.blit_rounded(self._map_scrim, panel.topleft, 23)
        painter.draw_rect(panel, palette.map_road, width=1, radius=24)

        title_x = panel.x + 48
        painter.icon(
            "location",
            22,
            palette.map_accent,
            (panel.x + 34, panel.y + 32),
            "center",
        )
        painter.text(
            self._visible_place_title(panel.width),
            24,
            palette.map_label,
            (title_x, panel.y + 14),
            bold=True,
        )
        painter.text(
            self._view.place.region,
            11,
            palette.map_label_muted,
            (title_x, panel.y + 49),
        )

        info_center = self._map_info_rect.center
        if self._hovered_key == "map.info":
            painter.alpha_circle(info_center, 17, palette.map_accent, 65)
        painter.icon(
            "info",
            20,
            palette.map_accent if self._hovered_key == "map.info" else palette.map_label_muted,
            info_center,
            "center",
        )

        self._draw_map_legend(painter, panel)

    def _draw_map_legend(self, painter: HudPainter, panel: pygame.Rect) -> None:
        palette = self._palette
        entries = (
            ("District", (98, 82, 69)),
            ("Open space", palette.map_park_bright),
            ("Water", (58, 108, 126)),
            ("Road", palette.map_road_light),
        )
        if self._view.city is not None:
            entries=(("Households",palette.map_park_bright),("Businesses",palette.gold),("Public facilities",palette.map_accent))
        x = panel.x + 24
        y = panel.bottom - 24
        for index, (label, color) in enumerate(entries):
            painter.circle((x + 3, y), 3, color)
            x += 12
            painter.text(
                label,
                10,
                palette.map_label_muted,
                (x, y),
                "midleft",
            )
            width, _ = painter.measure(label, 10)
            x += width + (18 if index < len(entries) - 1 else 0)

    def _visible_place_title(self, max_width: int) -> str:
        return self._typography.ellipsize(
            self._view.place.name, 24, max_width - 72, bold=True
        )

    def _build_map_scrim(self, size: tuple[int, int]) -> pygame.Surface:
        width, height = size
        scrim = pygame.Surface(size, pygame.SRCALPHA)
        top_height = min(round(96 * self._ui_scale), height)
        for y in range(top_height):
            progress = y / max(1, top_height - 1)
            alpha = round(190 * (1.0 - progress) ** 1.7)
            pygame.draw.line(scrim, (17, 13, 11, alpha), (0, y), (width, y))

        legend_height = min(round(64 * self._ui_scale), height)
        for offset in range(legend_height):
            progress = offset / max(1, legend_height - 1)
            alpha = round(160 * progress**1.6)
            y = height - 1 - offset
            pygame.draw.line(scrim, (17, 13, 11, alpha), (0, y), (width, y))
        return scrim

    # ------------------------------------------------------------------
    # Action panel
    # ------------------------------------------------------------------

    def _draw_action_panel(self, painter: HudPainter) -> None:
        palette = self._palette
        panel = self._layout.action_panel
        painter.panel(
            panel,
            fill=palette.panel,
            border=palette.card_border,
            radius=24,
            shadow=True,
            shadow_strength=0.35,
        )

        if self._selected_key != "overview":
            section = self._view.section_for(self._selected_key)
            painter.icon("arrow_back",22,palette.accent,(self._section_back_rect.x+14,self._section_back_rect.centery),"center")
            painter.text(painter.ellipsize(section.title,18,self._section_back_rect.width-50,bold=True),18,palette.text,(self._section_back_rect.x+40,self._section_back_rect.centery),"midleft",bold=True)
            return
        header_center = self._action_inner.y + ACTION_HEADER_HEIGHT // 2
        painter.icon(
            "grid",
            18,
            palette.accent,
            (self._action_inner.x + 9, header_center),
            "center",
        )
        painter.text(
            "Action Center",
            18,
            palette.text,
            (self._action_inner.x + 26, header_center),
            "midleft",
            bold=True,
        )

        for item in self._view.sections:
            self._draw_action_tile(painter, self._nav_rects[item.key], item)
        self._draw_expand_tile(painter, self._expand_rect)

    def _draw_action_tile(
        self,
        painter: HudPainter,
        rect: pygame.Rect,
        section: ActionSectionView,
    ) -> None:
        palette = self._palette
        selected = section.key == self._selected_key
        hovered = self._hovered_key == f"tile.{section.key}"

        if selected:
            fill = palette.selected_hover if hovered else palette.selected
            border = palette.accent
            icon_color = palette.selected_text
            label_color = palette.selected_text
        elif hovered:
            fill = palette.card_raised
            border = palette.accent
            icon_color = palette.accent_hover
            label_color = palette.text
        else:
            fill = palette.card
            border = palette.card_border
            icon_color = palette.accent
            label_color = palette.text_secondary

        painter.panel(rect, fill=fill, border=border, radius=16)

        label_lines = [
            painter.ellipsize(line, 11, rect.width - 8, bold=True)
            for line in section.short_label.split("\n")
        ]
        label_heights = [
            painter.measure(line, 11, bold=True)[1] for line in label_lines
        ]
        label_block = sum(label_heights) + 2 * max(0, len(label_lines) - 1)
        block_height = 24 + 5 + label_block
        top = rect.centery - block_height // 2

        painter.icon(
            section.icon,
            24,
            icon_color,
            (rect.centerx, top + 12),
            "center",
        )
        label_y = top + 29
        for line, line_height in zip(label_lines, label_heights):
            painter.text(
                line,
                11,
                label_color,
                (rect.centerx, label_y),
                "midtop",
                bold=True,
            )
            label_y += line_height + 2

    def _draw_expand_tile(self, painter: HudPainter, rect: pygame.Rect) -> None:
        palette = self._palette
        hovered = self._hovered_key == "tile.expand"
        painter.panel(
            rect,
            fill=palette.card_raised if hovered else palette.card_soft,
            border=palette.accent if hovered else palette.card_border,
            radius=16,
        )
        label = "Expand"
        label_width, _ = painter.measure(label, 11, bold=True)
        total_width = 22 + 8 + label_width
        left = rect.centerx - total_width // 2
        painter.icon(
            "expand",
            22,
            palette.accent_hover if hovered else palette.accent,
            (left + 11, rect.centery),
            "center",
        )
        painter.text(
            label,
            11,
            palette.text if hovered else palette.text_secondary,
            (left + 30, rect.centery),
            "midleft",
            bold=True,
        )

    # ------------------------------------------------------------------
    # Shared helpers and colour logic
    # ------------------------------------------------------------------

    def _make_monogram(self, initials: str, size: int) -> pygame.Surface:
        palette = self._palette
        supersample = 2
        layer_size = size * supersample
        layer = pygame.Surface((layer_size, layer_size), pygame.SRCALPHA)
        for y in range(layer_size):
            color = mix_color(
                palette.avatar_dark,
                palette.avatar_light,
                y / max(1, layer_size - 1),
            )
            pygame.draw.line(layer, color, (0, y), (layer_size, y))

        mask = pygame.Surface((layer_size, layer_size), pygame.SRCALPHA)
        pygame.draw.circle(
            mask,
            (0, 0, 0, 255),
            (layer_size // 2, layer_size // 2),
            layer_size // 2,
        )
        layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        avatar = pygame.transform.smoothscale(layer, (size, size))

        monogram = self._typography.render(
            initials,
            max(1, round(22 * self._ui_scale)),
            palette.selected_text,
            bold=True,
        )
        avatar.blit(monogram, monogram.get_rect(center=(size // 2, size // 2)))
        return avatar

    def _service_color(self, percent: int) -> RGB:
        if percent >= 85:
            return self._palette.sage
        if percent >= 65:
            return self._palette.gold
        return self._palette.coral

    def _approval_color(self, percent: int) -> RGB:
        if percent >= 65:
            return self._palette.sage
        if percent >= 50:
            return self._palette.gold
        return self._palette.coral

    def update_view(self, view: HomeView) -> None:
        """Refresh live statistics without rebuilding maps or hit targets."""
        self._view = view
        self._tooltips = self._build_tooltips()
        if view.city is not None:
            city=view.city
            for district,name in enumerate(city.districts):
                residents=sum(g.households*g.members for g in city.households if g.district==district)
                homes=sum(g.households for g in city.households if g.district==district)
                facilities=tuple(f"{LABELS[f.kind][0]}: {f.count} | condition {f.condition:.0f}%" for f in city.facilities if f.district==district)
                self._tooltips[f"district.{district}"]=TooltipContent(title=name,body=(f"{residents:,} residents | {homes:,} households",*facilities),icon="location_city")
        if view.city_summary:
            self._tooltips["map.info"] = TooltipContent(title="City overview",body=view.city_summary,icon="info")
            self._tooltips["stat.cash"] = TooltipContent(title="City treasury",body=(f"Cash reserves PHP {view.city.cash_cents/100:,.2f}",*view.city_summary[1:3],f"Net cashflow PHP {(view.city.daily_income_cents-view.city.daily_expense_cents)/100:+,.2f} / day"),icon="cash")

    def _draw_time_controls(self,painter,rect):
        palette=self._palette
        label="Paused" if self._view.time_paused else f"{self._view.time_speed} min / sec"
        painter.text(label,10,palette.text_secondary,(rect.x,rect.y+2),bold=True)
        for key,button in self._time_rects.items():
            active=self._view.time_paused if key=="pause" else (not self._view.time_paused and int(key)==self._view.time_speed)
            painter.panel(button,fill=palette.selected if active else palette.card,border=palette.accent if active else palette.card_border,radius=8)
            color=palette.selected_text if active else palette.text
            if key=="pause":
                painter.icon("play" if self._view.time_paused else "pause",15,color,button.center,"center")
            else:
                painter.text(key+"x",9,color,button.center,"center",bold=True)
