"""Copy into OpenSandbox server/tests alongside test_snapshot_service.py.

Run with pytest -s on either side of the merge. This diagnostic prints
observations and checks the missing-image control on both revisions.
"""
import sqlite3
from unittest.mock import Mock

from tests.test_snapshot_service import (
    PersistedSnapshotService, SQLiteSnapshotRepository, SnapshotRuntimeStatus,
    SnapshotState, StubSandboxService, StubSnapshotRuntime, _snapshot_record,
)


def test_two_scans(tmp_path, monkeypatch):
    path = tmp_path / "snapshots.db"
    repo = SQLiteSnapshotRepository(path)
    runtime = StubSnapshotRuntime()
    key = "snap-a"
    repo.create(_snapshot_record(key, SnapshotState.CREATING))
    runtime.inspect_status_by_snapshot_id[key] = SnapshotRuntimeStatus(
        state=SnapshotState.READY, image="registry/test:snap-a"
    )
    runtime.inspect_snapshot = Mock(wraps=runtime.inspect_snapshot)
    monkeypatch.setattr(
        "opensandbox_server.repositories.snapshots.sqlite.SQLITE_BUSY_TIMEOUT_MS", 0
    )
    update = repo.update_if_state
    attempts = []

    def trace(record, *args, **kwargs):
        state = record.status.state.value
        try:
            applied = update(record, *args, **kwargs)
        except sqlite3.OperationalError as exc:
            assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
            attempts.append(state + ":busy")
            writer.rollback()
            raise
        attempts.append(state + (":saved" if applied else ":skipped"))
        return applied

    def report(scan):
        row = repo.get(key)
        print(f"scan={scan} inspections={runtime.inspect_snapshot.call_count} "
              f"writes={','.join(attempts) or '-'} state={row.status.state.value} "
              f"reason={row.status.reason} image={row.restore_config.image}")
        attempts.clear()
        runtime.inspect_snapshot.reset_mock()

    monkeypatch.setattr(repo, "update_if_state", trace)
    with sqlite3.connect(path) as writer:
        writer.execute("BEGIN IMMEDIATE")
        service = PersistedSnapshotService(repo, StubSandboxService(), snapshot_runtime=runtime)
        assert attempts[0] == "Ready:busy"
        report(1)
        service.recover_unfinished_snapshots()
        report(2)
        assert not runtime.calls and not runtime.delete_calls
        repo.create(_snapshot_record("snap-missing", SnapshotState.CREATING))
        service.recover_unfinished_snapshots()
        status = repo.get("snap-missing").status
        assert status.state == SnapshotState.FAILED
        assert status.reason == "snapshot_recovery_missing_image"
        print("control=Failed reason=" + status.reason)
        service.close()
