from __future__ import annotations

import pygame
import pytest

from philippine_governance_simulator.settings import GameSettings
from philippine_governance_simulator.ui import MenuScreen


@pytest.fixture
def menu_factory():
    pygame.init()
    created = []

    def create(settings: GameSettings | None = None, size=(1280, 720), **kwargs):
        screen = pygame.display.set_mode(size)
        changed = []
        closed = []
        quit_requested = []
        menu = MenuScreen(
            size,
            settings or GameSettings(),
            on_settings_changed=changed.append,
            on_close=lambda: closed.append(True),
            on_quit=lambda: quit_requested.append(True),
            **kwargs,
        )
        created.append(menu)
        return menu, screen, changed, closed, quit_requested

    yield create
    pygame.quit()


def press(menu: MenuScreen, key: int, mod: int = 0) -> None:
    menu.process_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod))


def click(menu: MenuScreen, position: tuple[int, int]) -> None:
    menu.process_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            pos=position,
            rel=(0, 0),
            buttons=(0, 0, 0),
        )
    )
    menu.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1)
    )
    menu.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)
    )


def test_opens_on_game_settings(menu_factory) -> None:
    menu, _, _, _, _ = menu_factory()

    assert menu.active_tab.key == "game"
    assert [tab.key for tab in menu._tabs] == [
        "game",
        "display",
        "controls",
        "languages",
    ]
    assert menu._paused is True
    assert menu._row_index == 0
    assert menu.settings == GameSettings()
    assert menu.capturing_key is False
    assert menu.confirming_quit is False


def test_keyboard_moves_rows_and_switches_tabs(menu_factory) -> None:
    menu, _, _, _, _ = menu_factory()

    press(menu, pygame.K_UP)
    assert menu._row_index == len(menu.active_tab.rows)-1
    press(menu, pygame.K_DOWN)
    assert menu._row_index == 0

    press(menu, pygame.K_TAB)
    assert menu.active_tab.key == "display"
    assert menu._row_index == 0

    press(menu, pygame.K_TAB)
    assert menu.active_tab.key == "controls"

    press(menu, pygame.K_TAB)
    assert menu.active_tab.key == "languages"

    press(menu, pygame.K_TAB, pygame.KMOD_SHIFT)
    assert menu.active_tab.key == "controls"


def test_keyboard_toggles_and_choices_change_settings(menu_factory) -> None:
    menu, _, changed, _, _ = menu_factory()

    press(menu, pygame.K_RETURN)
    assert menu.settings.pause_on_focus_loss is True
    press(menu, pygame.K_LEFT)
    assert menu.settings.pause_on_focus_loss is False
    press(menu, pygame.K_RIGHT)
    assert menu.settings.pause_on_focus_loss is True

    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_RETURN)
    assert menu.settings.confirm_quit is False

    press(menu, pygame.K_TAB)
    press(menu, pygame.K_RIGHT)
    assert menu.settings.fps_limit == 90
    press(menu, pygame.K_LEFT)
    assert menu.settings.fps_limit == 60
    press(menu, pygame.K_LEFT)
    press(menu, pygame.K_LEFT)
    assert menu.settings.fps_limit == 0

    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_RETURN)
    assert menu.settings.show_fps is True

    assert len(changed) >= 6


def test_keybind_capture_sets_cancels_and_resets(menu_factory) -> None:
    menu, _, changed, closed, _ = menu_factory()
    press(menu, pygame.K_TAB)
    press(menu, pygame.K_TAB)

    press(menu, pygame.K_RETURN)
    assert menu.capturing_key is True
    press(menu, pygame.K_F5)
    assert menu.capturing_key is False
    assert menu.settings.menu_key == pygame.K_F5
    assert changed

    press(menu, pygame.K_RETURN)
    press(menu, pygame.K_ESCAPE)
    assert menu.capturing_key is False
    assert menu.settings.menu_key == pygame.K_F5
    assert closed == []

    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_RETURN)
    assert menu.settings.menu_key == pygame.K_ESCAPE


def test_tab_can_be_bound_as_the_menu_key(menu_factory) -> None:
    menu, _, _, _, _ = menu_factory()
    press(menu, pygame.K_TAB)
    press(menu, pygame.K_TAB)

    press(menu, pygame.K_RETURN)
    press(menu, pygame.K_TAB)

    assert menu.settings.menu_key == pygame.K_TAB


def test_escape_closes_the_menu_unless_canceling(menu_factory) -> None:
    menu, _, _, closed, _ = menu_factory()

    press(menu, pygame.K_ESCAPE)

    assert closed == [True]


def test_mouse_back_button_closes_the_menu(menu_factory) -> None:
    menu, _, _, closed, _ = menu_factory()

    click(menu, menu._back_button_rect.center)

    assert closed == [True]


