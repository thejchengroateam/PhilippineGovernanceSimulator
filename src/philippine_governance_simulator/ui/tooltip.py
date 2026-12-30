"""Small hover tooltip cards used across the home screen."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from .painter import HudPainter

_TOOLTIP_MAX_WIDTH = 300
_TOOLTIP_PADDING = 12
_TOOLTIP_ICON_SIZE = 18
_TOOLTIP_TITLE_SIZE = 12
_TOOLTIP_BODY_SIZE = 11
_TOOLTIP_TITLE_GAP = 7
_TOOLTIP_LINE_GAP = 2


@dataclass(frozen=True, slots=True)
class TooltipContent:
    title: str
    body: tuple[str, ...] = ()
    icon: str | None = None


def _wrap_lines(
    painter: HudPainter,
    text: str,
    size: int,
    max_width: int,
    *,
    bold: bool = False,
) -> list[str]:
    """Wrap text to logical width, preserving explicit line breaks."""

    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        if not paragraph.strip():
            lines.append("")
            continue

        current = ""
        for word in paragraph.split():
            candidate = word if not current else f"{current} {word}"
            if painter.measure(candidate, size, bold=bold)[0] <= max_width:
                current = candidate
                continue

            if current:
                lines.append(current)
                current = ""

            while word and painter.measure(word, size, bold=bold)[0] > max_width:
                cut = len(word) - 1
                while cut > 1 and painter.measure(word[:cut], size, bold=bold)[0] > max_width:
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            current = word

        if current:
            lines.append(current)
        elif not lines or lines[-1] != "":
            lines.append("")

    return lines or [""]


def draw_tooltip(
    painter: HudPainter,
    content: TooltipContent,
    cursor: tuple[int, int],
    bounds: tuple[int, int],
) -> None:
    """Draw a warm espresso tooltip near the logical cursor position."""

    palette = painter.palette
    icon_width = _TOOLTIP_ICON_SIZE + 8 if content.icon else 0
    max_inner_width = _TOOLTIP_MAX_WIDTH - 2 * _TOOLTIP_PADDING

    title = painter.ellipsize(
        content.title,
        _TOOLTIP_TITLE_SIZE,
        max_inner_width - icon_width,
        bold=True,
    )
    _, title_height = painter.measure(title, _TOOLTIP_TITLE_SIZE, bold=True)
    header_height = max(_TOOLTIP_ICON_SIZE if content.icon else 0, title_height)

    body_lines: list[str] = []
    for paragraph in content.body:
        body_lines.extend(
            _wrap_lines(
                painter,
                paragraph,
                _TOOLTIP_BODY_SIZE,
                max_inner_width,
            )
        )
    if content.body:
        # Remove a trailing empty line when body paragraphs end in a newline.
        while body_lines and body_lines[-1] == "":
            body_lines.pop()

    body_heights = [
        painter.measure(line, _TOOLTIP_BODY_SIZE)[1] for line in body_lines
    ]
    body_height = (
        sum(body_heights) + max(0, len(body_lines) - 1) * _TOOLTIP_LINE_GAP
        if body_lines
        else 0
    )

    title_width = painter.measure(title, _TOOLTIP_TITLE_SIZE, bold=True)[0]
    body_width = max(
        (
            painter.measure(line, _TOOLTIP_BODY_SIZE)[0]
            for line in body_lines
        ),
        default=0,
    )
    inner_width = max(title_width + icon_width, body_width)
    inner_width = min(_TOOLTIP_MAX_WIDTH - 2 * _TOOLTIP_PADDING, inner_width)
    width = inner_width + 2 * _TOOLTIP_PADDING
    height = 2 * _TOOLTIP_PADDING + header_height
    if body_lines:
        height += _TOOLTIP_TITLE_GAP + body_height

    x = cursor[0] + 18
    y = cursor[1] + 20
    if x + width > bounds[0] - 8:
        x = cursor[0] - width - 16
    if y + height > bounds[1] - 8:
        y = cursor[1] - height - 16
    x = max(8, min(x, bounds[0] - width - 8))
    y = max(8, min(y, bounds[1] - height - 8))

    rect = pygame.Rect(x, y, width, height)
    painter.panel(
        rect,
        fill=palette.tooltip_bg,
        border=palette.tooltip_border,
        radius=13,
        shadow=True,
        shadow_strength=0.65,
    )

    text_x = rect.x + _TOOLTIP_PADDING
    if content.icon:
        painter.icon(
            content.icon,
            _TOOLTIP_ICON_SIZE,
            palette.tooltip_icon,
            (
                text_x + _TOOLTIP_ICON_SIZE // 2,
                rect.y + _TOOLTIP_PADDING + header_height // 2,
            ),
            "center",
        )
        text_x += icon_width

    painter.text(
        title,
        _TOOLTIP_TITLE_SIZE,
        palette.tooltip_title,
        (text_x, rect.y + _TOOLTIP_PADDING + header_height // 2),
        "midleft",
        bold=True,
    )

    if body_lines:
        line_y = rect.y + _TOOLTIP_PADDING + header_height + _TOOLTIP_TITLE_GAP
        for line, line_height in zip(body_lines, body_heights):
            if line:
                painter.text(
                    line,
                    _TOOLTIP_BODY_SIZE,
                    palette.tooltip_text,
                    (rect.x + _TOOLTIP_PADDING, line_y),
                )
            line_y += line_height + _TOOLTIP_LINE_GAP
