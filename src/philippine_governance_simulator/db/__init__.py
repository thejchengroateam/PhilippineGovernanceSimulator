"""SQLite persistence layer."""

from .database import SCHEMA_VERSION, Database, DatabaseError

__all__ = ["SCHEMA_VERSION", "Database", "DatabaseError"]
