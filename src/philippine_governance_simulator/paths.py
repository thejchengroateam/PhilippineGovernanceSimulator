"""OS-aware locations for user data and logs."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_DIRECTORY_NAME = "PhilippineGovernanceSimulator"
DATA_DIR_ENV_VAR = "PGS_DATA_DIR"


def _default_data_directory() -> Path:
    """Return the per-user data directory, honoring ``PGS_DATA_DIR``."""

    override = os.environ.get(DATA_DIR_ENV_VAR, "").strip()
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
        base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        return base / APP_DIRECTORY_NAME

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIRECTORY_NAME

    xdg_data_home = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg_data_home).expanduser() if xdg_data_home else Path.home() / ".local" / "share"
    return base / APP_DIRECTORY_NAME


@dataclass(frozen=True, slots=True)
class AppPaths:
    """Filesystem locations owned by the application at runtime."""

    data_dir: Path
    database_file: Path
    log_file: Path

    @classmethod
    def default(cls) -> AppPaths:
        """Build paths for the current user on this operating system."""

        return cls.for_data_dir(_default_data_directory())

    @classmethod
    def for_data_dir(cls, data_dir: str | os.PathLike[str]) -> AppPaths:
        """Build paths from an explicit data directory."""

        directory = Path(data_dir).expanduser()
        return cls(
            data_dir=directory,
            database_file=directory / "game.db",
            log_file=directory / "logs" / "app.log",
        )
