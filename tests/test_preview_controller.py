from __future__ import annotations

import pygame
import pytest

from philippine_governance_simulator.preview.controller import TemporaryPreviewController
from philippine_governance_simulator.preview.saves import SAMPLE_SAVES
from philippine_governance_simulator.settings import GameSettings
from philippine_governance_simulator.ui import GuiManager, build_gui_theme


@pytest.fixture
def flow_factory():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    created = []

    def create(saves=()):
        ui = GuiManager((1280, 720), theme=build_gui_theme())
        changed = []
        quit_calls = []
        controller = TemporaryPreviewController(
            ui,
            (1280, 720),
            GameSettings(),
            saves=saves,
            on_settings_changed=changed.append,
            on_quit=lambda: quit_calls.append(True),
        )
        created.append((controller, ui))
        return controller, changed, quit_calls

    yield create

    for controller, ui in created:
        controller.shutdown()
        ui.close()
    pygame.quit()


def click(controller: TemporaryPreviewController, position: tuple[int, int]) -> None:
    controller.process_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            pos=position,
            rel=(0, 0),
            buttons=(0, 0, 0),
        )
    )
    controller.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1)
    )
    controller.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)
    )


def press(controller: TemporaryPreviewController, key: int) -> None:
    controller.process_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))


def test_starts_on_the_start_screen(flow_factory) -> None:
    controller, changed, quit_calls = flow_factory()

    assert controller.active_screen == "start"
    assert controller.start_screen.save_count == 0
    assert controller.home_screen is None
    assert controller.menu_screen is None
    assert changed == []
    assert quit_calls == []


def test_new_game_flow_reaches_home_with_adapted_character_and_place(flow_factory) -> None:
    controller, _, _ = flow_factory()
    click(controller, controller.start_screen._action_rects[0].center)
    assert controller.active_screen == "new_game"

    new_game = controller.new_game_screen
    assert new_game is not None
    click(controller, new_game._primary_rect.center)
    click(controller, new_game._mode_card_rects[0].center)
    click(controller, new_game._primary_rect.center)
    assert controller.active_screen == "new_game"
    assert new_game._step == 2

    click(controller, new_game._primary_rect.center)

    assert controller.active_screen == "home"
    assert controller.home_screen is not None
    assert controller.home_screen._view.profile.position == "City Mayor"
    assert controller.home_screen._view.place.name == controller.session.settlement.name
    assert controller.session.mode == "story"
    assert controller.session.days_in_office == 0


def test_home_menu_keeps_the_game_tab(flow_factory) -> None:
    controller, _, _ = flow_factory()
    click(controller, controller.start_screen._action_rects[0].center)
    new_game = controller.new_game_screen
    assert new_game is not None
    click(controller, new_game._primary_rect.center)
    click(controller, new_game._mode_card_rects[0].center)
    click(controller, new_game._primary_rect.center)
    click(controller, new_game._primary_rect.center)
    assert controller.active_screen == "home"

    press(controller, pygame.K_ESCAPE)
    assert controller.active_screen == "menu"
    assert controller.menu_screen is not None
    assert controller.menu_screen.active_tab.key == "game"
    assert controller.menu_screen._paused is True
    assert "game" in [tab.key for tab in controller.menu_screen._tabs]

    press(controller, pygame.K_ESCAPE)
    assert controller.active_screen == "home"


def test_start_settings_has_no_game_tab_and_returns_to_start(flow_factory) -> None:
    controller, _, _ = flow_factory()
    click(controller, controller.start_screen._action_rects[1].center)

    assert controller.active_screen == "menu"
    menu = controller.menu_screen
    assert menu is not None
    assert menu.active_tab.key == "display"
    assert menu._paused is False
    assert [tab.key for tab in menu._tabs] == ["display", "controls", "languages"]

    press(controller, pygame.K_ESCAPE)
    assert controller.active_screen == "start"
    assert controller.menu_screen is None


def test_language_box_opens_languages_and_updates_the_start_screen(flow_factory) -> None:
    controller, changed, _ = flow_factory()
    click(controller, controller.start_screen._language_rect.center)

    assert controller.active_screen == "menu"
    menu = controller.menu_screen
    assert menu is not None
    assert menu.active_tab.key == "languages"
    assert "game" not in [tab.key for tab in menu._tabs]
    assert menu._paused is False

    press(controller, pygame.K_RIGHT)
    assert controller.settings.language == "fil"
    assert changed[-1].language == "fil"

    press(controller, pygame.K_ESCAPE)
    assert controller.active_screen == "start"
    assert controller.start_screen.language_code == "fil"


def test_start_new_game_can_be_cancelled(flow_factory) -> None:
    controller, _, _ = flow_factory()
    click(controller, controller.start_screen._action_rects[0].center)
    new_game = controller.new_game_screen
    assert new_game is not None

    click(controller, new_game._back_button_rect.center)

    assert controller.active_screen == "start"
    assert controller.new_game_screen is None


def test_preview_continue_uses_the_latest_sample_save(flow_factory) -> None:
    controller, _, _ = flow_factory(SAMPLE_SAVES)
    assert controller.start_screen.save_count == 3

    click(controller, controller.start_screen._action_rects[0].center)

    assert controller.active_screen == "home"
    assert controller.session is not None
    assert controller.session.save_name == "The River Mandate"
    assert controller.session.days_in_office == 437
    assert controller.home_screen is not None
    assert controller.home_screen._view.days_in_office == 437


def test_preview_load_opens_the_save_manager_and_returns(flow_factory) -> None:
    controller, _, _ = flow_factory(SAMPLE_SAVES)
    click(controller, controller.start_screen._action_rects[1].center)
    assert controller.active_screen == "load_save"
    assert controller.load_save_screen.saves == SAMPLE_SAVES

    press(controller, pygame.K_ESCAPE)
    assert controller.active_screen == "start"


def test_home_menu_quit_reaches_the_quit_callback(flow_factory) -> None:
    controller, _, quit_calls = flow_factory()
    click(controller, controller.start_screen._action_rects[0].center)
    new_game = controller.new_game_screen
    assert new_game is not None
    click(controller, new_game._primary_rect.center)
    click(controller, new_game._mode_card_rects[0].center)
    click(controller, new_game._primary_rect.center)
    click(controller, new_game._primary_rect.center)
    assert controller.active_screen == "home"

    press(controller, pygame.K_ESCAPE)
    controller.menu_screen._run_action("quit")
    press(controller, pygame.K_RIGHT)
    press(controller, pygame.K_RETURN)

    assert quit_calls == [True]


def test_start_screen_settings_can_change_visual_settings(flow_factory) -> None:
    controller, changed, _ = flow_factory()
    click(controller, controller.start_screen._action_rects[1].center)
    menu = controller.menu_screen
    assert menu is not None
    # Display tab, first row: FPS limit. Move 60 -> 90.
    press(controller, pygame.K_RIGHT)

    assert controller.settings.fps_limit == 90
    assert changed[-1].fps_limit == 90
