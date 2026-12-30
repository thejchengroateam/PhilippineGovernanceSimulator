from __future__ import annotations

import pytest

from philippine_governance_simulator.config import (
    APP_TITLE,
    DEFAULT_CLEAR_COLOR,
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    AppConfig,
)


def test_defaults_describe_a_standard_window() -> None:
    config = AppConfig()

    assert config.title == APP_TITLE
    assert (config.width, config.height) == (DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
    assert config.clear_color == DEFAULT_CLEAR_COLOR


def test_accepts_custom_settings() -> None:
    config = AppConfig(
        title="Custom Title",
        width=800,
        height=450,
        clear_color=(10, 20, 30),
    )

    assert config.title == "Custom Title"
    assert (config.width, config.height) == (800, 450)
    assert config.clear_color == (10, 20, 30)


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": "   "},
        {"width": 0},
        {"height": -1},
        {"clear_color": (256, 0, 0)},
        {"clear_color": (0, -1, 0)},
        {"clear_color": (0, 0)},
    ],
)
def test_rejects_invalid_settings(overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        AppConfig(**overrides)
