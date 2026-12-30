"""TEMPORARY preview data generation for the start/new-game UI.

This module supplies sample characters, settlements, history text, and home
screen adaptation while the real simulation engine does not exist. It is part
of the temporary preview flow and should be replaced by engine-driven data.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from datetime import date, timedelta

from ..ui.home_view import (
    ApprovalView,
    HomeView,
    PlaceView,
    ProfileView,
    ServiceView,
)
from ..ui.new_game_view import (
    CHARACTER_BACKGROUNDS,
    SERVICE_LABELS,
    SETTLEMENT_KINDS,
    CharacterDraft,
    SaveMode,
    SettlementKind,
    SettlementPreview,
    StartingStats,
    display_character_name,
    format_population,
    format_treasury,
    initials_for,
    leader_title_for,
    office_titles_for,
)
from ..ui.preview_data import build_preview_home_view

_FIRST_NAMES = (
    "Maria",
    "Rafael",
    "Teresa",
    "Miguel",
    "Liza",
    "Andres",
    "Carla",
    "Jose",
    "Ana",
    "Paolo",
    "Rowena",
    "Emilio",
    "Sofia",
    "Nicolas",
    "Benita",
    "Ramon",
)

_MIDDLE_INITIALS = ("A.", "B.", "C.", "D.", "G.", "M.", "P.", "S.", "V.")

_LAST_NAMES = (
    "Dela Cruz",
    "Santos",
    "Reyes",
    "Villanueva",
    "Mendoza",
    "Bautista",
    "Garcia",
    "Navarro",
    "Ramos",
    "Tolentino",
    "Castillo",
    "Domingo",
    "Salazar",
    "Mercado",
)

_SETTLEMENTS: dict[SettlementKind, tuple[tuple[str, str], ...]] = {
    "City": (
        ("San Roque City", "Metro Manila"),
        ("Santa Elena City", "Cavite"),
        ("Puerto Verde City", "Batangas"),
    ),
    "Municipality": (
        ("Malinao", "Quezon"),
        ("San Isidro", "Pampanga"),
        ("Santa Cruz", "Laguna"),
    ),
    "Barangay": (
        ("Barangay Mabini", "Quezon City"),
        ("Barangay San Roque", "Marikina"),
        ("Barangay Poblacion", "Pasig"),
    ),
    "Poblacion": (
        ("Poblacion Uno", "San Roque"),
        ("Poblacion Central", "Malinao"),
        ("Poblacion Sur", "Santa Cruz"),
    ),
    "Region": (
        ("Southern Highlands", "Luzon"),
        ("Eastern Seaboard", "Luzon"),
        ("Northern Cordillera", "Luzon"),
    ),
}

_HISTORY_TEMPLATES: dict[SettlementKind, tuple[str, ...]] = {
    "City": (
        "{name} began as a river settlement long before it received its city charter. "
        "Its first public market and wharf were built by families who still keep "
        "records of the old port dues.",
        "Through the last century, the city grew outward from the river. "
        "Factories, schools, and housing districts arrived in waves, each one "
        "leaving a different mark on its streets and its politics.",
        "You won the mayoralty after a hard campaign. The city that greets you "
        "already has a long memory, a crowded treasury, and expectations that "
        "were shaped long before you took office.",
        "Ward politics grew around the market, the parish, and the old sugar "
        "houses. Every generation left its own slate of surnames in the records, "
        "and every election rewrote the city's priorities.",
        "The city now stretches far beyond its original streets. Its older "
        "districts carry the weight of the past, while its newer barangays demand "
        "schools, water, and a voice in the council.",
    ),
    "Municipality": (
        "{name} was once a stopping point for traders crossing the province. "
        "Its plaza and church grew around that road, and its first municipal "
        "council met under the shade of the old acacia.",
        "The municipality's story is one of harvests, floods, and migration. "
        "Families from the surrounding barrios came to its market, and the town "
        "slowly assembled the schools and health posts that its residents still rely on.",
        "You won the municipal mayoralty after a close race. The town already has "
        "a history of its own, and you now hold the office that must answer for it.",
        "The municipal hall has survived typhoons, changes of name, and long "
        "stretches when the treasury could barely meet payroll. Its residents "
        "learned to measure officials by what happened to the plaza, the market, "
        "and the road to the next town.",
        "The town you inherited is small enough to know your name and old enough "
        "to remember your promises. Its barangays expect the new mayor to listen "
        "before deciding.",
    ),
    "Barangay": (
        "{name} was carved out of a larger riverside community and named after a "
        "local leader who once settled disputes under the community hall. "
        "Its first streets were laid out by residents working together on weekends.",
        "Over the decades, the barangay became a dense neighborhood of market "
        "stalls, small workshops, and tightly packed homes. Its council has "
        "always had to work with limited funds and strong local expectations.",
        "You were elected barangay captain after a campaign that went door to door. "
        "The neighborhood already has a long history, and its everyday problems "
        "are waiting for you at the hall.",
        "Records of the barangay's first councils are kept in a cabinet behind "
        "the hall, alongside old health records and lists of residents who helped "
        "after floods. The community has a long habit of solving its problems "
        "close to home.",
        "The streets are busier now, and the old leaders have left large shoes to "
        "fill. You begin your term with a neighborhood that knows its history and "
        "will judge yours carefully.",
    ),
    "Poblacion": (
        "{name} grew up around the old town center. Its streets still carry the "
        "names of the first families who built the plaza, and its homes sit close "
        "to the church, the market, and the municipal offices.",
        "As the town expanded, the poblacion remained the place where public life "
        "happened. Its residents have seen administrations come and go, and they "
        "remember which ones kept the streets clean and the markets open.",
        "You now lead the poblacion after winning its election. The community has "
        "a history older than your term, and you will be measured against it.",
        "The plaza has hosted rallies, fiestas, and long queues for water during "
        "dry months. The poblacion's history is told in the names of its alleys "
        "and the families that have kept shops open for generations.",
        "Leading the poblacion means working at a scale where every dispute is "
        "personal. The residents already know the neighborhood's story; now they "
        "will watch how you add to it.",
    ),
    "Region": (
        "{name} was assembled from provinces that share a long coastline, a "
        "network of interior roads, and a history of trade that predates the "
        "current regional offices. Its first regional council met in a borrowed "
        "provincial building.",
        "The region has since grown into a patchwork of cities and rural "
        "municipalities, each with its own leaders and priorities. Its politics "
        "are shaped by distance, weather, and the slow work of coordination.",
        "You won the regional governorship after a campaign that crossed every "
        "province. The region already has a long history, and the office you now "
        "hold must speak for all of it.",
        "The region grew from separate towns and provinces into a single "
        "administrative map, and the old rivalries between them never entirely "
        "disappeared. Each provincial capital brings its own history, its own "
        "budget, and its own expectations.",
        "Your mandate now covers that whole map. The region's problems do not "
        "stop at a boundary, and neither will the consequences of the choices you "
        "make.",
    ),
}


@dataclass(frozen=True, slots=True)
class PreviewSession:
    """In-memory state used only to preview the home screen."""

    character: CharacterDraft
    mode: SaveMode
    settlement: SettlementPreview
    stats: StartingStats
    save_name: str = ""
    days_in_office: int = 0

    def __post_init__(self) -> None:
        if self.mode not in {"story", "sandbox"}:
            raise ValueError(f"unknown session mode: {self.mode!r}")
        if (
            isinstance(self.days_in_office, bool)
            or not isinstance(self.days_in_office, int)
            or self.days_in_office < 0
        ):
            raise ValueError("days_in_office must be a non-negative integer.")


def random_character(rng: random.Random | None = None) -> CharacterDraft:
    generator = rng or random.Random()
    name = (
        f"{generator.choice(_FIRST_NAMES)} {generator.choice(_MIDDLE_INITIALS)} "
        f"{generator.choice(_LAST_NAMES)}"
    )
    return CharacterDraft(
        name=name,
        age=generator.randint(28, 64),
        background=generator.choice(CHARACTER_BACKGROUNDS),
    )


def story_history(kind: SettlementKind, name: str) -> tuple[str, ...]:
    return tuple(paragraph.format(name=name) for paragraph in _HISTORY_TEMPLATES[kind])


def random_settlement(
    kind: SettlementKind,
    rng: random.Random | None = None,
) -> SettlementPreview:
    if kind not in SETTLEMENT_KINDS:
        raise ValueError(f"unknown settlement kind: {kind!r}")
    generator = rng or random.Random()
    name, region = generator.choice(_SETTLEMENTS[kind])
    return SettlementPreview(
        kind=kind,
        name=name,
        region=region,
        leader_title=leader_title_for(kind),
        history=story_history(kind, name),
    )


def build_home_view(session: PreviewSession, today: date | None = None) -> HomeView:
    """Adapt the home-screen preview to a preview session."""

    preview_day = today or date.today()
    base = build_preview_home_view(preview_day)
    taken_office = preview_day - timedelta(days=session.days_in_office)
    services = tuple(
        replace(base.services[index], label=SERVICE_LABELS[index], percent=percent)
        for index, percent in enumerate(session.stats.services)
    )
    office_title, office_short = office_titles_for(session.settlement.kind)
    sections = tuple(
        replace(section, title=office_title, short_label=office_short)
        if section.key == "mayor"
        else section
        for section in base.sections
    )
    return replace(
        base,
        profile=ProfileView(
            name=display_character_name(session.character.name),
            position=session.settlement.leader_title,
            initials=initials_for(session.character.name),
        ),
        place=PlaceView(
            name=session.settlement.name,
            region=session.settlement.region,
        ),
        days_in_office=session.days_in_office,
        taken_office_label=taken_office.strftime("%m/%d/%Y"),
        liquid_cash=replace(
            base.liquid_cash,
            amount=format_treasury(session.stats.treasury_millions),
        ),
        services=services,
        population=replace(
            base.population,
            total=format_population(session.stats.population),
        ),
        approval=ApprovalView(
            percent=session.stats.approval,
            trend=base.approval.trend,
            trend_up=base.approval.trend_up,
        ),
        sections=sections,
        selected_section="mayor",
    )
