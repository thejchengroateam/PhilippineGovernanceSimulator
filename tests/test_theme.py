from __future__ import annotations

from philippine_governance_simulator.ui import build_gui_theme


def test_hit_target_buttons_are_transparent() -> None:
    theme = build_gui_theme()

    hit = theme["@hit_button"]
    assert hit["colours"]["normal_bg"] == "#00000000"
    assert hit["colours"]["selected_bg"] == "#00000000"
    assert hit["misc"]["border_width"] == "0"
    assert hit["misc"]["shadow_width"] == "0"


def test_theme_scales_typography_and_geometry() -> None:
    regular = build_gui_theme(ui_scale=1.0)
    scaled = build_gui_theme(ui_scale=2.0)

    assert regular["button"]["font"]["size"] == "13"
    assert scaled["button"]["font"]["size"] == "26"
    assert scaled["button"]["misc"]["shape_corner_radius"] == "18"
    assert scaled["@hit_button"]["font"]["size"] == "24"
