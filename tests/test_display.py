import pygame
import pytest
from dataclasses import replace

from philippine_governance_simulator.app import Game
from philippine_governance_simulator.paths import AppPaths
from philippine_governance_simulator.display import interface_event, interface_viewport, windowed_size
from philippine_governance_simulator.settings import GameSettings
from philippine_governance_simulator.session import random_settlement
from philippine_governance_simulator.ui.new_game_view import CharacterDraft, NewGameRequest, StartingStats
from philippine_governance_simulator import file_dialogs

@pytest.fixture
def game(tmp_path, monkeypatch):
    monkeypatch.setattr(pygame.display, "get_desktop_sizes", lambda: [(2560, 1440)])
    monkeypatch.setattr(file_dialogs, "error", lambda message: None)
    instance = Game(paths=AppPaths.for_data_dir(tmp_path / "data"))
    instance.initialize()
    yield instance
    instance.shutdown()


def test_window_presets_fit_desktop_without_changing_aspect():
    assert windowed_size("auto", (1280, 720), (2560, 1440)) == (1280, 720)
    assert windowed_size("1600x900", (1280, 720), (2560, 1440)) == (1600, 900)
    width, height = windowed_size("2560x1440", (1280, 720), (1366, 768))
    assert width <= 1366 * .95 + 1
    assert height <= 768 * .90 + 1
    assert width / height == pytest.approx(16 / 9, abs=.003)


def test_native_viewport_preserves_pointer_and_non_pointer_events():
    viewport = interface_viewport((1920, 1200))
    assert viewport == pygame.Rect(0, 0, 1920, 1200)
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(150, 210), button=1)
    translated = interface_event(event, viewport)
    assert translated.pos == event.pos
    assert translated.button == 1
    key = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
    assert interface_event(key, viewport) is key
    offset = pygame.Rect(10, 20, 1920, 1200)
    assert interface_event(event, offset).pos == (140, 190)


def test_runtime_size_change_preserves_menu_and_returns_to_home(game):
    request = NewGameRequest(CharacterDraft(), "story", random_settlement("City"), StartingStats())
    game.flow._begin_new_game(request)
    game.flow.home_screen.select_section("health")
    game.flow._open_menu("home", True, "display")
    game.flow.menu_screen._row_index = 2
    session = game.flow.session
    game.flow._handle_settings_changed(replace(game.settings, window_size="1600x900"))
    game.update(.016)
    assert game._screen.get_size() == (1600, 900)
    assert game.flow.active_screen == "menu"
    assert game.flow.menu_screen.active_tab.key == "display"
    assert game.flow.menu_screen._row_index == 2
    assert game.flow.session == session
    assert game.flow.menu_screen._ui_scale == 1.25
    assert not game.flow.home_screen._menu_button.visible
    game.render()
    game.flow._close_menu()
    assert game.flow.home_screen.selected_section_key == "health"
    assert game.flow.home_screen._menu_button.visible
    assert game.flow.home_screen.ui_scale == 1.25
    game.render()


def test_runtime_fullscreen_toggle_returns_to_selected_window_size(game):
    game.flow._handle_settings_changed(replace(game.settings, window_size="1280x720", fullscreen=True))
    game.update(.016)
    assert pygame.display.get_surface().get_flags() & pygame.FULLSCREEN
    game.render()
    game.flow._handle_settings_changed(replace(game.settings, fullscreen=False))
    game.update(.016)
    assert not pygame.display.get_surface().get_flags() & pygame.FULLSCREEN
    assert game._screen.get_size() == (1280, 720)
    assert game._settings_store.load().window_size == "1280x720"
    assert not game._settings_store.load().fullscreen


def test_window_settings_restore_on_restart(game):
    game.flow._handle_settings_changed(replace(game.settings, window_size="1600x900"))
    game.update(.016)
    game.shutdown()
    game.initialize()
    assert game.settings.window_size == "1600x900"
    assert game._screen.get_size() == (1600, 900)


def test_failed_display_change_restores_window_preferences_and_menu(game, monkeypatch):
    game.flow._open_menu("start", False, "display")
    original_set_mode = pygame.display.set_mode
    calls = []
    def fail_once(*args):
        calls.append(args)
        if len(calls) == 1:
            raise pygame.error("mode unavailable")
        return original_set_mode(*args)
    monkeypatch.setattr(pygame.display, "set_mode", fail_once)
    game.flow._handle_settings_changed(replace(game.settings, fullscreen=True))
    game.update(.016)
    assert not game.settings.fullscreen
    assert not game.flow.settings.fullscreen
    assert not game.flow.menu_screen.settings.fullscreen
    assert not game._settings_store.load().fullscreen
    assert game.active_screen == "menu"
    game.render()


def test_resize_keeps_new_game_draft_and_save_manager_state(game):
    game.flow._show_new_game()
    wizard = game.flow.new_game_screen
    wizard._name = "Unsaved draft"
    game.flow._handle_settings_changed(replace(game.settings, window_size="1600x900"))
    game.update(.016)
    assert game.flow.new_game_screen is wizard
    assert wizard._name == "Unsaved draft"
    assert wizard._ui_scale == 1.25
    game.render()

