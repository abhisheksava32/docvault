import os
import tempfile
import pytest
from docvault.storage.database import VaultDB
from docvault.storage.migrations import MigrationManager


@pytest.fixture
def mm():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db = VaultDB(path)
    manager = MigrationManager(db)
    yield manager
    os.remove(path)


def test_initial_version(mm):
    assert mm.get_current_version() == 0


def test_migrate(mm):
    result = mm.migrate()
    assert result["applied"] > 0


def test_migrate_idempotent(mm):
    mm.migrate()
    result = mm.migrate()
    assert result["applied"] == 0


def test_pending(mm):
    pending = mm.get_pending()
    assert len(pending) > 0


def test_no_pending_after_migrate(mm):
    mm.migrate()
    assert len(mm.get_pending()) == 0


def test_status(mm):
    status = mm.get_status()
    assert "current_version" in status
    assert "pending" in status
    assert "up_to_date" in status


def test_applied_list(mm):
    mm.migrate()
    applied = mm.get_applied()
    assert len(applied) > 0
    assert all("version" in a for a in applied)
