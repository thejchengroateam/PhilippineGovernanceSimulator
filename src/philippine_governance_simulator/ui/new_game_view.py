"""View models for the new-game setup screens.

These are presentation contracts only. No simulation rules live here; the
temporary preview flow fills them with sample values so the screens can be
exercised before the engine exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SettlementKind = Literal["City", "Municipality", "Barangay", "Poblacion", "Region"]
SaveMode = Literal["story", "sandbox"]

SETTLEMENT_KINDS: tuple[SettlementKind, ...] = (
    "City",
    "Municipality",
    "Barangay",
    "Poblacion",
    "Region",
)

CHARACTER_BACKGROUNDS: tuple[str, ...] = (
    "Former councilor",
    "Community organizer",
    "Business owner",
    "Public school teacher",
    "Barangay health worker",
    "Cooperative leader",
)

SERVICE_LABELS: tuple[str, ...] = (
    "Energy",
    "Water",
    "Telecommunications",
    "Health",
    "Food Supply",
    "Safety",
    "Waste Mgmt (Solid)",
    "Waste Mgmt (Liquid)",
)

SERVICE_ICONS: tuple[str, ...] = (
    "bolt",
    "water_drop",
    "telecom",
    "health",
    "food",
    "shield",
    "trash",
    "water",
)

DEFAULT_SERVICES: tuple[int, ...] = (92, 87, 96, 78, 84, 73, 61, 54)

_LEADER_TITLES: dict[SettlementKind, str] = {
    "City": "City Mayor",
    "Municipality": "Municipal Mayor",
    "Barangay": "Barangay Captain",
    "Poblacion": "Poblacion Chairperson",
    "Region": "Regional Governor",
}

_OFFICE_TITLES: dict[SettlementKind, tuple[str, str]] = {
    "City": ("Mayor's Office", "Mayor's Office"),
    "Municipality": ("Mayor's Office", "Mayor's Office"),
    "Barangay": ("Barangay Captain's Office", "Captain's Office"),
    "Poblacion": ("Poblacion Chair's Office", "Chair's Office"),
    "Region": ("Regional Governor's Office", "Governor's Office"),
}


def leader_title_for(kind: SettlementKind) -> str:
    return _LEADER_TITLES[kind]


def office_titles_for(kind: SettlementKind) -> tuple[str, str]:
    return _OFFICE_TITLES[kind]


def display_character_name(name: str) -> str:
    stripped = name.strip()
    if stripped.lower().startswith("hon."):
        return stripped
    return f"Hon. {stripped}"


def initials_for(name: str) -> str:
    ignored = {"hon", "hon.", "dr", "dr.", "atty", "atty.", "mr", "mr.", "ms", "ms.", "mrs", "mrs."}
    tokens = []
    for token in name.split():
        cleaned = token.strip(".,")
        if cleaned.lower() in ignored:
            continue
        if len(cleaned) <= 1:
            continue
        tokens.append(cleaned)
    if not tokens:
        return "?"
    if len(tokens) == 1:
        return tokens[0][:2].upper()
    return (tokens[0][0] + tokens[1][0]).upper()


def format_treasury(millions: float) -> str:
    decimals = 2 if millions < 100 else 1
    return f"PHP {millions:.{decimals}f}M"


def format_population(people: int) -> str:
    if people >= 1_000_000:
        return f"{people / 1_000_000:.2f}M"
    if people >= 1_000:
        return f"{people / 1_000:.0f}k"
    return str(people)


def _require_text(value: str, field: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field} must not be blank.")


def _require_range(value: int, low: int, high: int, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{field} must be an integer from {low} to {high}.")


@dataclass(frozen=True, slots=True)
class CharacterDraft:
    name: str = "Maria S. Dela Cruz"
    age: int = 42
    background: str = "Former councilor"

    def __post_init__(self) -> None:
        _require_text(self.name, "character name")
        if len(self.name.strip()) > 40:
            raise ValueError("character name must be at most 40 characters.")
        _require_range(self.age, 21, 80, "age")
        if self.background not in CHARACTER_BACKGROUNDS:
            raise ValueError(f"unknown character background: {self.background!r}")

    @property
    def initials(self) -> str:
        return initials_for(self.name)


@dataclass(frozen=True, slots=True)
class StartingStats:
    treasury_millions: float = 48.6
    population: int = 1_860_000
    approval: int = 64
    services: tuple[int, ...] = DEFAULT_SERVICES

    def __post_init__(self) -> None:
        if isinstance(self.treasury_millions, bool) or not isinstance(
            self.treasury_millions, (int, float)
        ):
            raise ValueError("treasury must be a number.")
        if not 1.0 <= self.treasury_millions <= 500.0:
            raise ValueError("treasury must be between 1 and 500 million pesos.")
        _require_range(self.population, 1_000, 10_000_000, "population")
        _require_range(self.approval, 0, 100, "approval")
        if len(self.services) != len(SERVICE_LABELS):
            raise ValueError("exactly eight service values are required.")
        for index, percent in enumerate(self.services):
            _require_range(percent, 0, 100, f"service {SERVICE_LABELS[index]}")


@dataclass(frozen=True, slots=True)
class SettlementPreview:
    kind: SettlementKind
    name: str
    region: str
    leader_title: str
    history: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.kind not in SETTLEMENT_KINDS:
            raise ValueError(f"unknown settlement kind: {self.kind!r}")
        _require_text(self.name, "settlement name")
        _require_text(self.region, "settlement region")
        _require_text(self.leader_title, "leader title")


@dataclass(frozen=True, slots=True)
class NewGameRequest:
    character: CharacterDraft
    mode: SaveMode
    settlement: SettlementPreview
    stats: StartingStats

    def __post_init__(self) -> None:
        if self.mode not in {"story", "sandbox"}:
            raise ValueError(f"unknown new-game mode: {self.mode!r}")
