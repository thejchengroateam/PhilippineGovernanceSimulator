"""Connection management and schema migration for the SQLite database."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import TracebackType

from .migrations import MIGRATIONS

SCHEMA_VERSION = len(MIGRATIONS)


class DatabaseError(RuntimeError):
    """Raised when the database cannot be opened or migrated."""


class Database:
    """Owns the application's SQLite connection and applies migrations."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._connection: sqlite3.Connection | None = None

    @property
    def is_open(self) -> bool:
        return self._connection is not None

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise DatabaseError("Database is not connected.")
        return self._connection

    def connect(self) -> sqlite3.Connection:
        """Open the database, creating and migrating it when needed."""

        if self._connection is not None:
            return self._connection

        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.path)
        except (OSError, sqlite3.Error) as exc:
            raise DatabaseError(f"Unable to open database at {self.path}.") from exc

        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            self._apply_migrations(connection)
            connection.execute("PRAGMA journal_mode = WAL").fetchone()
        except (sqlite3.Error, DatabaseError) as exc:
            connection.close()
            if isinstance(exc, DatabaseError):
                raise
            raise DatabaseError(f"Unable to initialize database at {self.path}.") from exc

        self._connection = connection
        return connection

    def close(self) -> None:
        """Close the connection. Safe to call more than once."""

        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> Database:
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _apply_migrations(self, connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version > SCHEMA_VERSION:
            raise DatabaseError(
                f"Database schema version {version} is newer than the supported "
                f"version {SCHEMA_VERSION}."
            )

        for target_version in range(version + 1, SCHEMA_VERSION + 1):
            migration = MIGRATIONS[target_version - 1]
            script = (
                "BEGIN IMMEDIATE;\n"
                f"{migration}\n"
                f"PRAGMA user_version = {target_version};\n"
                "COMMIT;"
            )
            try:
                connection.executescript(script)
            except sqlite3.Error as exc:
                connection.rollback()
                raise DatabaseError(
                    f"Failed to apply database migration {target_version}."
                ) from exc
