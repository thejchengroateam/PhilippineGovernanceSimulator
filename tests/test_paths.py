from __future__ import annotations

from pathlib import Path

from philippine_governance_simulator.paths import DATA_DIR_ENV_VAR, AppPaths


def test_for_data_dir_derives_database_and_log_paths(tmp_path: Path) -> None:
    data_dir = tmp_path / "nested" / "data"

    paths = AppPaths.for_data_dir(data_dir)

    assert paths.data_dir == data_dir
    assert paths.database_file == data_dir / "game.db"
    assert paths.log_file == data_dir / "logs" / "app.log"


def test_default_honors_data_directory_override(monkeypatch, tmp_path: Path) -> None:
    override = tmp_path / "override"
    monkeypatch.setenv(DATA_DIR_ENV_VAR, str(override))

    paths = AppPaths.default()

    assert paths == AppPaths.for_data_dir(override)
