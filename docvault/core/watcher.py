import os
import time
import hashlib
from datetime import datetime
from pathlib import Path
from collections import defaultdict


class FileWatcher:
    def __init__(self, watch_dir, extensions=None):
        self.watch_dir = Path(watch_dir)
        self.extensions = extensions or [".md", ".txt", ".rst"]
        self._file_hashes = {}
        self._callbacks = defaultdict(list)

    def on(self, event_type, callback):
        self._callbacks[event_type].append(callback)

    def _hash_file(self, path):
        try:
            with open(path, "rb") as f:
                return hashlib.md5(f.read()).hexdigest()
        except (IOError, OSError):
            return None

    def scan(self):
        current_files = {}
        for ext in self.extensions:
            for path in self.watch_dir.rglob(f"*{ext}"):
                rel = str(path.relative_to(self.watch_dir))
                current_files[rel] = self._hash_file(path)

        created = set(current_files.keys()) - set(self._file_hashes.keys())
        deleted = set(self._file_hashes.keys()) - set(current_files.keys())
        modified = set()
        for path in set(current_files.keys()) & set(self._file_hashes.keys()):
            if current_files[path] != self._file_hashes[path]:
                modified.add(path)

        events = []
        for path in created:
            events.append({"type": "created", "path": path, "time": datetime.utcnow()})
        for path in modified:
            events.append({"type": "modified", "path": path, "time": datetime.utcnow()})
        for path in deleted:
            events.append({"type": "deleted", "path": path, "time": datetime.utcnow()})

        self._file_hashes = current_files

        for event in events:
            for cb in self._callbacks.get(event["type"], []):
                try:
                    cb(event)
                except Exception:
                    pass
            for cb in self._callbacks.get("all", []):
                try:
                    cb(event)
                except Exception:
                    pass

        return events

    def watch(self, interval=2, max_iterations=None):
        self.scan()
        iterations = 0
        while True:
            time.sleep(interval)
            events = self.scan()
            if events:
                for cb in self._callbacks.get("batch", []):
                    try:
                        cb(events)
                    except Exception:
                        pass
            iterations += 1
            if max_iterations and iterations >= max_iterations:
                break

    def get_tracked_files(self):
        return list(self._file_hashes.keys())

    def get_file_stats(self):
        stats = defaultdict(int)
        for path in self._file_hashes:
            ext = Path(path).suffix
            stats[ext] += 1
        return dict(stats)
