"""Presentation data contract for the home screen.

These objects describe what the HUD shows. They are deliberately free of
simulation rules; a future controller can build a ``HomeView`` from engine
state, while the current preview data supplies editable sample values.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from datetime import datetime
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ..engines.city import CityState
from typing import Literal

Tone = Literal["urgent", "watch", "done"]
WeatherIcon = Literal["sunny", "partly_cloudy", "cloudy", "rainy"]


def _require_text(value: str, field: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field} must not be blank.")


def _require_percent(value: int, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise ValueError(f"{field} must be an integer from 0 to 100.")


@dataclass(frozen=True, slots=True)
class ProfileView:
    name: str
    position: str
    initials: str
    avatar_path: Path | None = None

    def __post_init__(self) -> None:
        _require_text(self.name, "profile name")
        _require_text(self.position, "profile position")
        _require_text(self.initials, "profile initials")
        if self.avatar_path is not None:
            object.__setattr__(self, "avatar_path", Path(self.avatar_path).expanduser())


@dataclass(frozen=True, slots=True)
class PlaceView:
    name: str
    region: str

    def __post_init__(self) -> None:
        _require_text(self.name, "place name")
        _require_text(self.region, "place region")


@dataclass(frozen=True, slots=True)
class WeatherView:
    temperature_c: int
    condition: str
    humidity_percent: int
    icon: WeatherIcon = "partly_cloudy"

    def __post_init__(self) -> None:
        _require_text(self.condition, "weather condition")
        _require_percent(self.humidity_percent, "humidity")
        if self.icon not in {"sunny", "partly_cloudy", "cloudy", "rainy"}:
            raise ValueError(f"unknown weather icon: {self.icon!r}")


@dataclass(frozen=True, slots=True)
class CashView:
    amount: str
    period_change: str
    trend_up: bool

    def __post_init__(self) -> None:
        _require_text(self.amount, "cash amount")
        _require_text(self.period_change, "cash period change")


@dataclass(frozen=True, slots=True)
class ServiceView:
    label: str
    percent: int

    def __post_init__(self) -> None:
        _require_text(self.label, "service label")
        _require_percent(self.percent, "service availability")


@dataclass(frozen=True, slots=True)
class PopulationView:
    total: str
    density: str
    growth: str
    growth_up: bool

    def __post_init__(self) -> None:
        _require_text(self.total, "population total")
        _require_text(self.density, "population density")
        _require_text(self.growth, "population growth")


@dataclass(frozen=True, slots=True)
class ApprovalView:
    percent: int
    trend: str
    trend_up: bool

    def __post_init__(self) -> None:
        _require_percent(self.percent, "approval rating")
        _require_text(self.trend, "approval trend")


@dataclass(frozen=True, slots=True)
class ActionItemView:
    title: str
    detail: str
    status_label: str
    tone: Tone

    def __post_init__(self) -> None:
        _require_text(self.title, "action title")
        _require_text(self.status_label, "action status label")
        if self.tone not in {"urgent", "watch", "done"}:
            raise ValueError(f"unknown action tone: {self.tone!r}")


@dataclass(frozen=True, slots=True)
class ActionSectionView:
    key: str
    title: str
    short_label: str
    icon: str
    priority: ActionItemView
    recently_done: ActionItemView

    def __post_init__(self) -> None:
        _require_text(self.key, "action section key")
        _require_text(self.title, "action section title")
        _require_text(self.short_label, "action section short label")
        _require_text(self.icon, "action section icon")


@dataclass(frozen=True, slots=True)
class HomeView:
    profile: ProfileView
    place: PlaceView
    weather: WeatherView
    days_in_office: int
    taken_office_label: str
    liquid_cash: CashView
    services: tuple[ServiceView, ...]
    population: PopulationView
    approval: ApprovalView
    sections: tuple[ActionSectionView, ...]
    selected_section: str
    game_time: datetime | None = None
    time_speed: int = 1
    time_paused: bool = False
    city_summary: tuple[str,...] = ()
    city: CityState | None = None

    def __post_init__(self) -> None:
        if isinstance(self.days_in_office, bool) or self.days_in_office < 0:
            raise ValueError("days_in_office must be a non-negative integer.")
        _require_text(self.taken_office_label, "taken office label")
        if len(self.services) != 8:
            raise ValueError("the home screen layout expects exactly eight city services.")
        if len(self.sections) != 10:
            raise ValueError(
                "the home screen tile grid expects exactly ten action sections."
            )

        keys = [section.key for section in self.sections]
        if len(keys) != len(set(keys)):
            raise ValueError("action section keys must be unique.")
        if self.selected_section not in (*keys, "overview"):
            raise ValueError("selected_section must reference an action section.")

    def section_for(self, key: str) -> ActionSectionView:
        for section in self.sections:
            if section.key == key:
                return section
        raise KeyError(key)
