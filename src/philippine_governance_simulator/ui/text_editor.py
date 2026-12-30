"""Small single-line editor shared by the character fields."""
from __future__ import annotations

import pygame


class TextEditor:
    def __init__(self, text: str, limit: int, *, numeric: bool = False):
        self.text = text
        self.limit = limit
        self.numeric = numeric
        self.cursor = len(text)
        self.anchor = self.cursor

    @property
    def selection(self):
        return min(self.cursor, self.anchor), max(self.cursor, self.anchor)

    def reset(self, text: str):
        self.text = text
        self.cursor = self.anchor = len(text)

    def insert(self, text: str):
        text = ''.join(c for c in text if c.isprintable())
        if self.numeric and any(c not in '0123456789' for c in text):
            return
        low, high = self.selection
        text = text[:max(0, self.limit - len(self.text) + high - low)]
        self.text = self.text[:low] + text + self.text[high:]
        self.cursor = self.anchor = low + len(text)

    def _word_boundary(self, direction):
        index = self.cursor
        if direction < 0:
            while index > 0 and self.text[index-1].isspace():
                index -= 1
            while index > 0 and not self.text[index-1].isspace():
                index -= 1
        else:
            while index < len(self.text) and not self.text[index].isspace():
                index += 1
            while index < len(self.text) and self.text[index].isspace():
                index += 1
        return index

    def key(self, key: int, mod: int):
        control = bool(mod & (pygame.KMOD_CTRL | pygame.KMOD_GUI))
        shift = bool(mod & pygame.KMOD_SHIFT)
        low, high = self.selection
        if control and key == pygame.K_a:
            self.anchor, self.cursor = 0, len(self.text)
        elif control and key in (pygame.K_c, pygame.K_x):
            if low != high:
                try:
                    pygame.scrap.put_text(self.text[low:high])
                except pygame.error:
                    return
                if key == pygame.K_x:
                    self.insert('')
        elif control and key == pygame.K_v:
            try:
                self.insert(pygame.scrap.get_text())
            except pygame.error:
                pass
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
            direction = -1 if key == pygame.K_LEFT else 1
            if key == pygame.K_HOME:
                target = 0
            elif key == pygame.K_END:
                target = len(self.text)
            elif not shift and low != high:
                target = low if direction < 0 else high
            elif control:
                target = self._word_boundary(direction)
            else:
                target = max(0, min(len(self.text), self.cursor + direction))
            self.cursor = target
            if not shift:
                self.anchor = target
        elif key in (pygame.K_BACKSPACE, pygame.K_DELETE):
            if low == high:
                direction = -1 if key == pygame.K_BACKSPACE else 1
                self.anchor = self._word_boundary(direction) if control else max(0, min(len(self.text), self.cursor + direction))
            self.insert('')
