"""Ordered database migrations.

Each entry upgrades the schema by exactly one ``PRAGMA user_version`` step.
Append new migrations; never edit or reorder entries that have shipped.
"""

from __future__ import annotations

MIGRATIONS: tuple[str, ...] = (
    """
    CREATE TABLE app_metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );

    INSERT INTO app_metadata (key, value)
    VALUES ('application', 'Philippine Governance Simulator');
    """,
    """
    CREATE TABLE settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """,
)
