"""Editable sample data for the home-screen design preview.

Nothing here talks to text files, SQLite, or a simulation. Replace these
values (or supply another ``HomeView`` from the future controller) to iterate
on the layout. The profile picture can be customized by pointing
``ProfileView.avatar_path`` at an image file.
"""

from __future__ import annotations

from datetime import date

from .home_view import (
    ActionItemView,
    ActionSectionView,
    ApprovalView,
    CashView,
    HomeView,
    PlaceView,
    PopulationView,
    ProfileView,
    ServiceView,
    WeatherView,
)

SAMPLE_TAKEN_OFFICE = date(2025, 10, 19)


def build_preview_home_view(today: date | None = None) -> HomeView:
    """Build the sample home-screen view, dated relative to ``today``."""

    preview_day = today or date.today()
    days_in_office = max(0, (preview_day - SAMPLE_TAKEN_OFFICE).days)

    sections = (
        ActionSectionView(
            key="mayor",
            title="Mayor's Office",
            short_label="Mayor's Office",
            icon="account_balance",
            priority=ActionItemView(
                title="Drainage repairs in Barangay San Roque",
                detail="Three contractor estimates are waiting for your review.",
                status_label="URGENT",
                tone="urgent",
            ),
            recently_done=ActionItemView(
                title="Signed EO 2026-014 on waste segregation",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="finance",
            title="Finance & Budget",
            short_label="Finance & Budget",
            icon="finance",
            priority=ActionItemView(
                title="Q1 supplemental budget is still unapproved",
                detail="The council needs your position before its next session.",
                status_label="DUE SOON",
                tone="watch",
            ),
            recently_done=ActionItemView(
                title="Released PHP 12M for health-center upgrades",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="planning",
            title="Planning & Development",
            short_label="Planning",
            icon="map",
            priority=ActionItemView(
                title="Land Use Plan update is past due",
                detail="The 2027-2035 draft is waiting for your sign-off.",
                status_label="WATCH",
                tone="watch",
            ),
            recently_done=ActionItemView(
                title="Approved 4 barangay development plans",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="engineering",
            title="Engineering & Infrastructure",
            short_label="Engineering",
            icon="construction",
            priority=ActionItemView(
                title="Bridge inspection on E. Rodriguez Ave. is overdue",
                detail="The routine check is nine days behind schedule.",
                status_label="URGENT",
                tone="urgent",
            ),
            recently_done=ActionItemView(
                title="Completed 2.3 km of drainage desilting",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="health",
            title="Health & Social Services",
            short_label="Health",
            icon="health_services",
            priority=ActionItemView(
                title="Dengue response stock is below threshold",
                detail="Only 38% of the buffer stock remains.",
                status_label="URGENT",
                tone="urgent",
            ),
            recently_done=ActionItemView(
                title="Opened 3 barangay health stations",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="agriculture",
            title="Agriculture & Environment",
            short_label="Agriculture",
            icon="eco",
            priority=ActionItemView(
                title="Illegal dumping reports rose 18% this week",
                detail="Three hotspots need an inter-office response.",
                status_label="WATCH",
                tone="watch",
            ),
            recently_done=ActionItemView(
                title="Planted 1,200 trees along the Marikina River",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="disaster",
            title="Disaster Management",
            short_label="Disaster",
            icon="disaster",
            priority=ActionItemView(
                title="Tropical depression may enter PAR on Friday",
                detail="Evacuation centers are only 60% ready.",
                status_label="URGENT",
                tone="urgent",
            ),
            recently_done=ActionItemView(
                title="Updated evacuation maps for 12 barangays",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="human_resources",
            title="Human Resources",
            short_label="Human Resources",
            icon="groups",
            priority=ActionItemView(
                title="60 plantilla positions remain unfilled",
                detail="Vacant roles are slowing frontline services.",
                status_label="DUE SOON",
                tone="watch",
            ),
            recently_done=ActionItemView(
                title="Rolled out the new payroll system",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="legislative",
            title="Legislative & Political Affairs",
            short_label="Legislative",
            icon="legislative",
            priority=ActionItemView(
                title="Council agenda needs your review",
                detail="Five measures are scheduled for Monday's session.",
                status_label="DUE SOON",
                tone="watch",
            ),
            recently_done=ActionItemView(
                title="Signed 3 council-approved ordinances",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
        ActionSectionView(
            key="audit",
            title="Audit & Compliance",
            short_label="Audit",
            icon="audit",
            priority=ActionItemView(
                title="COA observation on procurement is unresolved",
                detail="Two of nine findings are past their deadline.",
                status_label="URGENT",
                tone="urgent",
            ),
            recently_done=ActionItemView(
                title="Closed 7 of 9 audit findings",
                detail="",
                status_label="DONE",
                tone="done",
            ),
        ),
    )

    return HomeView(
        profile=ProfileView(
            name="Hon. Maria S. Dela Cruz",
            position="City Mayor",
            initials="MD",
            avatar_path=None,
        ),
        place=PlaceView(name="Quezon City", region="Metro Manila"),
        weather=WeatherView(
            temperature_c=31,
            condition="Partly Cloudy",
            humidity_percent=68,
            icon="partly_cloudy",
        ),
        days_in_office=days_in_office,
        taken_office_label=SAMPLE_TAKEN_OFFICE.strftime("%m/%d/%Y"),
        liquid_cash=CashView(
            amount="PHP 48.60M",
            period_change="+PHP 1.24M this month",
            trend_up=True,
        ),
        services=(
            ServiceView(label="Energy", percent=92),
            ServiceView(label="Water", percent=87),
            ServiceView(label="Telecommunications", percent=96),
            ServiceView(label="Health", percent=78),
            ServiceView(label="Food Supply", percent=84),
            ServiceView(label="Safety", percent=73),
            ServiceView(label="Waste Mgmt (Solid)", percent=61),
            ServiceView(label="Waste Mgmt (Liquid)", percent=54),
        ),
        population=PopulationView(
            total="1.86M",
            density="28.4k/km²",
            growth="+1.8%",
            growth_up=True,
        ),
        approval=ApprovalView(percent=64, trend="+2.1 pts this week", trend_up=True),
        sections=sections,
        selected_section="mayor",
    )
