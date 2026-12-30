from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from philippine_governance_simulator.ui import (
    ApprovalView,
    ProfileView,
    ServiceView,
    build_preview_home_view,
)
from philippine_governance_simulator.ui.icons import ICON_GLYPHS

EXPECTED_SECTIONS = [
    "Mayor's Office",
    "Finance & Budget",
    "Planning & Development",
    "Engineering & Infrastructure",
    "Health & Social Services",
    "Agriculture & Environment",
    "Disaster Management",
    "Human Resources",
    "Legislative & Political Affairs",
    "Audit & Compliance",
]

EXPECTED_SHORT_LABELS = [
    "Mayor's Office",
    "Finance & Budget",
    "Planning",
    "Engineering",
    "Health",
    "Agriculture",
    "Disaster",
    "Human Resources",
    "Legislative",
    "Audit",
]

EXPECTED_ICONS = [
    "account_balance",
    "finance",
    "map",
    "construction",
    "health_services",
    "eco",
    "disaster",
    "groups",
    "legislative",
    "audit",
]

EXPECTED_SERVICES = [
    "Energy",
    "Water",
    "Telecommunications",
    "Health",
    "Food Supply",
    "Safety",
    "Waste Mgmt (Solid)",
    "Waste Mgmt (Liquid)",
]


def test_preview_contains_every_requested_hud_area() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    assert view.profile.name == "Hon. Maria S. Dela Cruz"
    assert view.profile.position == "City Mayor"
    assert view.place.name == "Quezon City"
    assert view.place.region == "Metro Manila"
    assert view.selected_section == "mayor"

    assert [section.title for section in view.sections] == EXPECTED_SECTIONS
    assert [section.short_label for section in view.sections] == EXPECTED_SHORT_LABELS
    assert [section.icon for section in view.sections] == EXPECTED_ICONS
    assert all(section.icon in ICON_GLYPHS for section in view.sections)
    assert view.weather.icon in ICON_GLYPHS
    assert [service.label for service in view.services] == EXPECTED_SERVICES
    assert all(section.priority.tone in {"urgent", "watch"} for section in view.sections)
    assert all(section.recently_done.tone == "done" for section in view.sections)


def test_days_in_office_is_derived_from_the_sample_start_date() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    assert view.days_in_office == 437
    assert view.taken_office_label == "10/19/2025"
    assert build_preview_home_view(date(2025, 10, 18)).days_in_office == 0


def test_profile_avatar_accepts_a_string_path() -> None:
    profile = ProfileView(
        name="Test Leader",
        position="Barangay Captain",
        initials="TL",
        avatar_path="portraits/leader.png",  # type: ignore[arg-type]
    )

    assert profile.avatar_path == Path("portraits/leader.png")


@pytest.mark.parametrize("value", [-1, 101])
def test_service_percentages_are_bounded(value: int) -> None:
    with pytest.raises(ValueError, match="0 to 100"):
        ServiceView(label="Energy", percent=value)


@pytest.mark.parametrize("value", [-1, 101])
def test_approval_percentage_is_bounded(value: int) -> None:
    with pytest.raises(ValueError, match="0 to 100"):
        ApprovalView(percent=value, trend="+1.0 pts", trend_up=True)


def test_action_sections_must_have_unique_keys() -> None:
    view = build_preview_home_view(date(2026, 12, 30))
    duplicate = view.sections[0]
    sections = (duplicate, duplicate, *view.sections[2:])

    with pytest.raises(ValueError, match="unique"):
        replace(view, sections=sections)


def test_selected_section_must_exist() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    with pytest.raises(ValueError, match="selected_section"):
        replace(view, selected_section="not-a-section")


def test_days_in_office_cannot_be_negative() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    with pytest.raises(ValueError, match="days_in_office"):
        replace(view, days_in_office=-1)


def test_home_layout_expects_ten_action_sections() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    with pytest.raises(ValueError, match="ten"):
        replace(view, sections=view.sections[:-1])


def test_home_layout_expects_eight_services() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    with pytest.raises(ValueError, match="eight"):
        replace(view, services=view.services[:-1])


def test_weather_icon_is_validated() -> None:
    view = build_preview_home_view(date(2026, 12, 30))

    with pytest.raises(ValueError, match="weather icon"):
        replace(view, weather=replace(view.weather, icon="stormy"))  # type: ignore[arg-type]
