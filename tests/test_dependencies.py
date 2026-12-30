"""Smoke tests that every library in the project's stack is importable."""

from __future__ import annotations

import importlib

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "pygame",
        "pygame_gui",
        "numpy",
        "opensimplex",
        "PIL.Image",
        "geopandas",
        "sqlite3",
        "PyInstaller",
        "pytest",
    ],
)
def test_stack_module_is_importable(module_name: str) -> None:
    assert importlib.import_module(module_name) is not None
