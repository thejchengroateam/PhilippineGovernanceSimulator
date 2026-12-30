from __future__ import annotations

from pathlib import Path

import pygame
from PIL import Image

from philippine_governance_simulator.ui.avatar import load_circular_avatar


def test_loads_and_masks_an_avatar(tmp_path: Path) -> None:
    pygame.init()
    try:
        image_path = tmp_path / "leader.png"
        Image.new("RGB", (120, 80), (60, 150, 220)).save(image_path)

        avatar = load_circular_avatar(image_path, 64)

        assert avatar is not None
        assert avatar.get_size() == (64, 64)
        assert avatar.get_at((0, 0)).a == 0
        assert avatar.get_at((32, 32)).a == 255
    finally:
        pygame.quit()


def test_missing_and_absent_avatars_fall_back(tmp_path: Path) -> None:
    pygame.init()
    try:
        assert load_circular_avatar(None, 64) is None
        assert load_circular_avatar(tmp_path / "missing.png", 64) is None

        invalid_file = tmp_path / "not-an-image.png"
        invalid_file.write_text("not an image", encoding="utf-8")
        assert load_circular_avatar(invalid_file, 64) is None
    finally:
        pygame.quit()
