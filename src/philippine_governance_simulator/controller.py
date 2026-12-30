"""Application navigation and local save orchestration."""

from __future__ import annotations

import logging
import random
from dataclasses import replace
from collections.abc import Callable

import pygame

from .settings import GameSettings
from .saves import SaveStore, SaveError
from . import file_dialogs
from .ui.gui import GuiManager
from .ui.home_screen import HomeScreen
from .ui.departments_screen import DepartmentsScreen
from .engines import CityEngine, create_city, ClockState, TimeEngine
from datetime import datetime
from .ui.load_save_screen import LoadSaveScreen
from .ui.menu_screen import MenuScreen
from .ui.new_game_screen import NewGameScreen
from .ui.new_game_view import NewGameRequest
from .ui.save_view import SaveSummaryView
from .ui.start_screen import StartScreen
from .session import (
    GameSession,
    build_home_view,
    random_character,
    random_settlement,
    story_starting_stats,
)

LOGGER = logging.getLogger(__name__)


class GameController:
    """Owns navigation, the city/time engines, and session persistence."""

    def __init__(
        self,
        ui: GuiManager,
        window_size: tuple[int, int],
        settings: GameSettings,
        *,
        save_store: SaveStore,
        on_settings_changed: Callable[[GameSettings], None] | None = None,
        on_quit: Callable[[], None] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._ui = ui
        self._window_size = window_size
        self._settings = settings
        self._on_settings_changed = on_settings_changed
        self._on_quit = on_quit
        self.save_store = save_store
        self.last_error: str | None = None
        self._save_id: str | None = None
        self._status = ""
        self._saves = save_store.summaries()
        self._rng = rng or random.Random()
        self._departments_screen = None
        self._autosave_seconds = 0.0
        self._simulation_blocked = False

        self._active_screen = "start"
        self._menu_origin: str | None = None
        self._session: GameSession | None = None
        self._persisted_session: GameSession | None = None
        self._home_screen: HomeScreen | None = None
        self._menu_screen: MenuScreen | None = None
        self._new_game_screen: NewGameScreen | None = None
        self._load_save_screen = LoadSaveScreen(
            window_size,
            self._saves,
            on_back=self._return_to_start,
            on_action=self._save_action,
            on_new_game=self._show_new_game,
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
            on_quit=self._request_quit,
        )

    @property
    def active_screen(self) -> str:
        return self._active_screen

    @property
    def settings(self) -> GameSettings:
        return self._settings

    @property
    def session(self) -> GameSession | None:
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
        if self._active_screen == "departments":
            self._departments_screen.process_event(event)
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
        if self._active_screen in {"home", "departments"}:
            self._advance_simulation(delta_time)
        if self._active_screen == "departments":
            self._departments_screen.update(delta_time)
        elif self._active_screen == "menu":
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
        if self._active_screen == "departments":
            self._departments_screen.draw(surface)
        elif self._active_screen == "menu":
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
        if self._session is not None and self._session != self._persisted_session:
            self.save_game()
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        if self._home_screen is not None:
            self._home_screen.dispose()
        self._menu_screen = None
        self._new_game_screen = None
        self._home_screen = None
        self._menu_origin = None
        self._active_screen = "start"

    # ------------------------------------------------------------------
    # Start screen actions
    # ------------------------------------------------------------------

    def _show_new_game(self) -> None:
        if not self._flush_session():
            return
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
        self._new_game_screen = NewGameScreen(
            self._window_size,
            random_character(self._rng),
            on_randomize_character=lambda: random_character(self._rng),
            on_generate_settlement=lambda kind: random_settlement(kind, self._rng),
            on_cancel=self._cancel_new_game,
            on_begin=self._begin_new_game,
            allow_sandbox=False,
            on_story_stats=story_starting_stats,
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
        self.load_game(self._saves[0].save_id)

    def _show_load_save(self) -> None:
        if not self._flush_session():
            if self._active_screen == "home" and self._home_screen is not None:
                self._home_screen.set_controls_visible(True)
            return
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
        self.refresh_saves()
        self._active_screen = "load_save"

    def _return_to_start(self) -> None:
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
            self._new_game_screen = None
        self._active_screen = "start"

    def _begin_new_game(self, request: NewGameRequest) -> None:
        if request.mode != "story":
            self._report_error(SaveError("Sandbox is unavailable during the initial simulation milestone."))
            return
        if not self._flush_session():
            return
        stats = story_starting_stats(request.settlement.kind)
        city = replace(create_city(stats.population, stats.treasury_millions, seed=self._rng.randrange(2**31)),approval=float(stats.approval))
        session = GameSession(
            character=request.character,
            mode=request.mode,
            settlement=request.settlement,
            stats=stats,
            city=city,
            clock=ClockState(),
            save_name=f"{request.settlement.name} - {'Story' if request.mode == 'story' else 'Sandbox'}",
            days_in_office=0,
        )
        try:
            record = self.save_store.create(session)
        except (OSError, SaveError) as exc:
            self._report_error(exc)
            return
        if self._new_game_screen is not None:
            self._new_game_screen.deactivate()
            self._new_game_screen = None
        self._save_id = record.save_id
        self.refresh_saves()
        self._start_home(session)

    def _start_home(self, session: GameSession) -> None:
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
            self._home_screen.dispose()
        self._session = session
        self._persisted_session = session
        self._autosave_seconds = 0.0
        self._simulation_blocked = False
        self._home_screen = HomeScreen(
            self._ui,
            build_home_view(session),
            on_open_menu=self._open_home_menu,
            on_selection_changed=self._select_section,
            on_time_control=self._time_control,
            on_expand=self._show_departments,
        )
        self._active_screen = "home"
        self._start_screen.set_language(self._settings.language)
        LOGGER.info(
            "Session started: %s | %s | %s | %s",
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
        self._flush_session()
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
            on_game_action=self._game_action,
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

    def refresh_saves(self) -> None:
        self._saves = self.save_store.summaries()
        self._load_save_screen.set_saves(self._saves)
        if self.save_store.issues:
            self._load_save_screen.show_notice(f"{len(self.save_store.issues)} unreadable save(s) skipped; see app log. Backups can be imported.")
        self._start_screen = StartScreen(
            self._window_size, save_count=len(self._saves),
            language_code=self._settings.language,
            on_start_new_game=self._show_new_game, on_continue=self._continue_latest,
            on_load=self._show_load_save,
            on_settings=lambda: self._open_menu("start", False, "display"),
            on_language=lambda: self._open_menu("start", False, "languages"),
            on_quit=self._request_quit,
        )

    def _report_error(self, exc: Exception, *, operation: str = "Save") -> None:
        self.last_error = str(exc)
        LOGGER.warning("%s operation failed: %s", operation, exc)
        self._status = f"{operation} operation failed"
        try:
            file_dialogs.error(str(exc))
        except Exception:
            LOGGER.exception("Unable to display the save error dialog.")

    def load_game(self, save_id: str) -> None:
        try:
            if not self._flush_session():
                return
            record = self.save_store.load(save_id)
            if record.session.mode != "story":
                raise SaveError("Sandbox saves are restricted for now; they can still be exported.")
            if record.session.city is None:
                old = record.session
                city = create_city(old.stats.population, old.stats.treasury_millions, seed=int(save_id[:8],16) % 2**31)
                clock = ClockState()
                record = self.save_store.save(save_id, replace(old, city=city, clock=clock, selected_section="overview"))
            self._start_home(record.session)
            self._save_id = record.save_id
            self.last_error = None
        except (OSError, SaveError) as exc:
            self._report_error(exc)

    def save_game(self) -> bool:
        success=self._flush_session(force=True)
        if success:
            self.refresh_saves()
        return success

    def _flush_session(self, *, force=False) -> bool:
        if self._session is None or self._save_id is None:
            return True
        if not force and self._session == self._persisted_session:
            return True
        try:
            record=self.save_store.save(self._save_id,self._session)
        except (OSError,SaveError) as exc:
            self._simulation_blocked=True
            if self._session.clock is not None:
                self._session=replace(self._session,clock=replace(self._session.clock,paused=True))
                if self._home_screen is not None:
                    self._home_screen.update_view(build_home_view(self._session))
            self._report_error(exc)
            return False
        self._persisted_session=record.session
        self._simulation_blocked=False
        self._autosave_seconds=0
        self.last_error=None
        self._status="Saved locally"
        return True

    def _save_action(self, action: str, save_id: str | None) -> None:
        try:
            if action == "load":
                self.load_game(save_id)
                return
            if action == "rename":
                current = self.save_store.load(save_id)
                name = file_dialogs.rename(current.session.save_name)
                if name is None:
                    return
                record = self.save_store.rename(save_id, name)
                if save_id == self._save_id:
                    self._session = record.session
                    self._persisted_session = record.session
            elif action == "delete":
                if not file_dialogs.confirm_delete():
                    return
                self.save_store.delete(save_id)
                if save_id == self._save_id:
                    self._save_id = None
                    self._session = None
                    self._persisted_session = None
            elif action == "import":
                path = file_dialogs.open_save()
                if not path:
                    return
                self.save_store.import_file(path)
            elif action in {"download", "export"}:
                path = file_dialogs.export_save(action == "export")
                if not path:
                    return
                self.save_store.export_file(path, save_id if action == "download" else None)
            self.refresh_saves()
            self.last_error = None
            self._load_save_screen.show_notice("Save operation completed.")
        except (OSError, SaveError) as exc:
            self._report_error(exc)

    def update_session(self, session: GameSession) -> bool:
        """Commit a session action to disk before accepting its state in memory."""
        if self._save_id is None:
            return False
        if session == self._persisted_session:
            return True
        try:
            record = self.save_store.save(self._save_id, session)
        except (OSError, SaveError) as exc:
            self._report_error(exc)
            return False
        self._session = self._persisted_session = record.session
        self.last_error = None
        self._status = "Autosaved locally"
        self.refresh_saves()
        return True

    def _select_section(self, key: str) -> bool:
        if self._session is None:
            return False
        return self.update_session(replace(self._session, selected_section=key))

    def restore_settings(self, settings: GameSettings) -> None:
        self._settings = settings
        self._start_screen.set_language(settings.language)
        if self._menu_screen:
            self._menu_screen._settings = settings

    def resize(self, ui: GuiManager, window_size: tuple[int, int]) -> None:
        """Replace display assets without discarding a session or screen state."""
        self._ui = ui
        self._window_size = window_size
        if self._home_screen:
            self._home_screen.dispose()
            if self._session is not None:
                self._home_screen = HomeScreen(
                    ui, build_home_view(self._session),
                    on_open_menu=self._open_home_menu,
                    on_selection_changed=self._select_section,
                    on_time_control=self._time_control,
                    on_expand=self._show_departments,
                )
                self._home_screen.set_controls_visible(self._active_screen == "home")
            else:
                self._home_screen = None
        for screen in (self._load_save_screen, self._menu_screen, self._new_game_screen, self._departments_screen):
            if screen is not None:
                screen.resize(window_size)
        self.refresh_saves()

    def _game_action(self, action: str) -> None:
        if action == "save":
            self.save_game()
            if self._menu_screen is not None:
                self._menu_screen.set_notice(self.last_error or "Saved locally. Automatic saving is also active.")
            return
        if action not in {"save_manager", "main_menu"}:
            return
        self._close_menu()
        if self._home_screen is not None:
            self._home_screen.set_controls_visible(False)
        if action == "save_manager":
            self._show_load_save()
        else:
            if not self._flush_session():
                self._return_home()
                return
            self.refresh_saves()
            self._return_to_start()

    def _advance_simulation(self, seconds: float) -> None:
        if self._session is None or self._session.clock is None or self._simulation_blocked:
            return
        session=self._session
        # A dragged/stalled window must not produce an unbounded catch-up frame.
        try:
            clock,minutes=TimeEngine.advance(session.clock,min(seconds,1.0))
        except ValueError as exc:
            self._session=replace(session,clock=replace(session.clock,paused=True))
            self._simulation_blocked=True
            self._home_screen.update_view(build_home_view(self._session))
            self._report_error(exc,operation="Simulation")
            return
        city=session.city
        if minutes:
            start=datetime.fromisoformat(clock.started_at)
            city=CityEngine.advance(city,minutes,start_minute=start.hour*60+start.minute)
        self._session=replace(session,clock=clock,city=city,days_in_office=(clock.now.date()-datetime.fromisoformat(clock.started_at).date()).days)
        if minutes:
            self._home_screen.update_view(build_home_view(self._session))
        self._autosave_seconds+=seconds
        if self._autosave_seconds>=1:
            self._flush_session()

    def _time_control(self, speed: int | None) -> bool:
        if self._session is None or self._session.clock is None:
            return False
        clock=self._session.clock
        new=replace(clock,paused=not clock.paused) if speed is None else replace(clock,speed=speed,paused=False)
        if not self.update_session(replace(self._session,clock=new)):
            return False
        self._simulation_blocked=False
        self._home_screen.update_view(build_home_view(self._session))
        return True

    def _show_departments(self) -> None:
        if not self._flush_session():
            return
        self._home_screen.set_controls_visible(False)
        self._departments_screen=DepartmentsScreen(self._window_size,self._home_screen._view.sections,on_back=self._return_home,on_select=self._open_department)
        self._active_screen="departments"

    def _return_home(self) -> None:
        self._active_screen="home"
        self._home_screen.set_controls_visible(True)

    def _open_department(self,key):
        self._home_screen.select_section(key)
        self._return_home()
