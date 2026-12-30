"""Temporary UI-preview flow. Replace with the real game controller later."""

from .controller import TemporaryPreviewController
from .saves import SAMPLE_SAVES, resolve_preview_saves
from .session import (
    PreviewSession,
    build_home_view,
    random_character,
    random_settlement,
)

__all__ = [
    "PreviewSession",
    "SAMPLE_SAVES",
    "TemporaryPreviewController",
    "build_home_view",
    "random_character",
    "random_settlement",
    "resolve_preview_saves",
]
