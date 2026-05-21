import os
import tempfile
import time
from docvault.core.watcher import FileWatcher


def test_scan_empty_dir():
    with tempfile.TemporaryDirectory() as d:
        w = FileWatcher(d)
        events = w.scan()
        assert events == []


def test_detect_new_file():
    with tempfile.TemporaryDirectory() as d:
        w = FileWatcher(d, extensions=[".md"])
        w.scan()
        with open(os.path.join(d, "test.md"), "w") as f:
            f.write("hello")
        events = w.scan()
        assert len(events) == 1
        assert events[0]["type"] == "created"


def test_detect_modified():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "test.md")
        with open(path, "w") as f:
            f.write("v1")
        w = FileWatcher(d, extensions=[".md"])
        w.scan()
        with open(path, "w") as f:
            f.write("v2")
        events = w.scan()
        assert len(events) == 1
        assert events[0]["type"] == "modified"


def test_detect_deleted():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "test.md")
        with open(path, "w") as f:
            f.write("temp")
        w = FileWatcher(d, extensions=[".md"])
        w.scan()
        os.remove(path)
        events = w.scan()
        assert len(events) == 1
        assert events[0]["type"] == "deleted"


def test_callbacks():
    with tempfile.TemporaryDirectory() as d:
        results = []
        w = FileWatcher(d, extensions=[".md"])
        w.on("created", lambda e: results.append(e))
        w.scan()
        with open(os.path.join(d, "cb.md"), "w") as f:
            f.write("callback test")
        w.scan()
        assert len(results) == 1


def test_tracked_files():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "a.md"), "w") as f:
            f.write("a")
        with open(os.path.join(d, "b.md"), "w") as f:
            f.write("b")
        w = FileWatcher(d, extensions=[".md"])
        w.scan()
        assert len(w.get_tracked_files()) == 2


def test_file_stats():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "a.md"), "w") as f:
            f.write("a")
        with open(os.path.join(d, "b.txt"), "w") as f:
            f.write("b")
        w = FileWatcher(d, extensions=[".md", ".txt"])
        w.scan()
        stats = w.get_file_stats()
        assert stats[".md"] == 1
        assert stats[".txt"] == 1


def test_ignores_wrong_extension():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "ignore.py"), "w") as f:
            f.write("not tracked")
        w = FileWatcher(d, extensions=[".md"])
        w.scan()
        assert len(w.get_tracked_files()) == 0
