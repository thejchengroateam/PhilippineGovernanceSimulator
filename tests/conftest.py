from __future__ import annotations

import os

# Tests run without a physical display or audio device. These must be set
# before pygame is imported by any test module.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pytest

from philippine_governance_simulator.paths import AppPaths


@pytest.fixture
def app_paths(tmp_path) -> AppPaths:
    return AppPaths.for_data_dir(tmp_path / "data")
