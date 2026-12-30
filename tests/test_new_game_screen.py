from __future__ import annotations

import pygame
import pytest

from philippine_governance_simulator.ui.new_game_screen import NewGameScreen
from philippine_governance_simulator.ui.new_game_view import (
    CharacterDraft,
    NewGameRequest,
    SettlementPreview,
    StartingStats,
    leader_title_for,
)


@pytest.fixture
def new_game_factory():
    pygame.init()
    screen_surface = pygame.display.set_mode((1280, 720))

    def create(character: CharacterDraft | None = None):
        generated: list[str] = []
        begins: list[NewGameRequest] = []
        cancels: list[bool] = []
        randomized: list[CharacterDraft] = []

        def on_randomize() -> CharacterDraft:
            character_value = CharacterDraft(
                name="Rafael B. Santos",
                age=50,
                background="Business owner",
            )
            randomized.append(character_value)
            return character_value

        def on_generate(kind) -> SettlementPreview:
            generated.append(kind)
            return SettlementPreview(
                kind=kind,
                name=f"{kind} Preview",
                region="Test Region",
                leader_title=leader_title_for(kind),
                history=(f"First history of {kind}.", f"Second history of {kind}."),
            )

        screen = NewGameScreen(
            screen_surface.get_size(),
            character or CharacterDraft(),
            on_randomize_character=on_randomize,
            on_generate_settlement=on_generate,
            on_cancel=lambda: cancels.append(True),
            on_begin=begins.append,
        )
        return {
            "screen": screen,
            "surface": screen_surface,
            "generated": generated,
            "begins": begins,
            "cancels": cancels,
            "randomized": randomized,
        }

    yield create
    pygame.quit()


def click(screen: NewGameScreen, position: tuple[int, int]) -> None:
    screen.process_event(
        pygame.event.Event(pygame.MOUSEMOTION, pos=position, rel=(0, 0), buttons=(0, 0, 0))
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1)
    )
    screen.process_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)
    )


def press(screen: NewGameScreen, key: int) -> None:
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))


