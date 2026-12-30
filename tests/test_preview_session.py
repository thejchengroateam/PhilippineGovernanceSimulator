from __future__ import annotations

import random
from datetime import date, timedelta

import pytest

from philippine_governance_simulator.preview.saves import (
    SAMPLE_SAVES,
    resolve_preview_saves,
    session_from_save,
)
from philippine_governance_simulator.preview.session import (
    PreviewSession,
    build_home_view,
    random_character,
    random_settlement,
    story_history,
)
from philippine_governance_simulator.ui.new_game_view import (
    CharacterDraft,
    SettlementPreview,
    StartingStats,
    display_character_name,
    format_population,
    format_treasury,
    initials_for,
    leader_title_for,
    office_titles_for,
)


def test_random_character_is_valid_and_deterministic() -> None:
    first = random_character(random.Random(7))
    second = random_character(random.Random(7))

    assert first == second
    assert first.name
    assert 21 <= first.age <= 80
    assert first.background


def test_random_settlement_generates_history_for_every_kind() -> None:
    rng = random.Random(3)
    for kind in ("City", "Municipality", "Barangay", "Poblacion", "Region"):
        preview = random_settlement(kind, rng)
        assert preview.kind == kind
        assert preview.name
        assert preview.region
        assert preview.leader_title == leader_title_for(kind)
        assert len(preview.history) >= 5
        assert preview.name in preview.history[0]


def test_story_history_uses_the_place_name() -> None:
    history = story_history("Barangay", "Barangay Mabini")

    assert len(history) >= 5
    assert "Barangay Mabini" in history[0]


def test_home_view_adapts_profile_place_and_stats() -> None:
    services = (70, 65, 80, 55, 60, 50, 45, 40)
    session = PreviewSession(
        character=CharacterDraft(
            name="Teresa G. Mendoza",
            age=50,
            background="Cooperative leader",
        ),
        mode="sandbox",
        settlement=SettlementPreview(
            kind="Poblacion",
            name="Poblacion Central",
            region="Malinao",
            leader_title="Poblacion Chairperson",
            history=(),
        ),
        stats=StartingStats(
            treasury_millions=120.0,
            population=890_000,
            approval=58,
            services=services,
        ),
        days_in_office=12,
    )
    today = date(2026, 12, 30)
    view = build_home_view(session, today=today)

    assert view.profile.name == "Hon. Teresa G. Mendoza"
    assert view.profile.position == "Poblacion Chairperson"
    assert view.profile.initials == "TM"
    assert view.place.name == "Poblacion Central"
    assert view.place.region == "Malinao"
    assert view.days_in_office == 12
    assert view.taken_office_label == (today - timedelta(days=12)).strftime("%m/%d/%Y")
    assert view.liquid_cash.amount == "PHP 120.0M"
    assert tuple(service.percent for service in view.services) == services
    assert view.population.total == "890k"
    assert view.approval.percent == 58
    assert view.section_for("mayor").title == "Poblacion Chair's Office"
    assert view.section_for("mayor").short_label == "Chair's Office"


def test_home_view_uses_the_current_day_for_a_new_session() -> None:
    session = PreviewSession(
        character=CharacterDraft(),
        mode="story",
        settlement=random_settlement("City", random.Random(2)),
        stats=StartingStats(),
    )
    today = date(2026, 12, 30)

    view = build_home_view(session, today=today)

    assert view.days_in_office == 0
    assert view.taken_office_label == "12/30/2026"
    assert view.profile.position == "City Mayor"


@pytest.mark.parametrize(
    ("kind", "office"),
    [
        ("City", "Mayor's Office"),
        ("Municipality", "Mayor's Office"),
        ("Barangay", "Barangay Captain's Office"),
        ("Poblacion", "Poblacion Chair's Office"),
        ("Region", "Regional Governor's Office"),
    ],
)
def test_office_titles_follow_the_settlement_kind(kind, office) -> None:
    assert office_titles_for(kind)[0] == office


def test_name_and_number_formatting_helpers() -> None:
    assert display_character_name("Maria S. Dela Cruz") == "Hon. Maria S. Dela Cruz"
    assert display_character_name("Hon. Teresa G. Mendoza") == "Hon. Teresa G. Mendoza"
    assert initials_for("Maria S. Dela Cruz") == "MD"
    assert initials_for("Hon. Teresa G. Mendoza") == "TM"
    assert initials_for("Jose") == "JO"
    assert format_treasury(48.6) == "PHP 48.60M"
    assert format_treasury(120.0) == "PHP 120.0M"
    assert format_population(1_860_000) == "1.86M"
    assert format_population(890_000) == "890k"
    assert format_population(500) == "500"


def test_session_from_save_reads_the_day_count_and_mode() -> None:
    city = session_from_save(SAMPLE_SAVES[0])
    barangay = session_from_save(SAMPLE_SAVES[1])

    assert city.days_in_office == 437
    assert city.mode == "story"
    assert city.settlement.name == "San Roque City"
    assert city.settlement.history
    assert barangay.days_in_office == 12
    assert barangay.mode == "sandbox"
    assert barangay.settlement.history == ()


def test_preview_saves_are_opt_in(monkeypatch) -> None:
    monkeypatch.delenv("PGS_PREVIEW_SAVES", raising=False)
    assert resolve_preview_saves() == ()

    monkeypatch.setenv("PGS_PREVIEW_SAVES", "1")
    assert resolve_preview_saves() == SAMPLE_SAVES

    monkeypatch.setenv("PGS_PREVIEW_SAVES", "0")
    assert resolve_preview_saves() == ()


def test_preview_session_rejects_negative_day_counts() -> None:
    with pytest.raises(ValueError, match="days_in_office"):
        PreviewSession(
            character=CharacterDraft(),
            mode="story",
            settlement=random_settlement("City", random.Random(1)),
            stats=StartingStats(),
            days_in_office=-1,
        )
