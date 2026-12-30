"""A thin scaling layer for drawing the HUD in logical design units.

All coordinates and sizes passed to :class:`HudPainter` are design-space
values (the 1280×720 canvas). The painter converts them to physical pixels for
the current window scale, and renders text at the matching physical font size.
That keeps the home-screen code easy to tweak while still producing crisp
output on high-DPI displays.
"""

from __future__ import annotations

import pygame

from .drawing import (
    RGB,
    blit_rounded,
    blit_translucent_rect,
    draw_alpha_circle,
    draw_bar,
    draw_panel,
    draw_ring,
)
from .theme import Palette
from .typography import Typography


class HudPainter:
    def __init__(
        self,
        surface: pygame.Surface,
        ui_scale: float,
        typography: Typography,
        palette: Palette,
    ) -> None:
        if ui_scale <= 0:
            raise ValueError("ui_scale must be positive.")
        self.surface = surface
        self.ui_scale = float(ui_scale)
        self.typography = typography
        self.palette = palette

    # ------------------------------------------------------------------
    # Logical-to-physical conversions
    # ------------------------------------------------------------------

    def point(self, position: tuple[int, int]) -> tuple[int, int]:
        return round(position[0] * self.ui_scale), round(position[1] * self.ui_scale)

    def box(self, rect: pygame.Rect) -> pygame.Rect:
        return pygame.Rect(
            round(rect.x * self.ui_scale),
            round(rect.y * self.ui_scale),
            max(1, round(rect.width * self.ui_scale)),
            max(1, round(rect.height * self.ui_scale)),
        )

    def dimension(self, value: float, *, minimum: int = 0) -> int:
        return max(minimum, round(value * self.ui_scale))

    def font_size(self, value: int) -> int:
        return max(1, round(value * self.ui_scale))

    # ------------------------------------------------------------------
    # Text helpers
    # ------------------------------------------------------------------

    def measure(
        self,
        text: str,
        size: int,
        *,
        bold: bool = False,
        italic: bool = False,
    ) -> tuple[int, int]:
        """Measure in logical units (the units layout calculations use)."""

        return self.typography.measure(text, size, bold=bold, italic=italic)

    def ellipsize(
        self,
        text: str,
        size: int,
        max_width: int,
        *,
        bold: bool = False,
        italic: bool = False,
    ) -> str:
        return self.typography.ellipsize(
            text, size, max_width, bold=bold, italic=italic
        )

    def text_image(
        self,
        text: str,
        size: int,
        color: RGB,
        *,
        bold: bool = False,
        italic: bool = False,
        cache: bool = True,
    ) -> pygame.Surface:
        return self.typography.render(
            text,
            self.font_size(size),
            color,
            bold=bold,
            italic=italic,
            cache=cache,
        )

    def blit(
        self,
        image: pygame.Surface,
        position: tuple[int, int],
        anchor: str = "topleft",
    ) -> pygame.Rect:
        rect = image.get_rect(**{anchor: self.point(position)})
        self.surface.blit(image, rect)
        return rect

    def text(
        self,
        text: str,
        size: int,
        color: RGB,
        position: tuple[int, int],
        anchor: str = "topleft",
        *,
        bold: bool = False,
        italic: bool = False,
        cache: bool = True,
    ) -> pygame.Rect:
        image = self.text_image(
            text, size, color, bold=bold, italic=italic, cache=cache
        )
        return self.blit(image, position, anchor)

    def icon(
        self,
        name: str,
        size: int,
        color: RGB,
        position: tuple[int, int],
        anchor: str = "center",
        *,
        cache: bool = True,
    ) -> pygame.Rect:
        image = self.typography.icon(
            name,
            self.font_size(size),
            color,
            cache=cache,
        )
        return self.blit(image, position, anchor)

    # ------------------------------------------------------------------
    # Composite widgets
    # ------------------------------------------------------------------

    def panel(
        self,
        rect: pygame.Rect,
        *,
        fill: RGB,
        border: RGB | None = None,
        radius: int = 18,
        border_width: int = 1,
        shadow: bool = False,
        shadow_strength: float = 1.0,
    ) -> None:
        draw_panel(
            self.surface,
            self.box(rect),
            fill=fill,
            border=border,
            radius=self.dimension(radius, minimum=1),
            border_width=(
                self.dimension(border_width, minimum=1) if border_width else 0
            ),
            shadow=shadow,
            shadow_strength=shadow_strength,
            shadow_scale=self.ui_scale,
        )

    def translucent_rect(
        self,
        rect: pygame.Rect,
        color: RGB,
        alpha: int,
        *,
        radius: int = 0,
        border: RGB | None = None,
        border_width: int = 1,
    ) -> None:
        blit_translucent_rect(
            self.surface,
            self.box(rect),
            color,
            alpha,
            radius=self.dimension(radius),
            border=border,
            border_width=(
                self.dimension(border_width, minimum=1) if border_width else 0
            ),
        )

    def bar(
        self,
        rect: pygame.Rect,
        fraction: float,
        fill: RGB,
        track: RGB,
        *,
        radius: int | None = None,
    ) -> None:
        draw_bar(
            self.surface,
            self.box(rect),
            fraction,
            fill,
            track,
            radius=self.dimension(radius) if radius is not None else None,
        )

    def ring(
        self,
        center: tuple[int, int],
        radius: int,
        fraction: float,
        fill: RGB,
        track: RGB,
        *,
        thickness: int = 6,
    ) -> None:
        draw_ring(
            self.surface,
            self.point(center),
            self.dimension(radius, minimum=1),
            fraction,
            fill,
            track,
            thickness=max(1, round(thickness * self.ui_scale)),
        )

    def alpha_circle(
        self,
        center: tuple[int, int],
        radius: int,
        color: RGB,
        alpha: int,
    ) -> None:
        draw_alpha_circle(
            self.surface,
            self.point(center),
            self.dimension(radius, minimum=1),
            color,
            alpha,
        )

    def blit_rounded(
        self,
        image: pygame.Surface,
        topleft: tuple[int, int],
        radius: int,
    ) -> None:
        blit_rounded(
            self.surface,
            image,
            self.point(topleft),
            self.dimension(radius),
        )

    # ------------------------------------------------------------------
    # Primitive shapes (for the illustrative map and small touches)
    # ------------------------------------------------------------------

    def line(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        color: RGB,
        width: int = 1,
    ) -> None:
        pygame.draw.line(
            self.surface,
            color,
            self.point(start),
            self.point(end),
            self.dimension(width, minimum=1),
        )

    def lines(
        self,
        points: list[tuple[float, float]],
        color: RGB,
        *,
        closed: bool = False,
        width: int = 1,
        round_joints: bool = False,
    ) -> None:
        pixels = [self.point(point) for point in points]
        line_width = self.dimension(width, minimum=1)
        pygame.draw.lines(self.surface, color, closed, pixels, line_width)
        if round_joints and line_width >= 3:
            for pixel in pixels:
                pygame.draw.circle(self.surface, color, pixel, line_width // 2)

    def circle(
        self,
        center: tuple[float, float],
        radius: float,
        color: RGB,
        *,
        width: int = 0,
    ) -> None:
        pygame.draw.circle(
            self.surface,
            color,
            self.point(center),
            self.dimension(radius, minimum=1),
            self.dimension(width, minimum=1) if width else 0,
        )

    def ellipse(
        self,
        center: tuple[float, float],
        radius_x: float,
        radius_y: float,
        color: RGB,
    ) -> None:
        center_x, center_y = self.point(center)
        rx, ry = int(round(radius_x * self.ui_scale)), int(round(radius_y * self.ui_scale))
        pygame.draw.ellipse(
            self.surface,
            color,
            pygame.Rect(center_x - rx, center_y - ry, 2 * rx, 2 * ry),
        )

    def polygon(self, points: list[tuple[float, float]], color: RGB) -> None:
        pygame.draw.polygon(
            self.surface,
            color,
            [self.point(point) for point in points],
        )

    def draw_rect(
        self,
        rect: pygame.Rect,
        color: RGB,
        *,
        width: int = 0,
        radius: int = 0,
    ) -> None:
        pygame.draw.rect(
            self.surface,
            color,
            self.box(rect),
            self.dimension(width, minimum=1) if width else 0,
            border_radius=self.dimension(radius),
        )

    def alpha_polygon(
        self,
        points: list[tuple[float, float]],
        fill: RGB,
        alpha: int,
        *,
        outline: RGB | None = None,
        outline_width: int = 1,
    ) -> None:
        layer = pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)
        pixels = [self.point(point) for point in points]
        pygame.draw.polygon(layer, (*fill, alpha), pixels)
        if outline is not None:
            pygame.draw.lines(
                layer,
                (*outline, 255),
                True,
                pixels,
                self.dimension(outline_width, minimum=1),
            )
        self.surface.blit(layer, (0, 0))
