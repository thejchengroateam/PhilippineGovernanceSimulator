from dataclasses import replace
import json
import pytest

from philippine_governance_simulator.saves import SaveStore, SaveError
from philippine_governance_simulator.session import GameSession, random_settlement
from philippine_governance_simulator.ui.new_game_view import CharacterDraft, StartingStats

@pytest.fixture
def session():
    return GameSession(CharacterDraft(name="José Reyes"), "story", random_settlement("City"), StartingStats(), "My local save", 4)

@pytest.fixture
def store(tmp_path):
    return SaveStore(tmp_path / "saves")

def test_restart_roundtrip_preserves_all_session_fields(store, session):
    record = store.create(session)
    reopened = SaveStore(store.directory)
    assert reopened.load(record.save_id).session == session
    assert reopened.summaries()[0].name == session.save_name
    assert not list(store.directory.glob("*.tmp"))

def test_rename_backup_restore_and_delete(store, session):
    record = store.create(session)
    renamed = store.rename(record.save_id, "Renamed")
    assert renamed.session.save_name == "Renamed"
    assert renamed.created_at == record.created_at
    assert store.restore_backup(record.save_id).session == session
    store.delete(record.save_id)
    assert store.records() == ()
    assert not list(store.directory.iterdir())

def test_failed_replace_preserves_original_and_cleans_temp(store, session, monkeypatch):
    from philippine_governance_simulator import saves
    record = store.create(session)
    original_replace = saves.os.replace
    def fail_primary(source, target):
        if str(target).endswith(".pgsave"):
            raise OSError("disk unavailable")
        original_replace(source, target)
    monkeypatch.setattr(saves.os, "replace", fail_primary)
    with pytest.raises(OSError):
        store.rename(record.save_id, "Changed")
    assert store.load(record.save_id).session == session
    assert not list(store.directory.glob("*.tmp"))

@pytest.mark.parametrize("change", [
    lambda d: d.update(version=2),
    lambda d: d.update(version=True),
    lambda d: d.update(save_id="../../escape"),
    lambda d: d["session"].update(mode="unknown"),
    lambda d: d["session"]["stats"].update(services=[101]*8),
    lambda d: d["session"]["character"].update(age=True),
    lambda d: d["session"]["settlement"].update(history="wrong"),
    lambda d: d["session"].update(save_name=""),
    lambda d: d["session"].update(days_in_office=-1),
    lambda d: d.update(updated_at="2026-12-30"),
])
def test_bad_import_never_changes_library(store, session, tmp_path, change):
    record = store.create(session)
    document = record.document()
    change(document)
    source = tmp_path / "bad.pgsave"
    source.write_text(json.dumps(document))
    with pytest.raises(SaveError):
        store.import_file(source)
    assert store.records() == (record,)

def test_single_and_bundle_exports_import_as_independent_copies(store, session, tmp_path):
    first = store.create(session)
    second = store.create(replace(session, save_name="Second"))
    single = tmp_path / "one.pgsave"
    bundle = tmp_path / "all.pgbundle"
    store.export_file(single, first.save_id)
    store.export_file(bundle)
    copied = store.import_file(single)
    assert copied[0].session == session
    assert copied[0].save_id != first.save_id
    imported = store.import_file(bundle)
    assert len(imported) == 2
    assert len(store.records()) == 5
    assert store.records()[0].save_id == second.save_id or store.records()[0].session.save_name == "Second"

def test_corrupt_file_does_not_hide_other_saves_and_backup_is_recoverable(store, session):
    record = store.create(session)
    store.save(record.save_id, session)
    path = store.directory / f"{record.save_id}.pgsave"
    path.write_text("broken")
    good = store.create(replace(session, save_name="Good"))
    assert store.records() == (good,)
    assert path.name in store.issues
    assert store.restore_backup(record.save_id).session == session

@pytest.mark.parametrize("identifier", ["../bad", "", "A"*32, None])
def test_unsafe_identifiers_rejected(store, identifier):
    with pytest.raises(SaveError):
        store.load(identifier)

def test_bundle_is_fully_validated_before_import(store, session, tmp_path):
    record = store.create(session)
    source = tmp_path / "bundle.pgbundle"
    source.write_text(json.dumps({"format":"pgs-save-bundle", "version":1, "saves":[record.document(), {}]}))
    with pytest.raises(SaveError):
        store.import_file(source)
    assert store.records() == (record,)

def test_oversize_import_and_export_into_library_rejected(store, session, tmp_path):
    store.create(session)
    source = tmp_path / "huge"
    source.write_bytes(b" " * (8*1024*1024+1))
    with pytest.raises(SaveError):
        store.import_file(source)
    with pytest.raises(SaveError):
        store.export_file(store.directory / "oops.pgbundle")

def test_import_write_failure_rolls_back_all_new_copies(store, session, tmp_path, monkeypatch):
    from philippine_governance_simulator import saves
    original = store.create(session)
    document = {"format": "pgs-save-bundle", "version": 1,
                "saves": [original.document(), original.document()]}
    source = tmp_path / "import.pgbundle"
    source.write_text(json.dumps(document))
    real_atomic = saves._atomic
    calls = []
    def fail_second(path, data):
        calls.append(path)
        if len(calls) == 2:
            raise OSError("disk full during import")
        real_atomic(path, data)
    monkeypatch.setattr(saves, "_atomic", fail_second)
    with pytest.raises(OSError, match="disk full"):
        store.import_file(source)
    assert store.records() == (original,)
    assert len(list(store.directory.iterdir())) == 1


def test_invalid_rename_preserves_primary_and_backup(store, session):
    record = store.create(session)
    with pytest.raises(SaveError):
        store.rename(record.save_id, " " * 5)
    assert store.load(record.save_id) == record
    assert not (store.directory / f"{record.save_id}.bak").exists()


def test_empty_library_export_is_explicit_error(store, tmp_path):
    target = tmp_path / "empty.pgbundle"
    with pytest.raises(SaveError):
        store.export_file(target)
    assert not target.exists()

def test_old_save_without_selected_department_still_loads(store, session, tmp_path):
    record = store.create(session)
    document = record.document()
    document["session"].pop("selected_section")
    source = tmp_path / "older.pgsave"
    source.write_text(json.dumps(document))
    assert store.import_file(source)[0].session.selected_section == "overview"
