from __future__ import annotations

import pygame
import pytest

from philippine_governance_simulator.ui.start_screen import StartScreen


@pytest.fixture
def surface():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    yield screen
    pygame.quit()


def click(screen: StartScreen, position: tuple[int, int]) -> None:
    screen.process_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=position, rel=(0, 0), buttons=(0, 0, 0))
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1)
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)
    )


def test_without_saves_offers_start_and_settings(surface) -> None:
    screen = StartScreen(surface.get_size(), save_count=0)

    assert [action.key for action in screen._actions] == ["start", "settings"]
    assert [action.label for action in screen._actions] == ["Start Game", "Settings"]
    assert screen._actions[0].primary is True
    assert screen.save_count == 0


def test_with_saves_offers_continue_load_and_settings(surface) -> None:
    screen = StartScreen(surface.get_size(), save_count=3)

    assert [action.key for action in screen._actions] == [
        "continue",
        "load",
        "settings",
    ]
    assert [action.label for action in screen._actions] == [
        "Continue Game",
        "Load Game",
        "Settings",
    ]
    assert screen._actions[0].primary is True


def test_menu_buttons_and_language_button_call_their_callbacks(surface) -> None:
    calls: list[str] = []
    screen = StartScreen(
        surface.get_size(),
        save_count=0,
        on_start_new_game=lambda: calls.append("start"),
        on_settings=lambda: calls.append("settings"),
        on_language=lambda: calls.append("language"),
    )

    click(screen, screen._action_rects[0].center)
    click(screen, screen._action_rects[1].center)
    click(screen, screen._language_rect.center)

    assert calls == ["start", "settings", "language"]


def test_continue_and_load_buttons_are_wired(surface) -> None:
    calls: list[str] = []
    screen = StartScreen(
        surface.get_size(),
        save_count=2,
        on_continue=lambda: calls.append("continue"),
        on_load=lambda: calls.append("load"),
    )

    click(screen, screen._action_rects[0].center)
    click(screen, screen._action_rects[1].center)

    assert calls == ["continue", "load"]


def test_keyboard_can_focus_and_activate_the_language_button(surface) -> None:
    calls: list[str] = []
    screen = StartScreen(
        surface.get_size(),
        save_count=0,
        on_language=lambda: calls.append("language"),
    )

    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    assert screen._focus == "language"
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

    assert calls == ["language"]


def test_keyboard_moves_between_actions(surface) -> None:
    calls: list[str] = []
    screen = StartScreen(
        surface.get_size(),
        save_count=0,
        on_start_new_game=lambda: calls.append("start"),
        on_settings=lambda: calls.append("settings"),
    )

    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    assert screen._focus_action == 1
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
    assert screen._focus_action == 0
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

    assert calls == ["start"]


def test_language_box_uses_and_updates_the_language_code(surface) -> None:
    screen = StartScreen(surface.get_size(), language_code="en")

    screen.set_language("fil")
    assert screen.language_code == "fil"

    screen.set_language("xx")
    assert screen.language_code == "fil"


def test_rejects_negative_save_counts(surface) -> None:
    with pytest.raises(ValueError, match="save_count"):
        StartScreen(surface.get_size(), save_count=-1)


def test_renders_both_save_states_and_the_language_tooltip(surface) -> None:
    for count in (0, 3):
        screen = StartScreen(surface.get_size(), save_count=count)
        surface.fill((0, 0, 0))
        screen.draw(surface)
        assert tuple(surface.get_at((100, 100)))[:3] != (0, 0, 0)
        assert tuple(surface.get_at((1000, 300)))[:3] != (0, 0, 0)

    screen = StartScreen(surface.get_size(), save_count=0)
    screen.process_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            pos=screen._language_rect.center,
            rel=(0, 0),
            buttons=(0, 0, 0),
        )
    )
    surface.fill((0, 0, 0))
    screen.draw(surface)
    assert tuple(surface.get_at(screen._language_rect.center))[:3] != (0, 0, 0)


def test_exit_button_is_below_language_and_exits_directly(surface):
    quit_calls = []
    screen = StartScreen(surface.get_size(), on_quit=lambda: quit_calls.append(True))
    assert screen._exit_rect.top > screen._language_rect.bottom
    assert screen._exit_rect.width == screen._language_rect.width
    click(screen, screen._exit_rect.center)
    assert quit_calls == [True]
    assert not screen.confirming_quit


def test_escape_confirmation_defaults_to_cancel_and_blocks_background(surface):
    calls = []
    screen = StartScreen(surface.get_size(), on_quit=lambda: calls.append("quit"), on_start_new_game=lambda: calls.append("new"))
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert screen.confirming_quit
    click(screen, screen._action_rects[0].center)
    assert calls == []
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert not screen.confirming_quit
    assert calls == []
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert calls == ["quit"]


def test_escape_dialog_can_cancel_or_confirm_with_mouse(surface):
    calls = []
    screen = StartScreen(surface.get_size(), on_quit=lambda: calls.append(True))
    for cancel in (True,False):
        screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        screen.draw(surface)
        click(screen, (screen._cancel_rect if cancel else screen._quit_rect).center)
        assert not screen.confirming_quit
    assert calls == [True]


def test_exit_is_keyboard_accessible_from_language(surface):
    calls = []
    screen = StartScreen(surface.get_size(), on_quit=lambda: calls.append(True))
    for key in (pygame.K_LEFT, pygame.K_DOWN, pygame.K_RETURN):
        screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=key))
    assert calls == [True]


@pytest.mark.parametrize("size", [(1920,1200),(2560,1080),(1024,768)])
def test_exit_dialog_stays_centered_and_inside_native_aspect(size):
    pygame.init()
    try:
        pygame.display.set_mode(size)
        screen = StartScreen(size)
        bounds = pygame.Rect(0,0,screen._logical_width,screen._logical_height)
        assert bounds.contains(screen._exit_rect)
        assert screen._modal_rect.center == bounds.center
        assert bounds.contains(screen._modal_rect)
        assert screen._modal_rect.contains(screen._quit_rect)
    finally:
        pygame.quit()
