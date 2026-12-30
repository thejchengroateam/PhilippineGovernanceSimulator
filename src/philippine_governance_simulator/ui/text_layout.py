"""Shared word-wrapping for custom-drawn paragraphs."""

from __future__ import annotations

from .painter import HudPainter


def wrap_lines(
    painter: HudPainter,
    text: str,
    size: int,
    max_width: int,
    *,
    bold: bool = False,
) -> list[str]:
    """Wrap ``text`` to logical width, preserving explicit line breaks."""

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
