from __future__ import annotations

import pygame
import pytest

from philippine_governance_simulator.preview.saves import SAMPLE_SAVES
from philippine_governance_simulator.ui.load_save_screen import LoadSaveScreen
from philippine_governance_simulator.ui.save_view import SaveSummaryView


@pytest.fixture
def surface():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    yield screen
    pygame.quit()


def click(screen: LoadSaveScreen, position: tuple[int, int]) -> None:
    screen.process_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=position, rel=(0, 0), buttons=(0, 0, 0))
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1)
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)
    )


def test_populated_save_manager_renders(surface) -> None:
    screen = LoadSaveScreen(surface.get_size(), SAMPLE_SAVES)
    surface.fill((0, 0, 0))

    screen.draw(surface)

    assert len(screen.saves) == 3
    assert tuple(surface.get_at((100, 100)))[:3] != (0, 0, 0)
    assert tuple(surface.get_at((700, 200)))[:3] != (0, 0, 0)


def test_empty_save_manager_renders(surface) -> None:
    screen = LoadSaveScreen(surface.get_size(), ())
    surface.fill((0, 0, 0))

    screen.draw(surface)

    assert screen.saves == ()
    assert tuple(surface.get_at((700, 300)))[:3] != (0, 0, 0)


def test_save_actions_set_a_preview_notice_without_changing_saves(surface) -> None:
    screen = LoadSaveScreen(surface.get_size(), SAMPLE_SAVES)
    before = screen.saves
    card = screen._card_rects()[0]
    action_rects = screen._action_rects(card)

    for action_index, label in enumerate(("Rename", "Download", "Delete")):
        click(screen, action_rects[action_index][3].center)
        assert screen.notice is not None
        assert screen.notice.startswith(label)
        assert "UI-only" in screen.notice

    assert screen.saves is before


def test_import_and_export_buttons_are_placeholders(surface) -> None:
    screen = LoadSaveScreen(surface.get_size(), SAMPLE_SAVES)

    click(screen, screen._import_rect.center)
    assert screen.notice is not None
    assert screen.notice.startswith("Import")

    click(screen, screen._export_rect.center)
    assert screen.notice is not None
    assert screen.notice.startswith("Export")


def test_back_button_and_escape_return_to_start(surface) -> None:
    calls: list[bool] = []
    screen = LoadSaveScreen(
        surface.get_size(),
        SAMPLE_SAVES,
        on_back=lambda: calls.append(True),
    )

    click(screen, screen._back_button_rect.center)
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))

    assert calls == [True, True]


def test_save_summary_mode_labels_and_validation() -> None:
    story = SAMPLE_SAVES[0]
    sandbox = SAMPLE_SAVES[1]
    assert story.mode_label == "Story Mode"
    assert sandbox.mode_label == "Sandbox Mode"

    with pytest.raises(ValueError, match="name must not be blank"):
        SaveSummaryView(
            save_id="x",
            name="",
            leader_name="Leader",
            settlement_kind="City",
            settlement_name="Place",
            region="Region",
            mode="story",
            last_played="Today",
            playtime="1h",
            chapter="Day 1",
        )
