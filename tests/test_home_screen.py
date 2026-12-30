from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

import pygame
import pygame_gui
import pytest
from PIL import Image

from philippine_governance_simulator.ui import (
    PALETTE,
    GuiManager,
    HomeLayout,
    HomeScreen,
    build_gui_theme,
    build_preview_home_view,
    format_clock,
)
from philippine_governance_simulator.ui.home_screen import TOP_INFO_WIDTHS

FIXED_NOW = datetime(2026, 12, 30, 18, 42, 15)


@pytest.fixture
def home_ui():
    pygame.init()
    managers = []

    def create(view=None, *, scale: float = 1.0, on_open_menu=None):
        screen_size = (round(1280 * scale), round(720 * scale))
        screen = pygame.display.set_mode(screen_size)
        gui = GuiManager(screen_size, theme=build_gui_theme(ui_scale=scale))
        home = HomeScreen(
            gui,
            view or replace(build_preview_home_view(date(2026, 12, 30)),selected_section="overview"),
            clock=lambda: FIXED_NOW,
            on_open_menu=on_open_menu,
        )
        managers.append(gui)
        return gui, home, screen

    yield create
    for gui in managers:
        gui.close()
    pygame.quit()


def test_clock_formats_date_and_12_hour_time() -> None:
    assert format_clock(FIXED_NOW) == ("12/30/2026", "06:42:15 PM")
    assert format_clock(datetime(2026, 1, 2, 0, 4, 5)) == ("01/02/2026", "12:04:05 AM")


def test_layout_splits_the_center_sixty_forty() -> None:
    layout = HomeLayout.for_size(1280, 720)

    assert layout.top_bar.top == 16
    assert layout.top_bar.height == 80
    assert layout.bottom_bar.height == 96
    assert layout.bottom_bar.bottom == 704
    assert layout.map_panel.width == 742
    assert layout.action_panel.width == 494
    assert layout.map_panel.height == 492
    assert layout.map_panel.width / (
        layout.map_panel.width + layout.action_panel.width
    ) == pytest.approx(0.6, abs=0.001)


def test_builds_tiles_for_all_sections(home_ui) -> None:
    _, home, _ = home_ui()

    expected_keys = [
        "mayor",
        "finance",
        "planning",
        "engineering",
        "health",
        "agriculture",
        "disaster",
        "human_resources",
        "legislative",
        "audit",
    ]
    assert list(home._nav_buttons) == expected_keys
    assert home.selected_section_key == "overview"
    assert not home._nav_buttons["mayor"].is_selected
    assert not home._nav_buttons["finance"].is_selected
    assert home._menu_button is not None
    assert home._expand_button is not None
    assert home._layout.top_bar.contains(home._menu_rect)
    assert all(
        home._layout.action_panel.contains(rect) for rect in home._nav_rects.values()
    )
    assert home._layout.action_panel.contains(home._expand_rect)


def test_expand_tile_spans_two_columns(home_ui) -> None:
    _, home, _ = home_ui()
    audit = home._nav_rects["audit"]
    expand = home._expand_rect

    assert expand.top == audit.top
    assert expand.height == audit.height
    assert expand.left > audit.left
    assert expand.width == pytest.approx(2 * audit.width + 10, abs=1)


def test_selecting_sections_swaps_the_active_tile(home_ui) -> None:
    _, home, _ = home_ui()

    for key in home._nav_buttons:
        home.select_section(key)
        assert home.selected_section_key == key
        assert home._nav_buttons[key].is_selected
        assert sum(button.is_selected for button in home._nav_buttons.values()) == 1

    with pytest.raises(KeyError):
        home.select_section("unknown")


def test_navigation_button_event_selects_its_section(home_ui) -> None:
    _, home, _ = home_ui()
    event = pygame.event.Event(
        pygame_gui.UI_BUTTON_PRESSED,
        ui_element=home._nav_buttons["finance"],
    )

    home.process_event(event)

    assert home.selected_section_key == "finance"


def test_menu_button_press_notifies_the_game(home_ui) -> None:
    opened = []
    _, home, _ = home_ui(on_open_menu=lambda: opened.append(True))
    event = pygame.event.Event(
        pygame_gui.UI_BUTTON_PRESSED,
        ui_element=home._menu_button,
    )

    home.process_event(event)

    assert opened == [True]


def test_top_bar_fits_the_longest_generated_place_names(home_ui) -> None:
    _, home, _ = home_ui()

    for name in (
        "Barangay San Roque",
        "Barangay Poblacion",
        "Northern Cordillera",
        "Southern Highlands",
    ):
        width, _ = home._typography.measure(name, 18, bold=True)
        assert width <= TOP_INFO_WIDTHS["info.location"] - 32


def test_controls_can_be_hidden_while_another_screen_is_active(home_ui) -> None:
    _, home, _ = home_ui()

    home.set_controls_visible(False)

    assert not home._menu_button.visible
    assert not home._expand_button.visible
    assert all(not button.visible for button in home._nav_buttons.values())

    home.set_controls_visible(True)

    assert home._menu_button.visible
    assert home._expand_button.visible
    assert all(button.visible for button in home._nav_buttons.values())


