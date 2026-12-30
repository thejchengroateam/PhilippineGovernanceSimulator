"""Physical display sizes and native-aspect interface viewport."""
from __future__ import annotations
import pygame


def windowed_size(preference: str, automatic: tuple[int, int], desktop: tuple[int, int]):
    if preference == "auto":
        return automatic
    if preference == "desktop":
        return max(1, round(desktop[0] * 0.9)), max(1, round(desktop[1] * 0.9))
    width, height = map(int, preference.split("x"))
    scale = min(1.0, desktop[0] * 0.95 / width, desktop[1] * 0.90 / height)
    return max(1, round(width * scale)), max(1, round(height * scale))


def interface_viewport(size: tuple[int, int]) -> pygame.Rect:
    if min(size) <= 0:
        raise ValueError("Viewport dimensions must be positive.")
    return pygame.Rect((0, 0), size)


def interface_event(event, viewport):
    """Translate pointer events into the interface viewport without distorting them."""
    if hasattr(event, "pos"):
        values = dict(event.dict)
        values["pos"] = (event.pos[0] - viewport.x, event.pos[1] - viewport.y)
        return pygame.event.Event(event.type, values)
    return event
