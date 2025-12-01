import os
import pytest
from docvault.storage.backup import BackupManager


def test_create_backup(service, sample_docs, tmp_dir):
    bm = BackupManager(service.db, backup_dir=os.path.join(tmp_dir, "bak"))
    path = bm.create_backup("test")
    assert os.path.exists(path)
    assert os.path.exists(os.path.join(path, "documents.json"))
    assert os.path.exists(os.path.join(path, "meta.json"))


def test_list_backups(service, sample_docs, tmp_dir):
    bak_dir = os.path.join(tmp_dir, "bak2")
    bm = BackupManager(service.db, backup_dir=bak_dir)
    bm.create_backup("first")
    bm.create_backup("second")
    backups = bm.list_backups()
    assert len(backups) == 2


def test_delete_backup(service, sample_docs, tmp_dir):
    bak_dir = os.path.join(tmp_dir, "bak3")
    bm = BackupManager(service.db, backup_dir=bak_dir)
    bm.create_backup("del_me")
    backups = bm.list_backups()
    assert bm.delete_backup(backups[0]["name"])
    assert len(bm.list_backups()) == 0


def test_cleanup_old(service, sample_docs, tmp_dir):
    bak_dir = os.path.join(tmp_dir, "bak4")
    bm = BackupManager(service.db, backup_dir=bak_dir)
    for i in range(7):
        bm.create_backup(f"bak_{i}")
    deleted = bm.cleanup_old(keep=3)
    assert deleted == 4
    assert len(bm.list_backups()) == 3
