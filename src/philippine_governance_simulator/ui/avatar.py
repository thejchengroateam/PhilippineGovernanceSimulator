"""Circular profile-picture loading for the home screen."""

from __future__ import annotations

from pathlib import Path

import pygame
from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError


def load_circular_avatar(path: Path | None, size: int) -> pygame.Surface | None:
    """Load an image, crop it to a square, and mask it into a circle.

    Returns ``None`` when no path is configured or the file cannot be read, so
    the caller can fall back to a generated monogram.
    """

    if path is None:
        return None

    try:
        with Image.open(path) as source:
            source = ImageOps.exif_transpose(source)
            image = ImageOps.fit(
                source.convert("RGB"),
                (size * 2, size * 2),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            ).convert("RGBA")
    except (OSError, UnidentifiedImageError, ValueError):
        return None

    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, image.width - 1, image.height - 1), fill=255)
    image.putalpha(mask)

    surface = pygame.image.frombytes(image.tobytes(), image.size, "RGBA")
    return pygame.transform.smoothscale(surface, (size, size))
