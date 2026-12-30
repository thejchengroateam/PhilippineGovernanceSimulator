from __future__ import annotations

import random
from dataclasses import replace
from pathlib import Path

import pygame
import pytest

from philippine_governance_simulator import app as app_module
from philippine_governance_simulator.app import Game
from philippine_governance_simulator.config import AppConfig
from philippine_governance_simulator.paths import AppPaths
from philippine_governance_simulator.preview.saves import SAMPLE_SAVES
from philippine_governance_simulator.preview.session import random_settlement
from philippine_governance_simulator.settings import GameSettings
from philippine_governance_simulator.ui.new_game_view import (
    CharacterDraft,
    NewGameRequest,
    StartingStats,
)


def _game(tmp_path: Path) -> Game:
    config = AppConfig(width=1280, height=720, clear_color=(0, 0, 0))
    return Game(config, AppPaths.for_data_dir(tmp_path / "data"))


def _enter_home(game: Game, mode: str = "story") -> None:
    request = NewGameRequest(
        character=CharacterDraft(),
        mode=mode,
        settlement=random_settlement("City", random.Random(1)),
        stats=StartingStats(),
    )
    game.flow._begin_new_game(request)


def test_initializes_the_start_screen_and_core_services(tmp_path: Path) -> None:
    game = _game(tmp_path)

    game.initialize()
    try:
        assert not game.is_running
        assert game.active_screen == "start"
        assert game.settings == GameSettings()
        assert pygame.display.get_caption()[0] == game.config.title
        screen = pygame.display.get_surface()
        assert screen is not None
        assert screen.get_size() == (1280, 720)
        assert game.flow is not None
        assert game.flow.start_screen.save_count == 0
        assert game.flow.home_screen is None
        assert game.flow.menu_screen is None

        game.update(0.016)
        game.render()

        assert tuple(screen.get_at((100, 100)))[:3] != (0, 0, 0)
        assert tuple(screen.get_at((640, 360)))[:3] != (0, 0, 0)
        assert tuple(screen.get_at((1000, 100)))[:3] != (0, 0, 0)
        assert game.paths.database_file.is_file()
    finally:
        game.shutdown()

    game.shutdown()  # Repeated shutdown is harmless.

    with pytest.raises(RuntimeError, match="not been initialized"):
        game.update(0.016)


def test_window_opens_at_physical_pixels_for_scaled_ui(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(app_module, "window_scale", lambda **_: 2.0)
    config = AppConfig(width=1280, height=720, clear_color=(0, 0, 0))
    game = Game(config, AppPaths.for_data_dir(tmp_path / "data"))

    game.initialize()
    try:
        screen = pygame.display.get_surface()
        assert screen is not None
        assert screen.get_size() == (2560, 1440)
        assert game.flow is not None
        assert game.flow.start_screen._ui_scale == pytest.approx(2.0)
    finally:
        game.shutdown()


def test_start_screen_detects_local_save_and_continue_enters_home(
    tmp_path: Path, monkeypatch
) -> None:
    from philippine_governance_simulator.saves import SaveStore
    from philippine_governance_simulator.session import GameSession
    store = SaveStore(tmp_path / "data" / "saves")
    store.create(GameSession(CharacterDraft(), "story", random_settlement("City"), StartingStats(), "The River Mandate", 437))
    game = _game(tmp_path)
    game.initialize()
    try:
        assert game.flow.start_screen.save_count == 1
        assert game.active_screen == "start"

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        game.process_events()

        assert game.active_screen == "home"
        assert game.flow.home_screen is not None
        assert game.flow.session is not None
        assert game.flow.session.save_name == "The River Mandate"
        assert game.flow.session.days_in_office == 437
    finally:
        game.shutdown()


def test_escape_opens_menu_and_second_escape_returns_home(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    try:
        _enter_home(game)
        assert game.active_screen == "home"

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        game.process_events()

        assert game.active_screen == "menu"
        assert game.flow.menu_screen is not None
        assert not game.flow.home_screen._menu_button.visible

        game.update(0.016)
        game.render()

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        game.process_events()

        assert game.active_screen == "home"
        assert game.flow.menu_screen is None
        assert game.flow.home_screen._menu_button.visible
    finally:
        game.shutdown()


def test_pause_on_focus_loss_opens_the_menu(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    try:
        _enter_home(game)
        game.flow._handle_settings_changed(
            replace(game.settings, pause_on_focus_loss=True)
        )
        pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST, window=0))
        game.process_events()

        assert game.active_screen == "menu"
    finally:
        game.shutdown()


def test_custom_menu_key_controls_opening(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    try:
        _enter_home(game)
        game.flow._handle_settings_changed(
            replace(game.settings, menu_key=pygame.K_F1)
        )

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        game.process_events()
        assert game.active_screen == "home"

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1))
        game.process_events()
        assert game.active_screen == "menu"
    finally:
        game.shutdown()


def test_settings_persist_across_sessions(tmp_path: Path) -> None:
    first = _game(tmp_path)
    first.initialize()
    try:
        first._on_settings_changed(
            GameSettings(
                fps_limit=120,
                show_fps=True,
                pause_on_focus_loss=True,
                confirm_quit=False,
                menu_key=pygame.K_F2,
                language="fil",
            )
        )
    finally:
        first.shutdown()

    second = _game(tmp_path)
    second.initialize()
    try:
        assert second.settings == GameSettings(
            fps_limit=120,
            show_fps=True,
            pause_on_focus_loss=True,
            confirm_quit=False,
            menu_key=pygame.K_F2,
            language="fil",
        )
        assert second.flow.start_screen.language_code == "fil"
    finally:
        second.shutdown()


def test_menu_changes_flow_into_game_and_database(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    try:
        _enter_home(game)
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        game.process_events()
        assert game.active_screen == "menu"

        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        game.process_events()

        assert game.settings.pause_on_focus_loss is True
        assert game._settings_store.load().pause_on_focus_loss is True
    finally:
        game.shutdown()


def test_show_fps_overlay_is_drawn_when_enabled(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    try:
        calls = []
        game._fps_overlay.draw = lambda surface, scale, fps: calls.append(scale)
        game._on_settings_changed(replace(game.settings, show_fps=True))

        game.render()

        assert calls == [pytest.approx(game._render_scale)]
    finally:
        game.shutdown()


def test_main_loop_uses_the_fps_limit_setting(tmp_path: Path) -> None:
    class FakeClock:
        def __init__(self) -> None:
            self.ticked: list[int] = []

        def tick(self, framerate: int = 0) -> int:
            self.ticked.append(framerate)
            return 16

    game = _game(tmp_path)
    game.initialize()
    try:
        fake_clock = FakeClock()
        game._clock = fake_clock
        game._on_settings_changed(replace(game.settings, fps_limit=0))
        pygame.event.post(pygame.event.Event(pygame.QUIT))

        game.run()

        assert fake_clock.ticked == [0]
    finally:
        game.shutdown()


def test_run_stops_on_window_close_event(tmp_path: Path) -> None:
    game = _game(tmp_path)
    game.initialize()
    pygame.event.post(pygame.event.Event(pygame.QUIT))

    game.run()

    assert not game.is_running
    assert pygame.display.get_surface() is None
