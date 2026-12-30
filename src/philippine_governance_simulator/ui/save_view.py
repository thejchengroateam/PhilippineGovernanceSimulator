"""View models for the save-manager screen."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .new_game_view import SettlementKind

SaveMode = Literal["story", "sandbox"]


@dataclass(frozen=True, slots=True)
class SaveSummaryView:
    save_id: str
    name: str
    leader_name: str
    settlement_kind: SettlementKind
    settlement_name: str
    region: str
    mode: SaveMode
    last_played: str
    playtime: str
    chapter: str

    def __post_init__(self) -> None:
        for field_name in (
            "save_id",
            "name",
            "leader_name",
            "settlement_name",
            "region",
            "last_played",
            "playtime",
            "chapter",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be blank.")
        if self.mode not in {"story", "sandbox"}:
            raise ValueError(f"unknown save mode: {self.mode!r}")

    @property
    def mode_label(self) -> str:
        return "Story Mode" if self.mode == "story" else "Sandbox Mode"
