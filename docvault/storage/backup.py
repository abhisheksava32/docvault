import os
import shutil
import json
import glob
from datetime import datetime
from docvault.storage.database import VaultDB
from docvault.export.exporter import VaultExporter


class BackupManager:
    def __init__(self, db: VaultDB, backup_dir: str = "backups"):
        self.db = db
        self.backup_dir = backup_dir

    def create_backup(self, label: str = "") -> str:
        os.makedirs(self.backup_dir, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        name = f"backup_{timestamp}"
        if label:
            name += f"_{label}"

        backup_path = os.path.join(self.backup_dir, name)
        os.makedirs(backup_path)

        docs = self.db.list_docs(limit=100000)
        exporter = VaultExporter()

        with open(os.path.join(backup_path, "documents.json"), "w") as f:
            f.write(exporter.to_json(docs))

        stats = self.db.get_stats()
        meta = {
            "created_at": datetime.utcnow().isoformat(),
            "label": label,
            "doc_count": stats["total_docs"],
            "total_words": stats["total_words"],
            "version": "1.2.0",
        }
        with open(os.path.join(backup_path, "meta.json"), "w") as f:
            json.dump(meta, f, indent=2)

        return backup_path

    def list_backups(self) -> list[dict]:
        if not os.path.exists(self.backup_dir):
            return []

        backups = []
        for name in sorted(os.listdir(self.backup_dir), reverse=True):
            path = os.path.join(self.backup_dir, name)
            if not os.path.isdir(path):
                continue
            meta_file = os.path.join(path, "meta.json")
            if os.path.exists(meta_file):
                with open(meta_file) as f:
                    meta = json.load(f)
                backups.append({**meta, "name": name, "path": path})
            else:
                backups.append({"name": name, "path": path})
        return backups

    def restore_backup(self, backup_name: str) -> int:
        from docvault.export.exporter import VaultImporter

        path = os.path.join(self.backup_dir, backup_name)
        docs_file = os.path.join(path, "documents.json")

        if not os.path.exists(docs_file):
            raise FileNotFoundError(f"Backup not found: {backup_name}")

        with open(docs_file) as f:
            content = f.read()

        importer = VaultImporter()
        docs = importer.from_json(content)

        for doc in docs:
            self.db.save_doc(doc)

        return len(docs)

    def delete_backup(self, backup_name: str) -> bool:
        path = os.path.join(self.backup_dir, backup_name)
        if os.path.exists(path):
            shutil.rmtree(path)
            return True
        return False

    def cleanup_old(self, keep: int = 5) -> int:
        backups = self.list_backups()
        if len(backups) <= keep:
            return 0
        to_delete = backups[keep:]
        count = 0
        for backup in to_delete:
            if self.delete_backup(backup["name"]):
                count += 1
        return count
