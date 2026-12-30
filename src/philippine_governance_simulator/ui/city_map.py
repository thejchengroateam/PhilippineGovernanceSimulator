"""Reusable procedural city-map artwork for the home and start screens."""

from __future__ import annotations

import pygame

from .drawing import RGB, mix_color
from .painter import HudPainter
from .theme import Palette
from .typography import Typography


def build_city_map_art(
    logical_size: tuple[int, int],
    ui_scale: float,
    typography: Typography,
    palette: Palette,
) -> pygame.Surface:
    """Build the dark-roast illustrative city map used by the preview screens."""

    logical_width, logical_height = logical_size
    physical_size = (
        max(1, round(logical_width * ui_scale)),
        max(1, round(logical_height * ui_scale)),
    )
    art = pygame.Surface(physical_size, pygame.SRCALPHA)
    art.fill((*palette.map_land, 255))
    painter = HudPainter(art, ui_scale, typography, palette)

    def point(x: float, y: float) -> tuple[float, float]:
        return x * logical_width, y * logical_height

    def polygon(
        points: list[tuple[float, float]], color: RGB
    ) -> list[tuple[float, float]]:
        logical_points = [point(x, y) for x, y in points]
        painter.polygon(logical_points, color)
        return logical_points

    def path(
        points: list[tuple[float, float]],
        color: RGB,
        line_width: int,
        *,
        rounded: bool = True,
    ) -> None:
        painter.lines(
            [point(x, y) for x, y in points],
            color,
            width=max(1, line_width),
            round_joints=rounded and line_width >= 3,
        )

    def ellipse(
        center_x: float,
        center_y: float,
        radius_x: float,
        radius_y: float,
        color: RGB,
    ) -> None:
        painter.ellipse(
            point(center_x, center_y),
            radius_x * logical_width,
            radius_y * logical_height,
            color,
        )

    def label(
        x: float,
        y: float,
        text: str,
        color: RGB,
        *,
        font_size: int = 9,
        bold: bool = False,
    ) -> None:
        anchor = point(x, y)
        painter.text(
            text,
            font_size,
            color,
            (round(anchor[0]), round(anchor[1])),
            "center",
            bold=bold,
        )

    district_a = [
        (0.02, 0.07),
        (0.33, 0.03),
        (0.44, 0.38),
        (0.27, 0.51),
        (0.04, 0.39),
    ]
    district_b = [
        (0.35, 0.02),
        (0.69, 0.00),
        (0.80, 0.30),
        (0.49, 0.40),
        (0.42, 0.13),
    ]
    district_c = [
        (0.80, 0.27),
        (1.00, 0.15),
        (1.00, 0.60),
        (0.81, 0.63),
        (0.66, 0.47),
        (0.53, 0.42),
    ]
    district_d = [
        (0.50, 0.43),
        (0.81, 0.59),
        (0.89, 1.00),
        (0.49, 1.00),
        (0.32, 0.72),
        (0.31, 0.51),
    ]
    district_e = [
        (0.03, 0.41),
        (0.27, 0.52),
        (0.32, 0.72),
        (0.47, 1.00),
        (0.02, 1.00),
    ]

    for points, color in (
        (district_a, palette.map_district_a),
        (district_b, palette.map_district_c),
        (district_c, palette.map_district_b),
        (district_d, palette.map_district_d),
        (district_e, palette.map_district_b),
    ):
        logical_points = polygon(points, color)
        painter.lines(
            logical_points,
            mix_color(palette.map_land, palette.map_road, 0.28),
            closed=True,
            width=1,
        )

    ellipse(0.17, 0.63, 0.080, 0.070, palette.map_park)
    ellipse(0.57, 0.80, 0.070, 0.060, palette.map_park)
    ellipse(0.86, 0.44, 0.045, 0.060, palette.map_park)
    ellipse(0.16, 0.60, 0.045, 0.038, palette.map_park_bright)
    ellipse(0.58, 0.78, 0.032, 0.027, palette.map_park_bright)

    minor_roads = (
        [(0.05, 0.36), (0.30, 0.32), (0.58, 0.28), (0.90, 0.28)],
        [(0.08, 0.47), (0.32, 0.44), (0.57, 0.40), (0.94, 0.33)],
        [(0.14, 0.56), (0.36, 0.55), (0.62, 0.53), (0.93, 0.48)],
        [(0.09, 0.72), (0.33, 0.70), (0.54, 0.68), (0.92, 0.62)],
        [(0.21, 0.33), (0.23, 0.56), (0.25, 0.76), (0.30, 0.92)],
        [(0.47, 0.30), (0.50, 0.52), (0.51, 0.74), (0.53, 0.92)],
        [(0.73, 0.28), (0.75, 0.48), (0.79, 0.69), (0.83, 0.88)],
        [(0.87, 0.34), (0.88, 0.55), (0.90, 0.76)],
    )
    for road in minor_roads:
        path(
            road,
            palette.map_road,
            max(1, round(logical_width * 0.0016)),
            rounded=False,
        )

    river = [
        (0.91, 0.03),
        (0.86, 0.17),
        (0.78, 0.30),
        (0.74, 0.44),
        (0.69, 0.55),
        (0.69, 0.67),
        (0.62, 0.78),
        (0.57, 0.90),
        (0.50, 1.00),
    ]
    river_deep_width = max(12, round(logical_width * 0.030))
    river_width = max(8, round(logical_width * 0.020))
    path(river, palette.map_river_deep, river_deep_width)
    path(river, palette.map_river, river_width)

    major_roads = (
        [(0.02, 0.68), (0.30, 0.57), (0.58, 0.48), (0.99, 0.38)],
        [(0.29, 0.99), (0.36, 0.73), (0.40, 0.47), (0.38, 0.02)],
        [(0.63, 0.99), (0.68, 0.75), (0.76, 0.50), (0.92, 0.04)],
        [(0.02, 0.31), (0.32, 0.26), (0.62, 0.21), (0.98, 0.19)],
    )
    major_width = max(3, round(logical_width * 0.0055))
    for road in major_roads:
        path(
            road,
            mix_color(palette.map_road, palette.map_land, 0.35),
            major_width + 3,
        )
        path(road, palette.map_road_major, major_width)
        path(
            road,
            palette.map_road_light,
            max(1, major_width // 4),
            rounded=False,
        )

    highlight_points = [
        (0.27, 0.37),
        (0.41, 0.34),
        (0.49, 0.46),
        (0.44, 0.59),
        (0.30, 0.57),
        (0.23, 0.46),
    ]
    painter.alpha_polygon(
        [point(x, y) for x, y in highlight_points],
        palette.map_accent,
        34,
        outline=palette.map_accent,
        outline_width=2,
    )

    labels = (
        (0.13, 0.44, "Poblacion", palette.map_label_muted, 9, False),
        (0.65, 0.34, "North Triangle", palette.map_label_muted, 9, False),
        (0.82, 0.72, "Riverside", palette.map_label_muted, 9, False),
        (0.43, 0.77, "District IV", palette.map_label_muted, 9, False),
    )
    for x, y, text, color, font_size, bold in labels:
        label(x, y, text, color, font_size=font_size, bold=bold)
    label(0.355, 0.47, "San Roque", palette.map_accent, bold=True)
    label(0.60, 0.70, "City Hall", palette.map_label, font_size=8)
    label(0.73, 0.57, "City Hospital", palette.map_label, font_size=8)

    def marker(x: float, y: float, color: RGB, kind: str) -> None:
        center = point(x, y)
        painter.circle(center, 11, (23, 17, 14))
        painter.circle(center, 8, color)
        if kind == "hospital":
            painter.draw_rect(
                pygame.Rect(center[0] - 4, center[1] - 1, 8, 2),
                (250, 243, 234),
            )
            painter.draw_rect(
                pygame.Rect(center[0] - 1, center[1] - 4, 2, 8),
                (250, 243, 234),
            )
        elif kind == "city":
            painter.polygon(
                [
                    (center[0], center[1] - 4),
                    (center[0] + 4, center[1]),
                    (center[0], center[1] + 4),
                    (center[0] - 4, center[1]),
                ],
                (34, 26, 21),
            )
        else:
            painter.circle(center, 3, (34, 26, 21))

    marker(0.56, 0.69, palette.map_gold, "city")
    marker(0.69, 0.57, palette.map_coral, "hospital")
    marker(0.36, 0.52, palette.map_accent, "barangay")

    return art
