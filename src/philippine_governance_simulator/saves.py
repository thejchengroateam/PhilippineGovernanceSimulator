"""Versioned JSON saves. Atomic replacement, last-good backups, bounded imports."""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .session import GameSession
from .engines.city import city_from_dict
from .engines.time import ClockState
from .ui.new_game_view import CharacterDraft, SettlementPreview, StartingStats
from .ui.save_view import SaveSummaryView

MAX_BYTES = 8 * 1024 * 1024
LOGGER = logging.getLogger(__name__)


class SaveError(ValueError):
    """Invalid, unsupported, or unavailable save data."""


def _text(value, limit=200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise SaveError("Invalid or oversized text in save file.")
    if any(ord(c) < 32 for c in value):
        raise SaveError("Control characters are not allowed in save text.")
    return value


@dataclass(frozen=True)
class SaveRecord:
    save_id: str
    created_at: str
    updated_at: str
    session: GameSession

    def document(self):
        return {"format": "pgs-save", "version": 2 if self.session.city is not None else 1, **asdict(self)}


def decode(data) -> SaveRecord:
    try:
        if not isinstance(data, dict) or data.get("format") != "pgs-save":
            raise SaveError("Not a Philippine Governance Simulator save.")
        if type(data.get("version")) is not int or data["version"] not in (1,2):
            raise SaveError("Unsupported save version; this file was not changed.")
        save_id = data["save_id"]
        if not isinstance(save_id, str) or not re.fullmatch(r"[0-9a-f]{32}", save_id):
            raise SaveError("Invalid save identifier.")
        for field in ("created_at", "updated_at"):
            stamp = datetime.fromisoformat(_text(data[field], 50))
            if stamp.tzinfo is None:
                raise SaveError("Save timestamps must include a timezone.")
        raw = data["session"]
        character = raw["character"]
        _text(character["name"], 40)
        settlement = dict(raw["settlement"])
        for field in ("kind", "name", "region", "leader_title"):
            _text(settlement[field])
        history = settlement["history"]
        if not isinstance(history, list) or len(history) > 100:
            raise SaveError("Invalid settlement history.")
        settlement["history"] = tuple(_text(item, 10000) for item in history)
        stats = dict(raw["stats"])
        if not isinstance(stats["services"], list):
            raise SaveError("Invalid service values.")
        stats["services"] = tuple(stats["services"])
        if data["version"] == 2 and (raw.get("city") is None or raw.get("clock") is None):
            raise SaveError("Simulation saves require both city and time data.")
        session = GameSession(
            character=CharacterDraft(**character), mode=raw["mode"],
            settlement=SettlementPreview(**settlement), stats=StartingStats(**stats),
            save_name=_text(raw["save_name"], 120), days_in_office=raw["days_in_office"],
            selected_section=raw.get("selected_section", "overview"),
            city=city_from_dict(raw["city"]) if raw.get("city") is not None else None,
            clock=ClockState(**raw["clock"]) if raw.get("clock") is not None else None,
        )
        return SaveRecord(save_id, data["created_at"], data["updated_at"], session)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        if isinstance(exc, SaveError):
            raise
        raise SaveError(f"Invalid save data: {exc}") from exc


def _read(path):
    with Path(path).open("rb") as stream:
        content = stream.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise SaveError("Save file exceeds the 8 MB limit.")
    try:
        return json.loads(content)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise SaveError("Save file is not valid UTF-8 JSON.") from exc


def _atomic(path: Path, document):
    payload = json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise SaveError("Save data exceeds the 8 MB limit.")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".pgs-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


class SaveStore:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.issues: dict[str, str] = {}

    def _path(self, save_id):
        if not isinstance(save_id, str) or not re.fullmatch(r"[0-9a-f]{32}", save_id):
            raise SaveError("Invalid save identifier.")
        path = self.directory / f"{save_id}.pgsave"
        if path.is_symlink() or path.with_suffix(".bak").is_symlink():
            raise SaveError("Symbolic links cannot be used as local saves.")
        return path

    def load(self, save_id):
        path = self._path(save_id)
        try:
            record = decode(_read(path))
            if record.save_id != save_id:
                raise SaveError("Save identifier does not match its filename.")
            return record
        except (OSError, SaveError) as exc:
            raise SaveError(f"Unable to load {save_id}: {exc}") from exc

    def records(self):
        self.issues = {}
        records = []
        for path in self.directory.glob("*.pgsave"):
            try:
                records.append(self.load(path.stem))
            except SaveError as exc:
                self.issues[path.name] = str(exc)
                LOGGER.warning("Skipping unreadable save %s: %s", path, exc)
        return tuple(sorted(records, key=lambda r: (datetime.fromisoformat(r.updated_at), r.save_id), reverse=True))

    def summaries(self):
        return tuple(SaveSummaryView(
            save_id=r.save_id, name=r.session.save_name,
            leader_name=r.session.character.name, settlement_kind=r.session.settlement.kind,
            settlement_name=r.session.settlement.name, region=r.session.settlement.region,
            mode=r.session.mode, last_played=datetime.fromisoformat(r.updated_at).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            playtime=(f"{r.session.clock.elapsed_minutes:,} game minutes" if r.session.clock else f"{r.session.days_in_office} days in office"), chapter=(r.session.clock.now.strftime("%d %b %Y, %H:%M") if r.session.clock else "Local session"),
        ) for r in self.records())

    def create(self, session):
        now = datetime.now(timezone.utc).isoformat()
        record = SaveRecord(uuid4().hex, now, now, session)
        record = decode(json.loads(json.dumps(record.document(), allow_nan=False)))
        _atomic(self._path(record.save_id), record.document())
        return record

    def save(self, save_id, session):
        old = self.load(save_id)
        record = replace(old, session=session, updated_at=datetime.now(timezone.utc).isoformat())
        record = decode(json.loads(json.dumps(record.document(), allow_nan=False)))
        path = self._path(save_id)
        _atomic(path.with_suffix(".bak"), old.document())
        _atomic(path, record.document())
        return record

    def rename(self, save_id, name):
        return self.save(save_id, replace(self.load(save_id).session, save_name=_text(name, 120).strip()))

    def delete(self, save_id):
        path = self._path(save_id)
        # Remove backup first so a failed operation leaves the primary available.
        path.with_suffix(".bak").unlink(missing_ok=True)
        path.unlink()

    def restore_backup(self, save_id):
        path = self._path(save_id)
        record = decode(_read(path.with_suffix(".bak")))
        if record.save_id != save_id:
            raise SaveError("Backup identifier mismatch.")
        _atomic(path, record.document())
        return record

    def export_file(self, destination, save_id=None):
        target = Path(destination).resolve()
        # Exports must never overwrite the managed library or its backups.
        if target.is_relative_to(self.directory.resolve()):
            raise SaveError("Choose an export location outside the save library.")
        document = self.load(save_id).document() if save_id else {
            "format": "pgs-save-bundle", "version": 1,
            "saves": [r.document() for r in self.records()],
        }
        if save_id is None and not 1 <= len(document["saves"]) <= 100:
            raise SaveError("Export bundles require 1 to 100 saves; download individual saves instead.")
        _atomic(target, document)

    def import_file(self, source):
        document = _read(source)
        if isinstance(document, dict) and document.get("format") == "pgs-save-bundle":
            if type(document.get("version")) is not int or document["version"] != 1:
                raise SaveError("Unsupported bundle version.")
            entries = document.get("saves")
            if not isinstance(entries, list) or not 1 <= len(entries) <= 100:
                raise SaveError("A bundle must contain 1 to 100 saves.")
        else:
            entries = [document]
        records = [decode(entry) for entry in entries]
        # Imported copies always receive fresh IDs; existing saves are never overwritten.
        imported = []
        try:
            for record in records:
                copy = replace(record, save_id=uuid4().hex)
                _atomic(self._path(copy.save_id), copy.document())
                imported.append(copy)
        except (OSError, SaveError):
            for record in imported:
                self._path(record.save_id).unlink(missing_ok=True)
            raise
        return tuple(imported)
