"""Deterministic game minutes, independent of wall-clock dates and frame rate."""
from __future__ import annotations
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
import math

STORY_START = "2035-07-01T08:00:00"
TIME_SPEEDS = (1, 5, 30, 120)
MAX_MINUTES = 30_000_000

@dataclass(frozen=True, slots=True)
class ClockState:
    started_at: str = STORY_START
    elapsed_minutes: int = 0
    speed: int = 1
    paused: bool = False
    minute_fraction: float = 0.0

    def __post_init__(self):
        if not isinstance(self.started_at, str):
            raise ValueError("Invalid game start date.")
        start = datetime.fromisoformat(self.started_at)
        if start.tzinfo is not None or not 2030 <= start.year <= 2100:
            raise ValueError("Game start must be a future, timezone-free story date.")
        if type(self.elapsed_minutes) is not int or not 0 <= self.elapsed_minutes <= MAX_MINUTES:
            raise ValueError("Invalid elapsed game minutes.")
        if type(self.speed) is not int or self.speed not in TIME_SPEEDS:
            raise ValueError("Unsupported time speed.")
        if type(self.paused) is not bool:
            raise ValueError("Pause must be a boolean.")
        if isinstance(self.minute_fraction, bool) or not isinstance(self.minute_fraction, (int,float)) or not math.isfinite(self.minute_fraction) or not 0 <= self.minute_fraction < 1:
            raise ValueError("Invalid partial game minute.")

    @property
    def now(self):
        return datetime.fromisoformat(self.started_at) + timedelta(minutes=self.elapsed_minutes)

class TimeEngine:
    @staticmethod
    def advance(state: ClockState, seconds: float) -> tuple[ClockState, int]:
        if isinstance(seconds, bool) or not isinstance(seconds, (int,float)) or not math.isfinite(seconds) or seconds < 0:
            raise ValueError("Frame duration must be finite and non-negative.")
        if state.paused or seconds == 0:
            return state, 0
        progress = state.minute_fraction + seconds * state.speed
        minutes = math.floor(progress + 1e-9)
        fraction = max(0.0, progress - minutes)
        if state.elapsed_minutes + minutes > MAX_MINUTES:
            raise ValueError("The supported simulation calendar has been exhausted.")
        return replace(state, elapsed_minutes=state.elapsed_minutes + minutes, minute_fraction=fraction), minutes
