"""Reusable pygame drawing helpers for the custom HUD."""

from __future__ import annotations

import math

import pygame

RGB = tuple[int, int, int]


def mix_color(first: RGB, second: RGB, amount: float) -> RGB:
    amount = max(0.0, min(1.0, amount))
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second, strict=True))  # type: ignore[return-value]


def make_vertical_gradient(
    width: int,
    height: int,
    top: RGB,
    bottom: RGB,
) -> pygame.Surface:
    surface = pygame.Surface((max(1, width), max(1, height))).convert()
    last_row = max(1, height - 1)
    for y in range(height):
        pygame.draw.line(surface, mix_color(top, bottom, y / last_row), (0, y), (width, y))
    return surface


def blit_text(
    surface: pygame.Surface,
    image: pygame.Surface,
    position: tuple[int, int],
    anchor: str = "topleft",
) -> pygame.Rect:
    rect = image.get_rect(**{anchor: position})
    surface.blit(image, rect)
    return rect


def blit_translucent_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: RGB,
    alpha: int,
    *,
    radius: int = 0,
    border: RGB | None = None,
    border_width: int = 1,
) -> None:
    layer = pygame.Surface((max(1, rect.width), max(1, rect.height)), pygame.SRCALPHA)
    pygame.draw.rect(layer, (*color, alpha), layer.get_rect(), border_radius=radius)
    if border is not None and border_width > 0:
        pygame.draw.rect(
            layer,
            (*border, min(255, alpha + 80)),
            layer.get_rect(),
            width=border_width,
            border_radius=radius,
        )
    surface.blit(layer, rect.topleft)


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    *,
    fill: RGB,
    border: RGB | None = None,
    radius: int = 18,
    border_width: int = 1,
    shadow: bool = False,
    shadow_strength: float = 1.0,
    shadow_scale: float = 1.0,
) -> None:
    if shadow:
        spread = round(12 * shadow_scale)
        for dy_base, grow_base, alpha in ((10, 5, 24), (7, 2, 32), (4, 0, 44)):
            dy = round(dy_base * shadow_scale)
            grow = round(grow_base * shadow_scale)
            layer = pygame.Surface(
                (
                    rect.width + 2 * spread,
                    rect.height + 2 * spread + round(14 * shadow_scale),
                ),
                pygame.SRCALPHA,
            )
            shadow_rect = pygame.Rect(
                spread - grow,
                spread + dy - grow,
                rect.width + 2 * grow,
                rect.height + 2 * grow,
            )
            pygame.draw.rect(
                layer,
                (0, 0, 0, int(alpha * shadow_strength)),
                shadow_rect,
                border_radius=radius + grow,
            )
            surface.blit(layer, (rect.x - spread, rect.y - spread))

    layer = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(layer, fill, layer.get_rect(), border_radius=radius)
    if border is not None and border_width > 0:
        pygame.draw.rect(
            layer,
            border,
            layer.get_rect(),
            width=border_width,
            border_radius=radius,
        )
    surface.blit(layer, rect.topleft)


def blit_rounded(surface: pygame.Surface, image: pygame.Surface, topleft: tuple[int, int], radius: int) -> None:
    """Blit an image while clipping its four corners to a rounded rectangle."""

    clipped = image.copy()
    mask = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    clipped.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    surface.blit(clipped, topleft)


def draw_bar(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fraction: float,
    fill: RGB,
    track: RGB,
    *,
    radius: int | None = None,
) -> None:
    fraction = max(0.0, min(1.0, fraction))
    radius = rect.height // 2 if radius is None else radius
    blit_translucent_rect(surface, rect, track, 255, radius=radius)
    filled_width = round(rect.width * fraction)
    if filled_width > 0:
        filled = pygame.Rect(rect.x, rect.y, max(rect.height, filled_width), rect.height)
        blit_translucent_rect(surface, filled, fill, 255, radius=radius)


def draw_ring(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius: int,
    fraction: float,
    fill: RGB,
    track: RGB,
    *,
    thickness: int = 6,
) -> None:
    """Draw an anti-aliased circular progress ring using a supersampled layer."""

    fraction = max(0.0, min(1.0, fraction))
    scale = 3
    half = radius + 3
    layer_size = half * 2 * scale
    layer = pygame.Surface((layer_size, layer_size), pygame.SRCALPHA)
    mid = half * scale
    centerline = max(1.0, (radius - thickness / 2) * scale)
    bounds = pygame.Rect(
        round(mid - centerline),
        round(mid - centerline),
        round(centerline * 2),
        round(centerline * 2),
    )
    ring_width = max(1, thickness * scale)

    pygame.draw.circle(layer, track, (mid, mid), round(centerline), ring_width)

    if fraction > 0:
        start_angle = -math.pi / 2
        end_angle = start_angle + math.tau * fraction
        if fraction >= 0.999:
            pygame.draw.circle(layer, fill, (mid, mid), round(centerline), ring_width)
        else:
            pygame.draw.arc(layer, fill, bounds, start_angle, end_angle, ring_width)
            for angle in (start_angle, end_angle):
                cap_x = mid + centerline * math.cos(angle)
                cap_y = mid + centerline * math.sin(angle)
                pygame.draw.circle(layer, fill, (round(cap_x), round(cap_y)), ring_width // 2)

    ring = pygame.transform.smoothscale(layer, (half * 2, half * 2))
    surface.blit(ring, ring.get_rect(center=center))


def draw_alpha_circle(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius: int,
    color: RGB,
    alpha: int,
) -> None:
    size = radius * 2 + 2
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(layer, (*color, alpha), (size // 2, size // 2), radius)
    surface.blit(layer, layer.get_rect(center=center))
