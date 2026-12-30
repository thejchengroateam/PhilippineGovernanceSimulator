from dataclasses import replace
import json
import pygame
import pygame_gui
import pytest
from philippine_governance_simulator.app import Game
from philippine_governance_simulator.paths import AppPaths
from philippine_governance_simulator.session import GameSession,random_settlement,story_history
from philippine_governance_simulator.ui.new_game_view import CharacterDraft,NewGameRequest,StartingStats
from philippine_governance_simulator.engines.city import CityEngine
from philippine_governance_simulator.saves import SaveStore,SaveError
from philippine_governance_simulator import file_dialogs

@pytest.fixture
def game(tmp_path,monkeypatch):
    monkeypatch.setattr(file_dialogs,'error',lambda message:None)
    g=Game(paths=AppPaths.for_data_dir(tmp_path/'data'));g.initialize()
    yield g
    g.shutdown()

def begin(game):
    game.flow._begin_new_game(NewGameRequest(CharacterDraft(),'story',random_settlement('City'),StartingStats()))
    return game.flow


def test_live_city_advances_without_using_actions_and_resumes_exactly(game):
    flow=begin(game)
    assert flow.session.clock.now.year==2035
    assert flow.session.city.population==24000
    assert flow.home_screen.selected_section_key=='overview'
    flow.update(.4)
    flow.update(.6)
    assert flow.session.clock.elapsed_minutes==flow.session.city.elapsed_minutes==1
    assert flow.home_screen._view.game_time==flow.session.clock.now
    assert flow.home_screen._view.liquid_cash.amount.startswith('PHP')
    before=flow.session
    game.shutdown();game.initialize();game.flow._continue_latest()
    assert game.flow.session==before
    game.flow.update(1)
    assert game.flow.session.city==CityEngine.advance(before.city,1)


def test_time_controls_pause_speed_and_menu_pause(game):
    flow=begin(game)
    flow._time_control(30)
    flow.update(.5)
    assert flow.session.clock.elapsed_minutes==15
    flow._time_control(None)
    before=flow.session
    flow.update(10)
    assert flow.session==before
    flow._time_control(5)
    flow._open_home_menu()
    before=flow.session
    flow.update(10)
    assert flow.session==before
    flow._close_menu();flow.update(1)
    assert flow.session.clock.elapsed_minutes==20


def test_speed_buttons_receive_real_pointer_input_and_persist(game):
    flow=begin(game)
    rect=flow.home_screen._time_buttons['30'].rect
    for kind in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP):
        pygame.event.post(pygame.event.Event(kind,pos=rect.center,button=1))
    game.process_events();game.process_events()
    assert flow.session.clock.speed==30
    assert flow.save_store.load(flow.saves[0].save_id).session.clock.speed==30


def test_action_center_only_toggles_panels_and_expand_opens_directory(game):
    flow=begin(game);home=flow.home_screen
    original=flow.session.city
    home.select_section('mayor')
    assert home.selected_section_key=='mayor'
    assert all(not b.visible for b in home._nav_buttons.values())
    assert home._section_back_button.visible
    assert all(not tip.body for key,tip in home._tooltips.items() if key.startswith('tile.'))
    game.render()
    home.select_section('mayor')
    assert home.selected_section_key=='overview'
    assert all(b.visible for b in home._nav_buttons.values())
    home.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED,ui_element=home._expand_button))
    assert flow.active_screen=='departments'
    assert len(flow._departments_screen._entries)>len(home._nav_buttons)
    game.render()
    flow._open_department('health')
    assert flow.active_screen=='home'
    assert home.selected_section_key=='health'
    assert flow.session.city==original


def test_sandbox_is_blocked_in_wizard_and_controller(game):
    flow=game.flow;flow._show_new_game();wizard=flow.new_game_screen
    wizard._advance()
    pos=wizard._mode_card_rects[1].center
    wizard.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=pos,button=1))
    assert wizard._mode is None and wizard._error
    flow._begin_new_game(NewGameRequest(CharacterDraft(),'sandbox',random_settlement('City'),StartingStats()))
    assert flow.session is None and len(flow.saves)==0
    assert flow.last_error


def test_story_declares_future_date_and_inherited_stock():
    history=' '.join(story_history('City','Test City'))
    assert '2035' in history and '24,000' in history
    assert 'Water stores cover three days' in history
    assert 'palengke' in history


def test_version_two_world_roundtrip_import_export_and_validation(game,tmp_path):
    flow=begin(game);flow._time_control(120);flow.update(1)
    session=flow.session
    path=tmp_path/'world.pgsave'
    flow._flush_session();flow.save_store.export_file(path,flow.saves[0].save_id)
    raw=json.loads(path.read_text(encoding='utf-8'))
    assert raw['version']==2
    imported=flow.save_store.import_file(path)[0]
    assert imported.session==session
    raw['session']['clock']['elapsed_minutes']+=1
    path.write_text(json.dumps(raw),encoding='utf-8')
    with pytest.raises(SaveError):flow.save_store.import_file(path)


def test_legacy_story_migrates_on_load_with_backup_and_sandbox_stays_restricted(game):
    store=game.flow.save_store
    legacy=GameSession(CharacterDraft(),'story',random_settlement('City'),StartingStats(),save_name='Old story')
    record=store.create(legacy)
    game.flow.load_game(record.save_id)
    assert game.flow.session.city is not None
    assert game.flow.session.clock.elapsed_minutes==0
    assert (store.directory/f'{record.save_id}.bak').is_file()
    old_sandbox=store.create(replace(legacy,mode='sandbox',save_name='Old sandbox'))
    current=game.flow.session
    game.flow.load_game(old_sandbox.save_id)
    assert game.flow.session==current
    assert store.load(old_sandbox.save_id).session.city is None


def test_failed_simulation_autosave_pauses_without_advancing_again(game,monkeypatch):
    flow=begin(game)
    def failure(*args):raise OSError('disk full')
    monkeypatch.setattr(flow.save_store,'save',failure)
    flow.update(1)
    assert flow.session.clock.paused and flow._simulation_blocked
    before=flow.session
    flow.update(1)
    assert flow.session==before
    assert flow.last_error=='disk full'


def test_graceful_close_flushes_subsecond_city_time_and_no_offline_progress(game):
    flow=begin(game)
    flow.update(.35)
    before=flow.session
    game.shutdown();game.initialize();game.flow._continue_latest()
    assert game.flow.session.clock==before.clock
    game.flow.update(.65)
    assert game.flow.session.city.elapsed_minutes==1


def test_daily_hud_days_in_office_matches_saved_clock(game):
    flow=begin(game);flow._time_control(120)
    for _ in range(8):flow.update(1)
    assert flow.session.clock.now.day==2
    assert flow.session.days_in_office==flow.home_screen._view.days_in_office==1


def test_display_resize_preserves_live_time_controls_and_engine_state(game):
    flow=begin(game);flow._time_control(30);flow.update(.3)
    before=flow.session
    flow._open_home_menu()
    flow._handle_settings_changed(replace(flow.settings,window_size='1280x800'))
    game.update(.01)
    assert flow.session==before
    flow._close_menu()
    assert flow.home_screen._view.time_speed==30
    assert flow.home_screen._time_buttons['pause'].visible
    flow.update(.7)
    assert flow.session.clock.elapsed_minutes==30
