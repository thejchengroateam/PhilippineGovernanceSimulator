"""TEMPORARY save previews for the save-manager UI.

No save files are read or written here. The preview list is intentionally
empty unless ``PGS_PREVIEW_SAVES=1`` is set, so a normal first launch shows
the two-button start menu (Start Game and Settings).
"""

from __future__ import annotations

import os
import re

from ..ui.new_game_view import (
    CharacterDraft,
    SettlementPreview,
    StartingStats,
    leader_title_for,
)
from ..ui.save_view import SaveSummaryView
from .session import PreviewSession, story_history

SAMPLE_SAVES: tuple[SaveSummaryView, ...] = (
    SaveSummaryView(
        save_id="sample-river",
        name="The River Mandate",
        leader_name="Maria S. Dela Cruz",
        settlement_kind="City",
        settlement_name="San Roque City",
        region="Metro Manila",
        mode="story",
        last_played="Today, 8:12 PM",
        playtime="12h 40m",
        chapter="Day 437",
    ),
    SaveSummaryView(
        save_id="sample-mabini",
        name="Mabini, Day One",
        leader_name="Rafael B. Santos",
        settlement_kind="Barangay",
        settlement_name="Barangay Mabini",
        region="Quezon City",
        mode="sandbox",
        last_played="Yesterday, 9:46 PM",
        playtime="4h 05m",
        chapter="Day 12",
    ),
    SaveSummaryView(
        save_id="sample-highlands",
        name="Highlands Inherited",
        leader_name="Teresa G. Mendoza",
        settlement_kind="Region",
        settlement_name="Southern Highlands",
        region="Luzon",
        mode="story",
        last_played="Dec 28, 6:30 PM",
        playtime="7h 22m",
        chapter="Day 88",
    ),
)


def resolve_preview_saves() -> tuple[SaveSummaryView, ...]:
    """Return sample saves only when explicitly requested for UI preview."""

    flag = os.environ.get("PGS_PREVIEW_SAVES", "").strip().lower()
    if flag in {"1", "true", "yes", "on"}:
        return SAMPLE_SAVES
    return ()


def session_from_save(save: SaveSummaryView) -> PreviewSession:
    """Build a temporary preview session from a save summary."""

    settlement = SettlementPreview(
        kind=save.settlement_kind,
        name=save.settlement_name,
        region=save.region,
        leader_title=leader_title_for(save.settlement_kind),
        history=(
            story_history(save.settlement_kind, save.settlement_name)
            if save.mode == "story"
            else ()
        ),
    )
    day_match = re.search(r"\d+", save.chapter)
    days_in_office = int(day_match.group(0)) if day_match else 0
    return PreviewSession(
        character=CharacterDraft(
            name=save.leader_name,
            age=45,
            background="Former councilor",
        ),
        mode=save.mode,
        settlement=settlement,
        stats=StartingStats(),
        save_name=save.name,
        days_in_office=days_in_office,
    )
