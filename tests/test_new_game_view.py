from __future__ import annotations

import pytest

from philippine_governance_simulator.ui.new_game_view import (
    CharacterDraft,
    NewGameRequest,
    SettlementPreview,
    StartingStats,
)


def test_character_defaults_and_validation() -> None:
    character = CharacterDraft()
    assert character.name == "Maria S. Dela Cruz"
    assert character.age == 42
    assert character.initials == "MD"

    with pytest.raises(ValueError, match="character name"):
        CharacterDraft(name="   ")
    with pytest.raises(ValueError, match="at most 40"):
        CharacterDraft(name="A" * 41)
    with pytest.raises(ValueError, match="age"):
        CharacterDraft(age=20)
    with pytest.raises(ValueError, match="age"):
        CharacterDraft(age=81)
    with pytest.raises(ValueError, match="unknown character background"):
        CharacterDraft(background="Mayor")


def test_starting_stats_validation() -> None:
    stats = StartingStats()
    assert stats.treasury_millions == 48.6
    assert stats.population == 1_860_000
    assert stats.approval == 64
    assert len(stats.services) == 8

    with pytest.raises(ValueError, match="treasury"):
        StartingStats(treasury_millions=0.0)
    with pytest.raises(ValueError, match="treasury"):
        StartingStats(treasury_millions=500.1)
    with pytest.raises(ValueError, match="population"):
        StartingStats(population=999)
    with pytest.raises(ValueError, match="approval"):
        StartingStats(approval=101)
    with pytest.raises(ValueError, match="exactly eight"):
        StartingStats(services=(50, 50))
    with pytest.raises(ValueError, match="service Energy"):
        StartingStats(services=(-1, 50, 50, 50, 50, 50, 50, 50))


def test_settlement_and_request_validation() -> None:
    settlement = SettlementPreview(
        kind="City",
        name="Test City",
        region="Test Region",
        leader_title="City Mayor",
    )
    request = NewGameRequest(
        character=CharacterDraft(),
        mode="story",
        settlement=settlement,
        stats=StartingStats(),
    )
    assert request.mode == "story"

    with pytest.raises(ValueError, match="unknown settlement kind"):
        SettlementPreview(
            kind="Province",  # type: ignore[arg-type]
            name="Test",
            region="Region",
            leader_title="Governor",
        )
    with pytest.raises(ValueError, match="unknown new-game mode"):
        NewGameRequest(
            character=CharacterDraft(),
            mode="campaign",  # type: ignore[arg-type]
            settlement=settlement,
            stats=StartingStats(),
        )