def test_mouse_can_change_tabs_rows_and_choices(menu_factory) -> None:
    menu, _, changed, _, _ = menu_factory()

    click(menu, menu._tab_rects()[1].center)
    assert menu.active_tab.key == "display"

    row_rects = menu._row_rects()
    _, _, right_arrow = menu._choice_rects(row_rects[0])
    click(menu, right_arrow.center)
    assert menu.settings.fps_limit == 90

    click(menu, row_rects[1].center)
    assert menu.settings.show_fps is True

    click(menu, menu._tab_rects()[0].center)
    click(menu, menu._row_rects()[0].center)
    assert menu.settings.pause_on_focus_loss is True
    assert changed


def test_quit_with_confirmation(menu_factory) -> None:
    menu, _, _, _, quit_requested = menu_factory()
    menu._row_index = next(i for i,row in enumerate(menu.active_tab.rows) if row.key == "quit")

    press(menu, pygame.K_RETURN)
    assert menu.confirming_quit is True
    assert quit_requested == []

    press(menu, pygame.K_ESCAPE)
    assert menu.confirming_quit is False

    press(menu, pygame.K_RETURN)
    press(menu, pygame.K_RIGHT)
    press(menu, pygame.K_RETURN)
    assert quit_requested == [True]


def test_quit_confirmation_mouse_buttons(menu_factory) -> None:
    menu, _, _, _, quit_requested = menu_factory()
    menu._row_index = next(i for i,row in enumerate(menu.active_tab.rows) if row.key == "quit")
    press(menu, pygame.K_RETURN)

    click(menu, menu._modal_cancel_rect.center)
    assert menu.confirming_quit is False

    press(menu, pygame.K_RETURN)
    click(menu, menu._modal_quit_rect.center)
    assert quit_requested == [True]


def test_quit_without_confirmation(menu_factory) -> None:
    menu, _, _, _, quit_requested = menu_factory(GameSettings(confirm_quit=False))
    menu._row_index = next(i for i,row in enumerate(menu.active_tab.rows) if row.key == "quit")

    press(menu, pygame.K_RETURN)

    assert quit_requested == [True]


def test_language_tab_changes_the_persisted_preference(menu_factory) -> None:
    menu, _, changed, _, _ = menu_factory(
        include_game_tab=False,
        initial_tab="languages",
    )

    assert menu.active_tab.key == "languages"
    assert [tab.key for tab in menu._tabs] == ["display", "controls", "languages"]
    assert menu._paused is False

    press(menu, pygame.K_RIGHT)
    assert menu.settings.language == "fil"
    press(menu, pygame.K_LEFT)
    assert menu.settings.language == "en"
    assert changed


def test_external_menu_can_open_on_display_without_game_tab(menu_factory) -> None:
    menu, _, _, _, _ = menu_factory(
        include_game_tab=False,
        initial_tab="display",
        paused=False,
    )

    assert menu.active_tab.key == "display"
    assert [tab.key for tab in menu._tabs] == ["display", "controls", "languages"]


def test_draws_every_tab_capture_and_confirmation(menu_factory) -> None:
    menu, screen, _, _, _ = menu_factory()

    for tab_index in range(4):
        menu._select_tab(tab_index)
        screen.fill((0, 0, 0))
        menu.draw(screen)
        assert tuple(screen.get_at((640, 360)))[:3] != (0, 0, 0)

    menu._select_tab(2)
    press(menu, pygame.K_RETURN)
    screen.fill((0, 0, 0))
    menu.draw(screen)
    assert menu.capturing_key is True

    menu._select_tab(0)
    menu._row_index = next(i for i,row in enumerate(menu.active_tab.rows) if row.key == "quit")
    press(menu, pygame.K_RETURN)
    screen.fill((0, 0, 0))
    menu.draw(screen)
    assert menu.confirming_quit is True

def test_display_tab_changes_window_size_and_fullscreen(menu_factory):
    menu, surface, changed, _, _ = menu_factory(initial_tab="display")
    assert [row.key for row in menu.active_tab.rows] == ["fps_limit", "show_fps", "window_size", "fullscreen"]
    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_RIGHT)
    assert changed[-1].window_size == "960x540"
    press(menu, pygame.K_DOWN)
    press(menu, pygame.K_RETURN)
    assert changed[-1].fullscreen is True
    menu.draw(surface)

def test_display_rows_leave_room_for_settings_footer(menu_factory):
    menu, _, _, _, _ = menu_factory(initial_tab="display")
    assert menu._row_rects()[-1].bottom <= menu._panel_rect.bottom - 102


def test_settings_exit_below_languages_bypasses_quit_confirmation(menu_factory):
    menu, _, _, _, calls = menu_factory(GameSettings(confirm_quit=True))
    assert menu._exit_rect.top > menu._tab_rects()[-1].bottom
    assert menu._rail_rect.contains(menu._exit_rect)
    click(menu, menu._exit_rect.center)
    assert calls == [True]
    assert not menu.confirming_quit


def test_settings_exit_is_reachable_by_keyboard(menu_factory):
    menu, _, _, _, calls = menu_factory(initial_tab="languages")
    press(menu, pygame.K_TAB)
    assert menu._exit_focused
    press(menu, pygame.K_RETURN)
    assert calls == [True]
