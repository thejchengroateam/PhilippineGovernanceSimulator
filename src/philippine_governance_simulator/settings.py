"""Persisted, player-facing settings."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, fields
from typing import Any

import pygame

from .db import Database

LOGGER = logging.getLogger(__name__)

WINDOW_SIZE_OPTIONS = (
    "auto", "960x540", "1280x720", "1366x768", "1600x900", "1920x1080",
    "2560x1440", "3840x2160",
    "1280x800", "1440x900", "1680x1050", "1920x1200", "2560x1600", "2880x1800",
    "1024x768", "1600x1200", "1280x1024",
    "2560x1080", "3440x1440", "3840x1600", "5120x1440", "desktop",
)

FPS_OPTIONS: tuple[int, ...] = (30, 60, 90, 120, 144, 0)
LANGUAGE_OPTIONS: tuple[str, ...] = ("en", "fil", "ceb", "ilo")
LANGUAGE_LABELS: dict[str, str] = {
    "en": "English",
    "fil": "Filipino",
    "ceb": "Cebuano",
    "ilo": "Ilocano",
}
LANGUAGE_CODES: dict[str, str] = {
    "en": "EN",
    "fil": "FIL",
    "ceb": "CEB",
    "ilo": "ILO",
}
DEFAULT_SETTINGS_KEY = "game_settings"

# Keys that drive menu navigation and cannot be assigned to "Open menu".
RESERVED_MENU_KEYS = frozenset(
    {
        pygame.K_ESCAPE,
        pygame.K_RETURN,
        pygame.K_KP_ENTER,
        pygame.K_SPACE,
        pygame.K_UP,
        pygame.K_DOWN,
        pygame.K_LEFT,
        pygame.K_RIGHT,
        pygame.K_BACKSPACE,
        pygame.K_DELETE,
        pygame.K_LSHIFT,
        pygame.K_RSHIFT,
        pygame.K_LCTRL,
        pygame.K_RCTRL,
        pygame.K_LALT,
        pygame.K_RALT,
        pygame.K_LGUI,
        pygame.K_RGUI,
        pygame.K_CAPSLOCK,
    }
)


@dataclass(frozen=True, slots=True)
class GameSettings:
    """Settings that affect the running application."""

    fps_limit: int = 60
    show_fps: bool = False
    pause_on_focus_loss: bool = False
    confirm_quit: bool = True
    menu_key: int = pygame.K_ESCAPE
    language: str = "en"
    window_size: str = "auto"
    fullscreen: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.fps_limit, bool) or self.fps_limit not in FPS_OPTIONS:
            raise ValueError(f"fps_limit must be one of {FPS_OPTIONS}.")
        for field_name in ("show_fps", "pause_on_focus_loss", "confirm_quit", "fullscreen"):
            if not isinstance(getattr(self, field_name), bool):
                raise ValueError(f"{field_name} must be a boolean.")
        if (
            isinstance(self.menu_key, bool)
            or not isinstance(self.menu_key, int)
            or self.menu_key <= 0
        ):
            raise ValueError("menu_key must be a positive pygame key code.")
        if self.window_size not in WINDOW_SIZE_OPTIONS:
            raise ValueError(f"window_size must be one of {WINDOW_SIZE_OPTIONS}.")
        if self.language not in LANGUAGE_OPTIONS:
            raise ValueError(f"language must be one of {LANGUAGE_OPTIONS}.")

    def as_dict(self) -> dict[str, Any]:
        return {field.name: getattr(self, field.name) for field in fields(self)}

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=True)

    @classmethod
    def from_json(cls, raw: str) -> GameSettings:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("settings payload must be a JSON object.")
        defaults = cls()
        allowed = {field.name for field in fields(cls)}
        values = {
            name: data.get(name, getattr(defaults, name))
            for name in allowed
        }
        return cls(**values)


class SettingsStore:
    """Load and save :class:`GameSettings` in the SQLite settings table."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def load(self) -> GameSettings:
        row = self._database.connection.execute(
            "SELECT value FROM settings WHERE key = ?",
            (DEFAULT_SETTINGS_KEY,),
        ).fetchone()
        if row is None:
            return GameSettings()
        try:
            return GameSettings.from_json(row["value"])
        except (ValueError, TypeError, json.JSONDecodeError):
            LOGGER.warning("Stored settings are invalid; falling back to defaults.")
            return GameSettings()

    def save(self, settings: GameSettings) -> None:
        self._database.connection.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (DEFAULT_SETTINGS_KEY, settings.to_json()),
        )
        self._database.connection.commit()


def menu_key_label(key_code: int) -> str:
    """Human-readable label for a pygame key code."""

    name = pygame.key.name(int(key_code))
    return name.title() if name else f"Key {key_code}"


def is_bindable_menu_key(key_code: int) -> bool:
    """Return whether a key can be assigned as the Open Menu key."""

    return key_code > 0 and key_code not in RESERVED_MENU_KEYS
