from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from philippine_governance_simulator.db import SCHEMA_VERSION, Database
from philippine_governance_simulator.settings import (
    FPS_OPTIONS,
    LANGUAGE_CODES,
    LANGUAGE_LABELS,
    LANGUAGE_OPTIONS,
    GameSettings,
    SettingsStore,
    is_bindable_menu_key,
    menu_key_label,
)


def test_default_settings_are_playable() -> None:
    settings = GameSettings()

    assert settings.fps_limit == 60
    assert settings.show_fps is False
    assert settings.pause_on_focus_loss is False
    assert settings.confirm_quit is True
    assert settings.menu_key == pygame.K_ESCAPE
    assert settings.language == "en"


def test_fps_limit_must_be_a_supported_option() -> None:
    assert 0 in FPS_OPTIONS

    with pytest.raises(ValueError, match="fps_limit"):
        GameSettings(fps_limit=45)


def test_boolean_settings_are_validated() -> None:
    with pytest.raises(ValueError, match="boolean"):
        GameSettings(show_fps=1)  # type: ignore[arg-type]


def test_menu_key_must_be_a_positive_key_code() -> None:
    with pytest.raises(ValueError, match="menu_key"):
        GameSettings(menu_key=0)


def test_language_must_be_a_supported_preference() -> None:
    assert GameSettings(language="fil").language == "fil"
    assert set(LANGUAGE_LABELS) == set(LANGUAGE_OPTIONS)
    assert set(LANGUAGE_CODES) == set(LANGUAGE_OPTIONS)

    with pytest.raises(ValueError, match="language"):
        GameSettings(language="xx")


def test_settings_json_round_trip() -> None:
    settings = GameSettings(
        fps_limit=144,
        show_fps=True,
        pause_on_focus_loss=True,
        confirm_quit=False,
        menu_key=pygame.K_F2,
        language="ceb",
    )

    assert GameSettings.from_json(settings.to_json()) == settings


def test_settings_json_ignores_unknown_and_missing_fields() -> None:
    restored = GameSettings.from_json('{"fps_limit": 0, "future_option": true}')

    assert restored.fps_limit == 0
    assert restored.show_fps is False
    assert restored.menu_key == pygame.K_ESCAPE
    assert restored.language == "en"


def test_settings_json_rejects_non_object_payloads() -> None:
    with pytest.raises(ValueError, match="JSON object"):
        GameSettings.from_json("[]")


def test_menu_key_labels_and_bindable_keys() -> None:
    assert menu_key_label(pygame.K_ESCAPE) == "Escape"
    assert menu_key_label(pygame.K_F1) == "F1"
    assert is_bindable_menu_key(pygame.K_f)
    assert is_bindable_menu_key(pygame.K_F1)
    assert is_bindable_menu_key(pygame.K_TAB)
    assert not is_bindable_menu_key(pygame.K_ESCAPE)
    assert not is_bindable_menu_key(pygame.K_RETURN)
    assert not is_bindable_menu_key(pygame.K_UP)


def test_settings_store_round_trip_and_fallback(tmp_path: Path) -> None:
    path = tmp_path / "game.db"
    with Database(path) as database:
        assert database.connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        store = SettingsStore(database)
        assert store.load() == GameSettings()

        saved = GameSettings(
            fps_limit=120,
            show_fps=True,
            pause_on_focus_loss=True,
            confirm_quit=False,
            menu_key=pygame.K_F3,
            language="ilo",
        )
        store.save(saved)
        assert store.load() == saved

        database.connection.execute(
            "UPDATE settings SET value = 'not json' WHERE key = 'game_settings'"
        )
        database.connection.commit()
        assert store.load() == GameSettings()


def test_settings_survive_database_reopen(tmp_path: Path) -> None:
    path = tmp_path / "game.db"
    saved = GameSettings(
        fps_limit=30,
        show_fps=True,
        menu_key=pygame.K_F4,
        language="fil",
    )

    with Database(path) as database:
        SettingsStore(database).save(saved)

    with Database(path) as database:
        assert SettingsStore(database).load() == saved

def test_window_settings_round_trip_and_old_defaults():
    settings = GameSettings(window_size="1600x900", fullscreen=True)
    assert GameSettings.from_json(settings.to_json()) == settings
    assert GameSettings.from_json('{"fps_limit": 60}').window_size == "auto"
    assert not GameSettings.from_json('{}').fullscreen


@pytest.mark.parametrize("size", ["bad", "0x0", "800x600", None, True])
def test_window_size_is_validated(size):
    with pytest.raises(ValueError, match="window_size"):
        GameSettings(window_size=size)


def test_fullscreen_requires_boolean():
    with pytest.raises(ValueError, match="boolean"):
        GameSettings(fullscreen=1)
