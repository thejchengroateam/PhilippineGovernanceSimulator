"""TEMPORARY preview flow controller.

This module only exists to connect the UI-preview screens (start menu, save
manager, new-game wizard, home, and settings menu) while the real simulation
and save systems are being designed. It performs no saving, loading, or
simulation. Replace it with the real game controller; the screens themselves do
not depend on this module.
"""

from __future__ import annotations

import logging
import random
from collections.abc import Callable, Sequence

import pygame

from ..settings import GameSettings
from ..ui.gui import GuiManager
from ..ui.home_screen import HomeScreen
from ..ui.load_save_screen import LoadSaveScreen
from ..ui.menu_screen import MenuScreen
from ..ui.new_game_screen import NewGameScreen
from ..ui.new_game_view import NewGameRequest
from ..ui.save_view import SaveSummaryView
from ..ui.start_screen import StartScreen
from .saves import session_from_save
from .session import (
    PreviewSession,
    build_home_view,
    random_character,
    random_settlement,
)

LOGGER = logging.getLogger(__name__)


class TemporaryPreviewController:
    """UI-only screen flow used before the real controller and save system exist."""

    def __init__(
        self,
        ui: GuiManager,
        window_size: tuple[int, int],
        settings: GameSettings,
        *,
        saves: Sequence[SaveSummaryView] = (),
        on_settings_changed: Callable[[GameSettings], None] | None = None,
        on_quit: Callable[[], None] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._ui = ui
        self._window_size = window_size
        self._settings = settings
        self._on_settings_changed = on_settings_changed
        self._on_quit = on_quit
        self._saves = tuple(saves)
        self._rng = rng or random.Random()

        self._active_screen = "start"
        self._menu_origin: str | None = None
        self._session: PreviewSession | None = None
        self._home_screen: HomeScreen | None = None
        self._menu_screen: MenuScreen | None = None
        self._new_game_screen: NewGameScreen | None = None
        self._load_save_screen = LoadSaveScreen(
            window_size,
            self._saves,
            on_back=self._return_to_start,
        )
        self._start_screen = StartScreen(
            window_size,
            save_count=len(self._saves),
            language_code=settings.language,
            on_start_new_game=self._show_new_game,
            on_continue=self._continue_latest,
            on_load=self._show_load_save,
            on_settings=lambda: self._open_menu("start", False, "display"),
            on_language=lambda: self._open_menu("start", False, "languages"),
        )

    @property
    def active_screen(self) -> str:
        return self._active_screen

    @property
    def settings(self) -> GameSettings:
        return self._settings

    @property
    def session(self) -> PreviewSession | None:
        return self._session

    @property
    def saves(self) -> tuple[SaveSummaryView, ...]:
        return self._saves

    @property
    def start_screen(self) -> StartScreen:
        return self._start_screen

    @property
    def load_save_screen(self) -> LoadSaveScreen:
        return self._load_save_screen

    @property
    def home_screen(self) -> HomeScreen | None:
        return self._home_screen

    @property
    def menu_screen(self) -> MenuScreen | None:
        return self._menu_screen

    @property
    def new_game_screen(self) -> NewGameScreen | None:
        return self._new_game_screen

    # ------------------------------------------------------------------
    # Screen lifecycle
    # ------------------------------------------------------------------

    def process_event(self, event: pygame.event.Event) -> None:
        if self._active_screen == "menu":
            if self._menu_screen is not None:
                self._menu_screen.process_event(event)
            return
        if self._active_screen == "home":
            if self._home_screen is not None:
                self._home_screen.process_event(event)
            if self._active_screen != "home":
                return
            if (
                event.type == pygame.KEYDOWN
                and event.key == self._settings.menu_key
            ):
                self._open_menu("home", True, "game")
            elif (
                event.type == pygame.WINDOWFOCUSLOST
                and self._settings.pause_on_focus_loss
            ):
                self._open_menu("home", True, "game")
            return
        if self._active_screen == "start":
            self._start_screen.process_event(event)
            return
        if self._active_screen == "new_game":
            if self._new_game_screen is not None:
                self._new_game_screen.process_event(event)
            return
        if self._active_screen == "load_save":
            self._load_save_screen.process_event(event)

    def update(self, delta_time: float) -> None:
        if self._active_screen == "menu":
            if self._menu_screen is not None:
                self._menu_screen.update(delta_time)
        elif self._active_screen == "home":
            if self._home_screen is not None:
                self._home_screen.update(delta_time)
        elif self._active_screen == "start":
            self._start_screen.update(delta_time)
        elif self._active_screen == "new_game":
            if self._new_game_screen is not None:
                self._new_game_screen.update(delta_time)
        else:
            self._load_save_screen.update(delta_time)

    def draw(self, surface: pygame.Surface) -> None:
        if self._active_screen == "menu":
            if self._menu_screen is not None:
                self._menu_screen.draw(surface)
        elif self._active_screen == "home":
            if self._home_screen is not None:
                self._home_screen.draw(surface)
        elif self._active_screen == "start":
            self._start_screen.draw(surface)
        elif self._active_screen == "new_game":
            if self._new_game_screen is not None:
                self._new_game_screen.draw(surface)
        else:
            self._load_save_screen.draw(surface)

    def shutdown(self) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
        self._menu_screen = None
        self._new_game_screen = None
        self._home_screen = None
        self._menu_origin = None
        self._active_screen = "start"

    # ------------------------------------------------------------------
    # Start screen actions
    # ------------------------------------------------------------------

    def _show_new_game(self) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        self._new_game_screen = NewGameScreen(
            self._window_size,
            random_character(self._rng),
            on_randomize_character=lambda: random_character(self._rng),
            on_generate_settlement=lambda kind: random_settlement(kind, self._rng),
            on_cancel=self._cancel_new_game,
            on_begin=self._begin_new_game,
        )
        self._active_screen = "new_game"

    def _cancel_new_game(self) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        self._new_game_screen = None
        self._active_screen = "start"

    def _continue_latest(self) -> None:
        if not self._saves:
            self._show_new_game()
            return
        self._start_home(session_from_save(self._saves[0]))

    def _show_load_save(self) -> None:
        self._active_screen = "load_save"

    def _return_to_start(self) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
            self._new_game_screen = None
        self._active_screen = "start"

    def _begin_new_game(self, request: NewGameRequest) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        session = PreviewSession(
            character=request.character,
            mode=request.mode,
            settlement=request.settlement,
            stats=request.stats,
            save_name=f"{request.settlement.name} - {'Story' if request.mode == 'story' else 'Sandbox'}",
            days_in_office=0,
        )
        self._start_home(session)

    def _start_home(self, session: PreviewSession) -> None:
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
            self._home_screen.dispose()
        self._session = session
        self._home_screen = HomeScreen(
            self._ui,
            build_home_view(session),
            on_open_menu=self._open_home_menu,
        )
        self._active_screen = "home"
        self._start_screen.set_language(self._settings.language)
        LOGGER.info(
            "Preview session started: %s | %s | %s | %s",
            session.character.name,
            session.mode,
            session.settlement.kind,
            session.settlement.name,
        )

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------

    def _open_home_menu(self) -> None:
        self._open_menu("home", True, "game")

    def _open_menu(
        self,
        origin: str,
        include_game_tab: bool,
        initial_tab: str,
    ) -> None:
        if self._menu_screen is not None:
            return
        if origin == "home" and self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
            self._home_screen.clear_hover()
        if origin == "new_game" and self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        self._menu_origin = origin
        self._menu_screen = MenuScreen(
            self._window_size,
            self._settings,
            on_settings_changed=self._handle_settings_changed,
            on_close=self._close_menu,
            on_quit=self._request_quit,
            include_game_tab=include_game_tab,
            initial_tab=initial_tab,
            paused=origin == "home",
        )
        self._active_screen = "menu"

    def _close_menu(self) -> None:
        origin = self._menu_origin or "start"
        self._menu_screen = None
        self._menu_origin = None
        self._start_screen.set_language(self._settings.language)
        if origin == "home" and self._home_screen is not None:
            self._active_screen = "home"
            self._home_screen.clear_hover()
            self._home_screen.set_controls_visible(True)
        elif origin == "new_game":
            self._active_screen = "new_game"
        elif origin == "load_save":
            self._active_screen = "load_save"
        else:
            self._active_screen = "start"

    def _handle_settings_changed(self, settings: GameSettings) -> None:
        self._settings = settings
        self._start_screen.set_language(settings.language)
        if self._on_settings_changed is not None:
            self._on_settings_changed(settings)

    def _request_quit(self) -> None:
        if self._on_quit is not None:
            self._on_quit()