def test_hover_zones_cover_icons_and_tiles(home_ui) -> None:
    _, home, _ = home_ui()

    assert home._zone_at(home._nav_rects["mayor"].center) == "tile.mayor"
    assert home._zone_at(home._nav_rects["engineering"].center) == "tile.engineering"
    assert home._zone_at(home._expand_rect.center) == "tile.expand"
    assert home._zone_at(home._menu_rect.center) == "menu"
    assert home._zone_at(home._top_info_rects["info.weather"].center) == "info.weather"
    assert home._zone_at(home._top_info_rects["info.days"].center) == "info.days"
    assert home._zone_at(home._bottom_groups["cash"].center) == "stat.cash"
    assert home._zone_at(home._top_info_rects["info.location"].center) == "info.location"
    assert home._zone_at(home._service_rects[0].center) == "service.0"
    assert home._zone_at(home._bottom_groups["approval"].center) == "stat.approval"
    assert home._zone_at(home._map_info_rect.center) == "map.info"
    assert home._zone_at(home._layout.map_panel.center) is None


def test_every_hover_zone_has_tooltip_content(home_ui) -> None:
    _, home, _ = home_ui()

    assert set(home._tooltips) == {key for key, _ in home._hover_zones}
    assert home._tooltips["tile.mayor"].title == "Mayor's Office"
    assert home._tooltips["tile.legislative"].title == "Legislative & Political Affairs"
    assert home._tooltips["service.0"].title == "Energy"
    assert home._tooltips["menu"].icon == "menu"
    assert home._tooltips["menu"].title == "Menu"
    assert home._tooltips["tile.audit"].body == ()


def test_mouse_motion_drives_hover_and_tooltips(home_ui) -> None:
    gui, home, screen = home_ui()
    cursor = home._top_info_rects["info.weather"].center
    home.process_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            pos=cursor,
            rel=(0, 0),
            buttons=(0, 0, 0),
        )
    )

    screen.fill((0, 0, 0))
    home.draw(screen)
    gui.update(0.016)
    gui.draw(screen)

    assert home._hovered_key == "info.weather"

    home.process_event(pygame.event.Event(pygame.WINDOWLEAVE))
    home.draw(screen)
    assert home._hovered_key is None


def test_draw_renders_the_hud_and_selected_tile(home_ui) -> None:
    gui, home, screen = home_ui()

    screen.fill((0, 0, 0))
    home.draw(screen)
    gui.update(0.016)
    gui.draw(screen)

    assert tuple(screen.get_at((100, 100)))[:3] != (0, 0, 0)
    assert tuple(screen.get_at((640, 360)))[:3] != (0, 0, 0)
    assert tuple(screen.get_at((640, 680)))[:3] != (0, 0, 0)

    nav_rect = home._nav_rects["mayor"]
    assert tuple(screen.get_at((nav_rect.x + 5, nav_rect.centery)))[:3] == PALETTE.card


def test_high_dpi_scale_renders_physical_pixels(home_ui) -> None:
    gui, home, screen = home_ui(scale=2.0)

    assert home.ui_scale == pytest.approx(2.0)
    assert screen.get_size() == (2560, 1440)
    logical_nav = home._nav_rects["mayor"]
    assert home._nav_buttons["mayor"].rect == pygame.Rect(
        logical_nav.x * 2,
        logical_nav.y * 2,
        logical_nav.width * 2,
        logical_nav.height * 2,
    )

    screen.fill((0, 0, 0))
    home.draw(screen)
    gui.update(0.016)
    gui.draw(screen)

    point = (logical_nav.x * 2 + 10, logical_nav.centery * 2)
    assert tuple(screen.get_at(point))[:3] == PALETTE.card


def test_custom_avatar_path_is_loaded(home_ui, tmp_path: Path) -> None:
    image_path = tmp_path / "leader.png"
    Image.new("RGB", (96, 96), (200, 120, 60)).save(image_path)
    view = build_preview_home_view(date(2026, 12, 30))
    view = replace(view, profile=replace(view.profile, avatar_path=image_path))

    _, home, _ = home_ui(view)

    assert home._avatar is not None
    assert home._avatar.get_size() == (44, 44)
    assert home._avatar.get_at((0, 0)).a == 0


def test_home_chrome_leaves_more_space_for_map_and_compact_actions(home_ui):
    _,home,_ = home_ui()
    assert home.layout.top_bar.height + home.layout.bottom_bar.height == 176
    assert home.layout.map_panel.height >= 490
    assert home._nav_columns == 3
    assert min(rect.width for rect in home._nav_rects.values()) >= 140
    assert all(60 <= rect.height <= 80 for rect in home._nav_rects.values())
    assert home._department_detail_rect.height >= 56
    assert home.layout.action_panel.contains(home._department_detail_rect)
    rects = [*home._nav_rects.values(), home._expand_rect]
    assert not any(a.colliderect(b) for index,a in enumerate(rects) for b in rects[index+1:])
