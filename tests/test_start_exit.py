import pygame
import pytest
from philippine_governance_simulator.app import Game
from philippine_governance_simulator.paths import AppPaths
from philippine_governance_simulator.settings import GameSettings, SettingsStore
from philippine_governance_simulator.db import Database

@pytest.mark.parametrize('confirm_quit', [True,False])
def test_start_escape_always_confirms_independently_of_game_preference(tmp_path,confirm_quit):
    paths=AppPaths.for_data_dir(tmp_path/'data')
    db=Database(paths.database_file)
    db.connect()
    SettingsStore(db).save(GameSettings(confirm_quit=confirm_quit))
    db.close()
    game=Game(paths=paths)
    game.initialize()
    try:
        game._running=True
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
        game.process_events()
        assert game.flow.start_screen.confirming_quit
        assert game.is_running
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RIGHT))
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN))
        game.process_events()
        assert not game.is_running
    finally:
        game.shutdown()
