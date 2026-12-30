from __future__ import annotations

import pytest

from philippine_governance_simulator.ui.hidpi import window_scale


def test_dummy_video_driver_uses_design_scale() -> None:
    assert (
        window_scale(
            video_driver="dummy",
            logical_size=(1280, 720),
            desktop_size=(3840, 2160),
            preferred_scale=2.0,
        )
        == 1.0
    )


def test_175_percent_windows_display_uses_175_scale() -> None:
    assert (
        window_scale(
            video_driver="windows",
            logical_size=(1280, 720),
            desktop_size=(2880, 1800),
            preferred_scale=1.75,
        )
        == pytest.approx(1.75)
    )


def test_scale_is_capped_to_keep_the_window_on_screen() -> None:
    # A 1280×720 window at 200% would not fit inside a 1920×1080 desktop.
    assert window_scale(
        video_driver="windows",
        logical_size=(1280, 720),
        desktop_size=(1920, 1080),
        preferred_scale=2.0,
    ) == pytest.approx(1.35)


def test_invalid_logical_size_is_rejected() -> None:
    with pytest.raises(ValueError):
        window_scale(
            video_driver="windows",
            logical_size=(0, 720),
            desktop_size=(1920, 1080),
            preferred_scale=1.0,
        )


def test_non_positive_preferred_scale_falls_back_to_one() -> None:
    assert window_scale(
        video_driver="windows",
        logical_size=(1280, 720),
        desktop_size=(3840, 2160),
        preferred_scale=0.0,
    ) == pytest.approx(1.0)
