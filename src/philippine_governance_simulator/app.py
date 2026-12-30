"""Game lifecycle and main loop.

Screen navigation and local persistence are owned by GameController.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import replace

import pygame

from .config import APP_TITLE, AppConfig
from .db import Database
from .logging_setup import configure_logging
from .paths import AppPaths
from .controller import GameController
from .display import windowed_size, interface_viewport, interface_event
from .saves import SaveStore
from .settings import GameSettings, SettingsStore
from .ui import GuiManager, build_gui_theme
from .ui.fps_overlay import FpsOverlay
from .ui.hidpi import (
    interface_scale,
    enable_native_high_dpi,
    system_dpi_scale,
    window_scale,
)

LOGGER = logging.getLogger(__name__)


class Game:
    """Owns the pygame window and the services attached to it."""

    def __init__(self, config: AppConfig | None = None, paths: AppPaths | None = None) -> None:
        self.config = config or AppConfig()
        self.paths = paths or AppPaths.default()
        self._screen: pygame.Surface | None = None
        self._clock: pygame.time.Clock | None = None
        self._ui: GuiManager | None = None
        self._flow: GameController | None = None
        self._fps_overlay: FpsOverlay | None = None
        self._database: Database | None = None
        self._settings_store: SettingsStore | None = None
        self._settings = GameSettings()
        self._render_scale = 1.0
        self._canvas: pygame.Surface | None = None
        self._viewport = pygame.Rect(0, 0, self.config.width, self.config.height)
        self._display_applied: GameSettings | None = None
        self._pending_display = False
        self._initialized = False
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def active_screen(self) -> str:
        """The controller's active screen name."""

        if self._flow is None:
            return "start"
        return self._flow.active_screen

    @property
    def flow(self) -> GameController | None:
        return self._flow

    @property
    def settings(self) -> GameSettings:
        return self._settings

    def initialize(self) -> None:
        """Initialize pygame, the window, the UI flow, settings, and the clock."""

        if self._initialized:
            raise RuntimeError("Game is already initialized.")

        enable_native_high_dpi()
        pygame.init()
        try:
            self._database = Database(self.paths.database_file)
            self._database.connect()
            self._settings_store = SettingsStore(self._database)
            self._settings = self._settings_store.load()

            scales = pygame.display.get_desktop_sizes()
            desktop = scales[0] if scales else (self.config.width, self.config.height)
            scale = window_scale(
                video_driver=pygame.display.get_driver(),
                logical_size=(self.config.width, self.config.height),
                desktop_size=desktop,
                preferred_scale=system_dpi_scale(),
            )
            window_size = (
                max(1, round(self.config.width * scale)),
                max(1, round(self.config.height * scale)),
            )

            window_size = windowed_size(self._settings.window_size, window_size, desktop)
            flags = pygame.FULLSCREEN if self._settings.fullscreen else 0
            self._screen = pygame.display.set_mode(desktop if flags else window_size, flags)
            self._display_applied = self._settings
            self._viewport = interface_viewport(self._screen.get_size())
            self._canvas = pygame.Surface(self._viewport.size).convert()
            pygame.display.set_caption(self.config.title)
            self._screen.fill(self.config.clear_color)
            pygame.display.flip()

            self._render_scale = interface_scale(self._canvas.get_size())
            self._ui = GuiManager(
                self._canvas.get_size(),
                theme=build_gui_theme(ui_scale=self._render_scale),
            )
            self._flow = GameController(
                self._ui,
                self._canvas.get_size(),
                self._settings,
                save_store=SaveStore(self.paths.data_dir / "saves"),
                on_settings_changed=self._on_settings_changed,
                on_quit=self._quit_from_flow,
            )
            self._fps_overlay = FpsOverlay()
            self._clock = pygame.time.Clock()
        except Exception:
            LOGGER.exception("Game initialization failed.")
            self._release_resources()
            raise

        self._initialized = True
        LOGGER.info(
            "Window initialized at %dx%d physical pixels (%s, ui scale %.2f).",
            window_size[0],
            window_size[1],
            self.config.title,
            self._render_scale,
        )
        LOGGER.info(
            "Settings loaded (fps_limit=%d, show_fps=%s, pause_on_focus_loss=%s, "
            "confirm_quit=%s, menu_key=%d, language=%s).",
            self._settings.fps_limit,
            self._settings.show_fps,
            self._settings.pause_on_focus_loss,
            self._settings.confirm_quit,
            self._settings.menu_key,
            self._settings.language,
        )
        LOGGER.info(
            "Controller started on the %s screen (%d local saves).",
            self._flow.active_screen,
            len(self._flow.saves),
        )

    def run(self) -> None:
        """Run the main loop until the window is closed."""

        if self._running:
            raise RuntimeError("Game is already running.")
        if not self._initialized:
            self.initialize()

        self._running = True
        LOGGER.info("Entering main loop.")
        try:
            while self._running:
                delta_time = self._clock.tick(self._settings.fps_limit) / 1000.0
                self.process_events()
                if not self._running:
                    break
                self.update(delta_time)
                self.render()
        finally:
            self.shutdown()

    def process_events(self) -> None:
        """Handle window, keyboard, and pointer events for the active screen."""

        self._require_initialized()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                continue

            event = interface_event(event, self._viewport)
            self._ui.process_event(event)
            self._flow.process_event(event)
        self._apply_pending_display()

    def update(self, delta_time: float) -> None:
        """Advance frame-based systems by ``delta_time`` seconds."""

        self._require_initialized()
        self._apply_pending_display()
        self._ui.update(delta_time)
        self._flow.update(delta_time)

    def render(self) -> None:
        """Draw the active screen, then UI overlays, and present the frame."""

        self._require_initialized()
        self._screen.fill(self.config.clear_color)
        self._canvas.fill(self.config.clear_color)
        self._flow.draw(self._canvas)
        self._ui.draw(self._canvas)
        if self._settings.show_fps and self._fps_overlay is not None:
            self._fps_overlay.draw(
                self._canvas,
                self._render_scale,
                self._clock.get_fps(),
            )
        self._screen.blit(self._canvas, self._viewport)
        pygame.display.flip()

    def shutdown(self) -> None:
        """Release all resources. Safe to call more than once."""

        if (
            not self._initialized
            and self._screen is None
            and self._ui is None
            and self._database is None
        ):
            return
        LOGGER.info("Shutting down.")
        self._release_resources()

    def _on_settings_changed(self, settings: GameSettings) -> None:
        self._pending_display = self._pending_display or (settings.window_size, settings.fullscreen) != (self._settings.window_size, self._settings.fullscreen)
        self._settings = settings
        if self._settings_store is not None:
            try:
                self._settings_store.save(settings)
            except Exception:
                LOGGER.exception("Failed to save settings.")
        LOGGER.info("Settings changed: %s", settings)

    def _apply_pending_display(self) -> None:
        if not self._pending_display:
            return
        self._pending_display = False
        previous = self._display_applied
        old_size = self._screen.get_size()
        old_flags = pygame.FULLSCREEN if previous and previous.fullscreen else 0
        desktop = pygame.display.get_desktop_sizes()[0]
        automatic_scale = window_scale(
            video_driver=pygame.display.get_driver(),
            logical_size=(self.config.width, self.config.height),
            desktop_size=desktop, preferred_scale=system_dpi_scale(),
        )
        automatic = (round(self.config.width * automatic_scale), round(self.config.height * automatic_scale))
        size = desktop if self._settings.fullscreen else windowed_size(self._settings.window_size, automatic, desktop)
        flags = pygame.FULLSCREEN if self._settings.fullscreen else 0
        try:
            screen = pygame.display.set_mode(size, flags)
        except pygame.error as exc:
            LOGGER.exception("Display change failed; restoring previous mode.")
            self._screen = pygame.display.set_mode(old_size, old_flags)
            self._settings = replace(self._settings, window_size=previous.window_size, fullscreen=previous.fullscreen)
            self._flow.restore_settings(self._settings)
            self._settings_store.save(self._settings)
            self._flow._report_error(exc, operation="Display")
            return
        self._screen = screen
        self._viewport = interface_viewport(screen.get_size())
        self._canvas = pygame.Surface(self._viewport.size).convert()
        self._render_scale = interface_scale(self._canvas.get_size())
        old_ui = self._ui
        self._ui = GuiManager(self._canvas.get_size(), theme=build_gui_theme(ui_scale=self._render_scale))
        self._flow.resize(self._ui, self._canvas.get_size())
        old_ui.close()
        self._display_applied = self._settings

    def _quit_from_flow(self) -> None:
        LOGGER.info("Quit requested from the menu.")
        self._running = False

    def _require_initialized(self) -> None:
        if not self._initialized:
            raise RuntimeError("Game has not been initialized.")

    def _release_resources(self) -> None:
        if self._flow is not None:
            try:
                self._flow.shutdown()
            except Exception:
                LOGGER.exception("Failed to shut down the controller.")
            self._flow = None
        self._fps_overlay = None
        self._settings_store = None

        if self._ui is not None:
            try:
                self._ui.close()
            except Exception:
                LOGGER.exception("Failed to close the UI manager.")
            self._ui = None

        if self._database is not None:
            try:
                self._database.close()
            except Exception:
                LOGGER.exception("Failed to close the database.")
            self._database = None

        self._screen = None
        self._canvas = None
        self._display_applied = None
        self._pending_display = False
        self._clock = None
        self._initialized = False
        self._running = False
        pygame.quit()


def main() -> int:
    """Application entry point used by the console script and frozen build."""

    paths = AppPaths.default()
    configure_logging(paths)
    LOGGER.info("Starting %s.", APP_TITLE)

    try:
        game = Game(AppConfig(), paths)
        if "--smoke-test" in sys.argv:
            try:
                game.initialize()
                if "--smoke-city" in sys.argv:
                    game.flow._continue_latest()
                    if game.flow.session is None or game.flow.session.city is None:
                        raise RuntimeError("City smoke test requires an isolated Story save.")
                    game.update(1.0)
                game.update(1 / 60)
                game.render()
            finally:
                game.shutdown()
        else:
            game.run()
    except KeyboardInterrupt:
        LOGGER.info("Interrupted by user.")
        return 130
    except Exception:
        LOGGER.exception("Unhandled error while running the game.")
        return 1

    LOGGER.info("Shut down cleanly.")
    return 0
