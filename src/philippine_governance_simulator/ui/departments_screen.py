"""A department directory and empty navigation panels; no government actions."""
from __future__ import annotations
import pygame
from .backdrop import build_coffee_backdrop
from .hidpi import interface_scale, logical_size
from .painter import HudPainter
from .theme import PALETTE
from .typography import Typography

EXTRA_DEPARTMENTS = (
    ("education", "Education", "school"), ("housing", "Housing", "home"),
    ("transport", "Transportation", "engineering"), ("utilities", "Public Utilities", "bolt"),
    ("environment", "Environment", "agriculture"), ("social_services", "Social Services", "groups"),
)

class DepartmentsScreen:
    def __init__(self,size,sections,*,on_back,on_select):
        self._sections=tuple(sections)
        self._on_back=on_back; self._on_select=on_select
        self._selected=None; self._mouse=None
        self._typography=Typography()
        self.resize(size)

    def resize(self,size):
        self._size=size; self._scale=interface_scale(size)
        self._width,self._height=logical_size(size)
        self._backdrop=build_coffee_backdrop(size,PALETTE)
        self._back_rect=pygame.Rect(40,40,44,44)
        entries=tuple((s.key,s.title,s.icon) for s in self._sections)+EXTRA_DEPARTMENTS
        self._entries=entries
        width=(self._width-80-36)//4
        self._cards=tuple(pygame.Rect(40+(i%4)*(width+12),132+(i//4)*112,width,100) for i in range(len(entries)))

    def process_event(self,event):
        if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
            if self._selected is not None:
                self._selected=None
            else:
                self._on_back()
        if event.type in (pygame.MOUSEMOTION,pygame.MOUSEBUTTONDOWN):
            self._mouse=(round(event.pos[0]/self._scale),round(event.pos[1]/self._scale))
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            if self._back_rect.collidepoint(self._mouse):
                if self._selected is not None:
                    self._selected=None
                else:
                    self._on_back()
                return
            if self._selected is None:
                for entry,rect in zip(self._entries,self._cards):
                    if rect.collidepoint(self._mouse):
                        if any(s.key==entry[0] for s in self._sections):
                            self._on_select(entry[0])
                        else:
                            self._selected=entry
                        return

    def update(self,seconds):
        pass

    def draw(self,surface):
        surface.blit(self._backdrop,(0,0))
        painter=HudPainter(surface,self._scale,self._typography,PALETTE)
        painter.panel(self._back_rect,fill=PALETTE.card,border=PALETTE.card_border,radius=12)
        painter.icon("arrow_back",22,PALETTE.accent,self._back_rect.center,"center")
        title=self._selected[1] if self._selected else "Departments"
        painter.text(title,28,PALETTE.text,(104,42),bold=True)
        if self._selected is not None:
            return
        for entry,rect in zip(self._entries,self._cards):
            hovered=self._mouse is not None and rect.collidepoint(self._mouse)
            painter.panel(rect,fill=PALETTE.card_raised if hovered else PALETTE.card,border=PALETTE.accent if hovered else PALETTE.card_border,radius=16)
            # Icons fall back to a known glyph for planned departments.
            painter.icon(entry[2] if entry[0] not in {e[0] for e in EXTRA_DEPARTMENTS} else "grid",24,PALETTE.accent,(rect.centerx,rect.y+32),"center")
            painter.text(painter.ellipsize(entry[1],12,rect.width-24,bold=True),12,PALETTE.text,(rect.centerx,rect.y+66),"center",bold=True)
