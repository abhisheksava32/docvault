import os
import tempfile
import shutil
import pytest
from docvault.core.workspace import Workspace
from docvault.core.config import VaultConfig


@pytest.fixture
def workspace():
    d = tempfile.mkdtemp()
    config = VaultConfig(vault_path=d)
    ws = Workspace(config)
    ws.ensure_dirs()
    yield ws
    shutil.rmtree(d, ignore_errors=True)


def test_ensure_dirs(workspace):
    assert os.path.isdir(workspace.root)


def test_workspace_info(workspace):
    info = workspace.get_workspace_info()
    assert info["root"] == str(workspace.root)
    assert info["total_files"] >= 0


def test_write_and_read(workspace):
    workspace.write_file("test.md", "# Hello\n\nContent")
    content = workspace.read_file("test.md")
    assert content is not None
    assert "Hello" in content


def test_read_nonexistent(workspace):
    assert workspace.read_file("nope.md") is None


def test_delete_file(workspace):
    workspace.write_file("delete_me.md", "temp")
    assert workspace.delete_file("delete_me.md")
    assert workspace.read_file("delete_me.md") is None


def test_delete_nonexistent(workspace):
    assert not workspace.delete_file("nope.md")


def test_find_markdown(workspace):
    workspace.write_file("doc1.md", "# Doc 1")
    workspace.write_file("sub/doc2.md", "# Doc 2")
    files = workspace.find_markdown_files()
    assert len(files) >= 2


def test_list_folders(workspace):
    workspace.create_folder("projects")
    workspace.create_folder("notes")
    folders = workspace.list_folders()
    assert "projects" in folders
    assert "notes" in folders


def test_recent_files(workspace):
    workspace.write_file("old.md", "old")
    workspace.write_file("new.md", "new")
    recent = workspace.get_recent_files(limit=1)
    assert len(recent) == 1


def test_cleanup_empty(workspace):
    workspace.create_folder("empty_dir")
    removed = workspace.cleanup_empty_folders()
    assert removed >= 0


def test_folder_stats(workspace):
    workspace.write_file("docs/a.md", "word " * 50)
    workspace.write_file("docs/b.md", "word " * 30)
    stats = workspace.calculate_folder_stats()
    assert len(stats) >= 1