def test_starts_on_the_character_step(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    assert screen._step == 0
    assert screen._name == "Maria S. Dela Cruz"
    assert screen._age == 42
    assert screen._mode is None
    assert screen._name_focused is False


def test_name_field_accepts_text_backspace_and_escape(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    click(screen, screen._name_field_rect.center)
    assert screen._name_focused is True

    screen.process_event(pygame.event.Event(pygame.TEXTINPUT, text=" Jr."))
    assert screen._name == "Maria S. Dela Cruz Jr."

    press(screen, pygame.K_BACKSPACE)
    assert screen._name == "Maria S. Dela Cruz Jr"
    press(screen, pygame.K_ESCAPE)
    assert screen._name_focused is False
    assert screen._step == 0


def test_randomize_button_replaces_the_character(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    click(screen, screen._randomize_rect.center)

    assert context["randomized"][0].name == "Rafael B. Santos"
    assert screen._name == "Rafael B. Santos"
    assert screen._age == 50
    assert screen._background_index == 2


def test_age_and_background_controls_step_with_the_buttons(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    controls = dict(screen._age_adjust_rects())
    click(screen, controls["plus"].center)
    assert screen._age == 43
    click(screen, controls["minus"].center)
    assert screen._age == 42

    background_controls = dict(screen._background_adjust_rects())
    click(screen, background_controls["next"].center)
    assert screen._background_index == 1
    click(screen, background_controls["previous"].center)
    assert screen._background_index == 0


def test_blank_name_stays_on_step_one_with_an_error(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]
    screen._name = "   "

    click(screen, screen._primary_rect.center)

    assert screen._step == 0
    assert screen._error == "character name must not be blank."


def test_story_flow_generates_a_place_and_begins(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    click(screen, screen._primary_rect.center)
    assert screen._step == 1
    click(screen, screen._primary_rect.center)
    assert screen._step == 1
    assert screen._error is not None

    click(screen, screen._mode_card_rects[0].center)
    assert screen._mode == "story"
    click(screen, screen._primary_rect.center)
    assert screen._step == 2
    assert context["generated"] == ["City"]
    assert screen._settlement_preview is not None

    click(screen, screen._type_rects[4].center)
    assert screen._settlement_preview is not None
    assert screen._settlement_preview.kind == "Region"
    assert context["generated"] == ["City", "Region"]

    click(screen, screen._type_rects[4].center)
    assert context["generated"] == ["City", "Region"]

    click(screen, screen._primary_rect.center)

    assert len(context["begins"]) == 1
    request = context["begins"][0]
    assert request.character.name == "Maria S. Dela Cruz"
    assert request.mode == "story"
    assert request.settlement.kind == "Region"
    assert request.stats == StartingStats()
    assert request.settlement.leader_title == "Regional Governor"


def test_sandbox_flow_customizes_stats_and_services(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]
    screen._allow_sandbox = True  # Legacy editor remains testable, but runtime creation is restricted.
    click(screen, screen._primary_rect.center)
    click(screen, screen._mode_card_rects[1].center)
    assert screen._mode == "sandbox"
    click(screen, screen._primary_rect.center)
    assert screen._step == 2

    treasury_controls = dict(screen._stat_adjust_rects(screen._stat_card_rects[0]))
    population_controls = dict(screen._stat_adjust_rects(screen._stat_card_rects[1]))
    approval_controls = dict(screen._stat_adjust_rects(screen._stat_card_rects[2]))
    click(screen, treasury_controls["plus"].center)
    click(screen, population_controls["plus"].center)
    click(screen, approval_controls["minus"].center)

    energy_controls = dict(
        screen._service_adjust_rects(screen._service_row_rects[0])
    )
    water_controls = dict(
        screen._service_adjust_rects(screen._service_row_rects[1])
    )
    click(screen, energy_controls["plus"].center)
    click(screen, water_controls["minus"].center)

    click(screen, screen._primary_rect.center)

    request = context["begins"][0]
    assert request.mode == "sandbox"
    assert request.settlement.history == ()
    assert request.stats.treasury_millions == pytest.approx(49.6)
    assert request.stats.population == 1_870_000
    assert request.stats.approval == 63
    assert request.stats.services[0] == 93
    assert request.stats.services[1] == 86


def test_back_navigation_and_cancel_callbacks(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    click(screen, screen._back_button_rect.center)
    assert context["cancels"] == [True]

    click(screen, screen._primary_rect.center)
    click(screen, screen._mode_card_rects[0].center)
    click(screen, screen._primary_rect.center)
    assert screen._step == 2

    click(screen, screen._back_text_rect.center)
    assert screen._step == 1
    click(screen, screen._back_text_rect.center)
    assert screen._step == 0
    click(screen, screen._back_text_rect.center)
    assert context["cancels"] == [True, True]


def test_rail_steps_allow_jumping_back_only(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]
    click(screen, screen._primary_rect.center)
    click(screen, screen._mode_card_rects[0].center)
    click(screen, screen._primary_rect.center)
    assert screen._step == 2

    click(screen, screen._step_rects[2].center)
    assert screen._step == 2
    click(screen, screen._step_rects[0].center)
    assert screen._step == 0


def test_deactivate_releases_the_text_field(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]

    click(screen, screen._name_field_rect.center)
    assert screen._name_focused is True
    screen.deactivate()
    assert screen._name_focused is False


def test_renders_character_mode_story_and_sandbox_steps(new_game_factory) -> None:
    context = new_game_factory()
    screen = context["screen"]
    surface = context["surface"]

    surface.fill((0, 0, 0))
    screen.draw(surface)
    assert tuple(surface.get_at((640, 360)))[:3] != (0, 0, 0)

    screen._mode = "story"
    screen._step = 1
    surface.fill((0, 0, 0))
    screen.draw(surface)
    assert tuple(surface.get_at((640, 360)))[:3] != (0, 0, 0)

    screen._step = 2
    screen._settlement_preview = context["screen"]._on_generate_settlement("City")
    surface.fill((0, 0, 0))
    screen.draw(surface)
    assert tuple(surface.get_at((640, 360)))[:3] != (0, 0, 0)

    screen._mode = "sandbox"
    surface.fill((0, 0, 0))
    screen.draw(surface)
    assert tuple(surface.get_at((640, 360)))[:3] != (0, 0, 0)

def modified_key(screen, value, mod=0):
    screen.process_event(pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod))


def text(screen, value):
    screen.process_event(pygame.event.Event(pygame.TEXTINPUT, text=value))


def test_name_select_all_replace_cursor_and_selection_delete(new_game_factory):
    screen = new_game_factory()["screen"]
    click(screen, screen._name_field_rect.center)
    modified_key(screen, pygame.K_a, pygame.KMOD_CTRL)
    text(screen, "Maria Reyes")
    assert screen._name == "Maria Reyes"
    modified_key(screen, pygame.K_HOME)
    modified_key(screen, pygame.K_RIGHT, pygame.KMOD_CTRL | pygame.KMOD_SHIFT)
    modified_key(screen, pygame.K_DELETE)
    assert screen._name == "Reyes"
    modified_key(screen, pygame.K_HOME)
    text(screen, "José ")
    assert screen._name == "José Reyes"


def test_clipboard_copy_cut_and_paste_replaces_selection(new_game_factory, monkeypatch):
    screen = new_game_factory()["screen"]
    clipboard = [""]
    monkeypatch.setattr(pygame.scrap, "put_text", lambda value: clipboard.__setitem__(0, value))
    monkeypatch.setattr(pygame.scrap, "get_text", lambda: clipboard[0])
    click(screen, screen._name_field_rect.center)
    modified_key(screen, pygame.K_a, pygame.KMOD_CTRL)
    modified_key(screen, pygame.K_c, pygame.KMOD_CTRL)
    assert clipboard[0] == screen._name
    modified_key(screen, pygame.K_x, pygame.KMOD_CTRL)
    assert screen._name == ""
    modified_key(screen, pygame.K_v, pygame.KMOD_CTRL)
    assert screen._name == clipboard[0]
    clipboard[0] = "x" * 100
    modified_key(screen, pygame.K_a, pygame.KMOD_CTRL)
    modified_key(screen, pygame.K_v, pygame.KMOD_CTRL)
    assert screen._name == "x" * 40


@pytest.mark.parametrize("delete_key", [pygame.K_DELETE, pygame.K_BACKSPACE])
def test_held_deletion_repeats_and_stops_on_release(new_game_factory, delete_key):
    screen = new_game_factory()["screen"]
    click(screen, screen._name_field_rect.center)
    screen._name = "ABCDEFGHIJ"
    if delete_key == pygame.K_DELETE:
        modified_key(screen, pygame.K_HOME)
    modified_key(screen, delete_key)
    assert len(screen._name) == 9
    screen.update(0.6)
    assert len(screen._name) < 9
    screen.process_event(pygame.event.Event(pygame.KEYUP, key=delete_key))
    remaining = screen._name
    screen.update(1)
    assert screen._name == remaining


def test_repeat_stops_on_focus_loss(new_game_factory):
    screen = new_game_factory()["screen"]
    click(screen, screen._name_field_rect.center)
    modified_key(screen, pygame.K_BACKSPACE)
    screen.process_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    remaining = screen._name
    screen.update(1)
    assert screen._name == remaining
    assert not screen._name_focused


def test_age_can_be_typed_and_is_used_in_character(new_game_factory):
    screen = new_game_factory()["screen"]
    click(screen, screen._age_field_rect.center)
    assert screen._age_focused
    text(screen, "65")
    modified_key(screen, pygame.K_RETURN)
    assert screen._age == 65
    click(screen, screen._primary_rect.center)
    assert screen._character.age == 65
    assert screen._step == 1


@pytest.mark.parametrize("value", ["", "20", "81", "99"])
def test_invalid_age_blocks_advance_until_fixed(new_game_factory, value):
    screen = new_game_factory()["screen"]
    click(screen, screen._age_field_rect.center)
    modified_key(screen, pygame.K_a, pygame.KMOD_CTRL)
    modified_key(screen, pygame.K_BACKSPACE)
    text(screen, value)
    click(screen, screen._primary_rect.center)
    assert screen._step == 0
    assert "21 to 80" in screen._error
    click(screen, screen._age_field_rect.center)
    text(screen, "21")
    click(screen, screen._primary_rect.center)
    assert screen._step == 1
    assert screen._character.age == 21


def test_age_rejects_non_digits_escape_restores_and_stepper_still_works(new_game_factory):
    screen = new_game_factory()["screen"]
    click(screen, screen._age_field_rect.center)
    text(screen, "abc")
    assert screen._age_edit.text == "42"
    text(screen, "70")
    modified_key(screen, pygame.K_ESCAPE)
    assert screen._age_edit.text == "42"
    click(screen, dict(screen._age_adjust_rects())["plus"].center)
    assert screen._age == 43
    assert screen._age_edit.text == "43"


def test_tab_switches_between_name_and_age(new_game_factory):
    screen = new_game_factory()["screen"]
    click(screen, screen._name_field_rect.center)
    modified_key(screen, pygame.K_TAB)
    assert screen._age_focused
    text(screen, "80")
    modified_key(screen, pygame.K_TAB)
    assert screen._name_focused
    assert screen._age == 80
