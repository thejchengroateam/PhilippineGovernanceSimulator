"""Visual palette and pygame_gui theme for the game interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

RGB = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Palette:
    """Warm coffee-shop palette: cream and mocha chrome around a dark-roast map."""

    # Application chrome
    app_bg_top: RGB = (248, 242, 234)
    app_bg_bottom: RGB = (232, 217, 201)
    glow_light: RGB = (255, 250, 243)
    glow_warm: RGB = (213, 176, 139)
    top_bar: RGB = (253, 250, 245)
    bottom_bar: RGB = (253, 250, 245)
    panel: RGB = (250, 245, 238)
    card: RGB = (243, 233, 221)
    card_soft: RGB = (239, 228, 215)
    card_raised: RGB = (234, 220, 204)
    card_border: RGB = (218, 200, 180)
    border_soft: RGB = (229, 215, 198)
    divider: RGB = (222, 206, 188)

    # Typography and semantic accents
    text: RGB = (45, 34, 28)
    text_secondary: RGB = (112, 91, 76)
    text_muted: RGB = (155, 132, 113)
    accent: RGB = (172, 115, 79)
    accent_hover: RGB = (146, 94, 61)
    accent_soft: RGB = (236, 214, 195)
    sage: RGB = (112, 125, 86)
    gold: RGB = (183, 142, 80)
    coral: RGB = (188, 94, 75)
    track: RGB = (231, 218, 202)

    # Selected tiles and hover cards
    selected: RGB = (48, 36, 29)
    selected_hover: RGB = (60, 45, 36)
    selected_text: RGB = (250, 243, 234)

    # Dark tooltip cards
    tooltip_bg: RGB = (44, 33, 27)
    tooltip_border: RGB = (82, 61, 48)
    tooltip_title: RGB = (250, 244, 236)
    tooltip_text: RGB = (213, 194, 177)
    tooltip_icon: RGB = (205, 150, 105)

    # Avatar fallback
    avatar_dark: RGB = (62, 45, 35)
    avatar_light: RGB = (184, 125, 88)

    # Dark-roast illustrative map
    map_land: RGB = (43, 34, 29)
    map_district_a: RGB = (55, 42, 34)
    map_district_b: RGB = (49, 39, 33)
    map_district_c: RGB = (62, 46, 36)
    map_district_d: RGB = (52, 41, 34)
    map_park: RGB = (68, 75, 53)
    map_park_bright: RGB = (92, 102, 70)
    map_road: RGB = (92, 78, 67)
    map_road_major: RGB = (126, 107, 91)
    map_road_light: RGB = (174, 149, 126)
    map_river: RGB = (36, 77, 90)
    map_river_deep: RGB = (27, 59, 71)
    map_label: RGB = (231, 215, 199)
    map_label_muted: RGB = (156, 135, 118)
    map_accent: RGB = (214, 158, 111)
    map_gold: RGB = (218, 175, 110)
    map_coral: RGB = (219, 124, 101)


PALETTE = Palette()


def to_hex(color: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*color)


def _scaled(value: int, ui_scale: float, *, minimum: int = 1) -> int:
    return max(minimum, round(value * ui_scale))


def _button_theme(
    palette: Palette,
    *,
    font_size: int,
    alignment: str,
    horizontal_padding: int,
    radius: int,
    normal_bg: RGB,
    hovered_bg: RGB,
    active_bg: RGB,
    selected_bg: RGB,
    normal_text: RGB,
    hovered_text: RGB,
    selected_text: RGB,
    normal_border: RGB,
    hovered_border: RGB,
    selected_border: RGB,
    ui_scale: float,
) -> dict[str, Any]:
    return {
        "font": {
            "name": "noto_sans",
            "size": str(_scaled(font_size, ui_scale)),
        },
        "colours": {
            "normal_bg": to_hex(normal_bg),
            "hovered_bg": to_hex(hovered_bg),
            "active_bg": to_hex(active_bg),
            "selected_bg": to_hex(selected_bg),
            "disabled_bg": to_hex(palette.card_soft),
            "normal_text": to_hex(normal_text),
            "hovered_text": to_hex(hovered_text),
            "active_text": to_hex(hovered_text),
            "selected_text": to_hex(selected_text),
            "disabled_text": to_hex(palette.text_muted),
            "normal_border": to_hex(normal_border),
            "hovered_border": to_hex(hovered_border),
            "active_border": to_hex(hovered_border),
            "selected_border": to_hex(selected_border),
            "disabled_border": to_hex(palette.border_soft),
        },
        "misc": {
            "shape": "rounded_rectangle",
            "shape_corner_radius": str(_scaled(radius, ui_scale)),
            "border_width": str(_scaled(1, ui_scale)),
            "shadow_width": "0",
            "text_horiz_alignment": alignment,
            "text_vert_alignment": "center",
            "text_horiz_alignment_padding": str(
                round(horizontal_padding * ui_scale)
            ),
            "text_vert_alignment_padding": "0",
        },
    }


def _invisible_hit_theme(ui_scale: float) -> dict[str, Any]:
    """A clickable button that paints nothing; the HUD draws the visible tile."""

    transparent = "#00000000"
    return {
        "font": {
            "name": "noto_sans",
            "size": str(_scaled(12, ui_scale)),
        },
        "colours": {
            "normal_bg": transparent,
            "hovered_bg": transparent,
            "active_bg": transparent,
            "selected_bg": transparent,
            "disabled_bg": transparent,
            "normal_text": transparent,
            "hovered_text": transparent,
            "active_text": transparent,
            "selected_text": transparent,
            "disabled_text": transparent,
            "normal_border": transparent,
            "hovered_border": transparent,
            "active_border": transparent,
            "selected_border": transparent,
            "disabled_border": transparent,
        },
        "misc": {
            "shape": "rectangle",
            "border_width": "0",
            "shadow_width": "0",
            "text_horiz_alignment": "center",
            "text_vert_alignment": "center",
            "text_horiz_alignment_padding": "0",
            "text_vert_alignment_padding": "0",
        },
    }


def build_gui_theme(
    palette: Palette = PALETTE,
    *,
    ui_scale: float = 1.0,
) -> dict[str, Any]:
    """Return the pygame_gui theme.

    ``@hit_button`` is fully transparent and is used as the clickable target
    beneath custom-drawn action tiles and the gear button. (Class-only IDs
    resolve in ``@class`` → ``button`` order, so the class key itself is the
    style override.) The default button style remains available for future
    visible pygame_gui controls.
    """

    if ui_scale <= 0:
        raise ValueError("ui_scale must be positive.")

    default_button = _button_theme(
        palette,
        font_size=13,
        alignment="center",
        horizontal_padding=10,
        radius=9,
        normal_bg=palette.card,
        hovered_bg=palette.card_raised,
        active_bg=palette.card_raised,
        selected_bg=palette.selected,
        normal_text=palette.text,
        hovered_text=palette.text,
        selected_text=palette.selected_text,
        normal_border=palette.card_border,
        hovered_border=palette.accent,
        selected_border=palette.selected,
        ui_scale=ui_scale,
    )

    return {
        "button": default_button,
        "@hit_button": _invisible_hit_theme(ui_scale),
    }
