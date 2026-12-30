from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from philippine_governance_simulator.config import APP_TITLE
from philippine_governance_simulator.db import SCHEMA_VERSION, Database, DatabaseError


def test_connect_creates_and_migrates_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "game.db"
    database = Database(path)

    connection = database.connect()

    assert path.is_file()
    assert database.is_open
    assert database.connection is connection
    assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    application = connection.execute(
        "SELECT value FROM app_metadata WHERE key = 'application'"
    ).fetchone()
    assert application["value"] == APP_TITLE

    assert database.connect() is connection
    database.close()
    assert not database.is_open
    with pytest.raises(DatabaseError, match="not connected"):
        database.connection

    database.close()  # Closing an already closed database is harmless.


def test_reopening_preserves_data_and_does_not_rerun_migrations(tmp_path: Path) -> None:
    path = tmp_path / "game.db"

    with Database(path) as database:
        database.connection.execute(
            "INSERT INTO app_metadata (key, value) VALUES ('setting', 'enabled')"
        )
        database.connection.commit()

    with Database(path) as database:
        row = database.connection.execute(
            "SELECT value FROM app_metadata WHERE key = 'setting'"
        ).fetchone()
        assert row["value"] == "enabled"
        assert database.connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION


def test_rejects_database_from_a_newer_schema_version(tmp_path: Path) -> None:
    path = tmp_path / "game.db"
    connection = sqlite3.connect(path)
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    connection.commit()
    connection.close()

    with pytest.raises(DatabaseError, match="newer"):
        Database(path).connect()


def test_context_manager_closes_after_an_error(tmp_path: Path) -> None:
    database = Database(tmp_path / "game.db")

    with pytest.raises(RuntimeError, match="boom"):
        with database:
            raise RuntimeError("boom")

    assert not database.is_open