@pytest.mark.parametrize("size,logical", [
    ((1280, 800), (1280, 800)),
    ((1920, 1200), (1280, 800)),
    ((2560, 1600), (1280, 800)),
    ((1024, 768), (1280, 960)),
    ((1280, 1024), (1280, 1024)),
    ((2560, 1080), (1707, 720)),
    ((3440, 1440), (1720, 720)),
    ((3840, 2160), (1280, 720)),
])
def test_native_aspect_geometry_uses_entire_window_without_stretching(size, logical):
    from philippine_governance_simulator.ui.hidpi import interface_scale, logical_size
    assert interface_viewport(size) == pygame.Rect((0, 0), size)
    assert logical_size(size) == logical
    scale = interface_scale(size)
    assert scale * logical[0] == pytest.approx(size[0], abs=1)
    assert scale * logical[1] == pytest.approx(size[1], abs=1)
    assert logical[0] >= 1280 and logical[1] >= 720


@pytest.mark.parametrize("size", [(1280,800), (1440,900), (1920,1200), (1024,768), (1280,1024), (2560,1080), (1366,768)])
def test_common_aspects_render_all_screens_and_keep_controls_inside(tmp_path, size):
    from philippine_governance_simulator.config import AppConfig
    from philippine_governance_simulator.ui.hidpi import logical_size
    game = Game(AppConfig(width=size[0], height=size[1]), AppPaths.for_data_dir(tmp_path / "data"))
    game.initialize()
    try:
        assert game._canvas.get_size() == size
        logical = pygame.Rect((0, 0), logical_size(size))
        start = game.flow.start_screen
        assert logical.contains(start._map_rect)
        assert start._map_rect.bottom == logical.bottom - 30
        assert all(logical.contains(rect) for rect in start._action_rects)
        game.render()
        game.flow._show_new_game()
        wizard = game.flow.new_game_screen
        assert logical.contains(wizard._panel_rect)
        assert wizard._panel_rect.bottom == logical.bottom - 28
        assert all(wizard._panel_rect.contains(rect) for rect in [wizard._name_field_rect, wizard._age_field_rect, wizard._primary_rect])
        assert wizard._name_field_rect.right <= wizard._panel_rect.right - 36
        for mode, step in [(None,0),("story",1),("story",2),("sandbox",2)]:
            wizard._mode, wizard._step = mode, step
            wizard._settlement_preview = random_settlement("City")
            game.render()
        game.flow._cancel_new_game()
        game.flow._show_load_save()
        manager = game.flow.load_save_screen
        assert manager._panel_rect.bottom == logical.bottom - 28
        assert manager._content_width == wizard._content_width
        game.render()
        game.flow._open_menu("load_save", False, "display")
        menu = game.flow.menu_screen
        assert menu._row_rects()[-1].bottom <= menu._panel_rect.bottom - 102
        assert menu._row_rects()[0].right == menu._panel_rect.right - 36
        game.render()
        game.flow._close_menu()
        game.flow._begin_new_game(NewGameRequest(CharacterDraft(), "story", random_settlement("City"), StartingStats()))
        home = game.flow.home_screen
        assert home.layout.screen.size == logical.size
        assert home.layout.bottom_bar.bottom == logical.bottom - 16
        assert home.layout.action_panel.right == logical.right - 16
        assert all(home.layout.action_panel.contains(rect) for rect in home._nav_rects.values())
        game.render()
        # Test real pointer dispatch through pygame_gui, not just the action callback.
        button = home._nav_buttons["finance"]
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=button.rect.center, button=1))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=button.rect.center, button=1))
        game.process_events()
        game.process_events()
        assert home.selected_section_key == "finance"
    finally:
        game.shutdown()


def test_desktop_fit_keeps_native_aspect_and_leaves_window_frame_space():
    assert windowed_size("desktop", (1280,720), (1920,1200)) == (1728,1080)
    width,height = windowed_size("desktop", (1280,720), (3440,1440))
    assert width / height == pytest.approx(3440 / 1440)


def test_change_between_aspects_preserves_session_and_menu(game):
    game.flow._begin_new_game(NewGameRequest(CharacterDraft(), "story", random_settlement("City"), StartingStats()))
    game.flow.home_screen.select_section("health")
    game.flow._open_menu("home", True, "display")
    for preference in ("1280x800", "1600x900", "1280x1024", "2560x1080"):
        game.flow._handle_settings_changed(replace(game.settings, window_size=preference))
        game.update(.016)
        assert game.active_screen == "menu"
        assert game.flow.menu_screen.active_tab.key == "display"
        assert game.flow.session.selected_section == "health"
        game.render()
    game.flow._close_menu()
    assert game.flow.home_screen.selected_section_key == "health"


def test_taller_save_manager_shows_more_cards_and_clamps_page_after_resize():
    from philippine_governance_simulator.preview.saves import SAMPLE_SAVES
    from philippine_governance_simulator.ui.load_save_screen import LoadSaveScreen
    pygame.init()
    try:
        pygame.display.set_mode((1280,800))
        screen = LoadSaveScreen((1280,800), SAMPLE_SAVES * 3)
        assert screen._page_size == 4
        screen._page = 2
        screen.resize((1280,960))
        assert screen._page_size == 5
        assert screen._page == 1
        assert len(screen._visible_saves()) == 4
        assert screen._card_rects()[-1].bottom < screen._panel_rect.bottom - 60
    finally:
        pygame.quit()
