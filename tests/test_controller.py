from dataclasses import replace
import pygame
import pytest

from philippine_governance_simulator.app import Game
from philippine_governance_simulator.paths import AppPaths
from philippine_governance_simulator.ui.new_game_view import CharacterDraft, NewGameRequest, StartingStats
from philippine_governance_simulator.session import random_settlement
from philippine_governance_simulator import file_dialogs

@pytest.fixture
def game(tmp_path, monkeypatch):
    monkeypatch.setattr(file_dialogs, "error", lambda message: None)
    instance = Game(paths=AppPaths.for_data_dir(tmp_path / "data"))
    instance.initialize()
    yield instance
    instance.shutdown()

def request(name="Local leader"):
    return NewGameRequest(CharacterDraft(name=name), "story", random_settlement("Barangay"), StartingStats(approval=77))

def key(flow, value):
    flow.process_event(pygame.event.Event(pygame.KEYDOWN, key=value, mod=0))

def click(flow, pos):
    flow.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))

def test_new_game_save_restart_continue(game):
    game.flow._begin_new_game(request())
    session = game.flow.session
    assert game.active_screen == "home"
    assert len(game.flow.saves) == 1
    game.flow.save_game()
    paths = game.paths
    game.shutdown()
    game.initialize()
    assert game.active_screen == "start"
    assert game.flow.start_screen.save_count == 1
    game.flow._continue_latest()
    assert game.flow.session == session
    assert game.flow.home_screen._view.approval.percent == 64

def test_empty_library_manager_import_and_new_game_reachable(game):
    game.flow._game_action("save_manager")
    assert game.active_screen == "load_save"
    click(game.flow, game.flow.load_save_screen._new_rect.center)
    assert game.active_screen == "new_game"

def test_card_load_and_navigation_from_home(game):
    game.flow._begin_new_game(request("First"))
    first = game.flow.saves[0]
    game.flow._begin_new_game(request("Second"))
    game.flow._game_action("save_manager")
    assert game.active_screen == "load_save"
    screen = game.flow.load_save_screen
    index = next(i for i,s in enumerate(screen.saves) if s.save_id == first.save_id)
    rect = screen._card_rects()[index]
    click(game.flow, (rect.x + 100, rect.y + 25))
    assert game.active_screen == "home"
    assert game.flow.session.character.name == "First"
    game.flow._game_action("main_menu")
    assert game.active_screen == "start"

def test_rename_export_import_delete_through_manager(game, tmp_path, monkeypatch):
    flow = game.flow
    flow._begin_new_game(request())
    original = flow.saves[0].save_id
    flow._game_action("save_manager")
    monkeypatch.setattr(file_dialogs, "rename", lambda current: "Renamed locally")
    flow._save_action("rename", original)
    assert flow.session.save_name == "Renamed locally"
    assert flow.saves[0].name == "Renamed locally"
    target = tmp_path / "export.pgbundle"
    monkeypatch.setattr(file_dialogs, "export_save", lambda bundle: target)
    flow._save_action("export", None)
    monkeypatch.setattr(file_dialogs, "open_save", lambda: target)
    flow._save_action("import", None)
    assert len(flow.saves) == 2
    monkeypatch.setattr(file_dialogs, "confirm_delete", lambda: False)
    flow._save_action("delete", original)
    assert len(flow.saves) == 2
    monkeypatch.setattr(file_dialogs, "confirm_delete", lambda: True)
    flow._save_action("delete", original)
    assert len(flow.saves) == 1
    assert flow.session is None
    assert flow.start_screen.save_count == 1

def test_failed_new_save_keeps_wizard_and_existing_session(game, monkeypatch):
    flow = game.flow
    flow._show_new_game()
    def failure(session):
        raise OSError("disk full")
    monkeypatch.setattr(flow.save_store, "create", failure)
    flow._begin_new_game(request())
    assert flow.active_screen == "new_game"
    assert flow.new_game_screen is not None
    assert flow.session is None
    assert flow.last_error == "disk full"

def test_failed_load_keeps_current_session(game):
    flow = game.flow
    flow._begin_new_game(request())
    session = flow.session
    flow.load_game("a" * 32)
    assert flow.session == session
    assert flow.last_error is not None

def test_save_manager_paginates_and_allows_loading_fourth_save(game):
    flow = game.flow
    for index in range(4):
        flow._begin_new_game(request(str(index)))
    flow._game_action("save_manager")
    screen = flow.load_save_screen
    assert len(screen._card_rects()) == 3
    flow.process_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1, x=0))
    assert len(screen._card_rects()) == 1
    selected = screen._visible_saves()[0]
    click(flow, (screen._card_rects()[0].x+100, screen._card_rects()[0].y+25))
    assert flow.session.character.name == selected.leader_name

def test_department_action_autosaves_before_close_and_resumes(game):
    flow = game.flow
    flow._begin_new_game(request())
    flow.home_screen.select_section("finance")
    identifier = flow.saves[0].save_id
    assert flow.save_store.load(identifier).session.selected_section == "finance"
    assert flow._status == "Autosaved locally"
    game.shutdown()
    game.initialize()
    game.flow._continue_latest()
    assert game.flow.home_screen.selected_section_key == "finance"
    assert game.flow.session.selected_section == "finance"


def test_failed_autosave_rejects_action_without_losing_previous_state(game, monkeypatch):
    flow = game.flow
    flow._begin_new_game(request())
    original = flow.session
    def failure(identifier, session):
        raise OSError("disk full")
    monkeypatch.setattr(flow.save_store, "save", failure)
    flow.home_screen.select_section("health")
    assert flow.session == original
    assert flow.home_screen.selected_section_key == "overview"
    assert flow.save_store.load(flow.saves[0].save_id).session == original
    assert flow.last_error == "disk full"


def test_no_autosave_write_on_hover_menu_or_unchanged_selection(game, monkeypatch):
    flow = game.flow
    flow._begin_new_game(request())
    flow._time_control(None)
    writes = []
    monkeypatch.setattr(flow.save_store, "save", lambda *args: writes.append(args))
    flow.home_screen.select_section("overview")
    key(flow, pygame.K_ESCAPE)
    key(flow, pygame.K_ESCAPE)
    flow.update(1)
    assert writes == []
