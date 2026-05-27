import os
import json
import shutil
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from docvault.core.models import Document, DocType
from docvault.core.config import VaultConfig


class Workspace:
    def __init__(self, config: VaultConfig):
        self.config = config
        self.root = Path(config.vault_path)

    def ensure_dirs(self):
        dirs = [
            self.root,
            self.root / self.config.template_dir,
            self.root / self.config.export_dir,
            self.root / self.config.backup_dir,
            self.root / self.config.index_dir,
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)

    def get_workspace_info(self):
        total_size = 0
        file_count = 0
        type_sizes = defaultdict(int)

        for f in self.root.rglob("*"):
            if f.is_file() and ".git" not in f.parts:
                size = f.stat().st_size
                total_size += size
                file_count += 1
                type_sizes[f.suffix] += size

        db_size = 0
        db_path = Path(self.config.db_path)
        if db_path.exists():
            db_size = db_path.stat().st_size

        return {
            "root": str(self.root),
            "total_files": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "db_size_bytes": db_size,
            "db_size_mb": round(db_size / 1024 / 1024, 2),
            "file_types": {
                ext: {"count": 0, "size_bytes": size}
                for ext, size in sorted(type_sizes.items(), key=lambda x: x[1], reverse=True)
            },
        }

    def find_markdown_files(self, subdir=""):
        search_dir = self.root / subdir if subdir else self.root
        files = []
        for f in sorted(search_dir.rglob("*.md")):
            if ".git" in f.parts or self.config.index_dir in str(f):
                continue
            rel = f.relative_to(self.root)
            stat = f.stat()
            files.append({
                "path": str(rel),
                "name": f.stem,
                "size_bytes": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "lines": sum(1 for _ in open(f)),
            })
        return files

    def read_file(self, rel_path):
        full = self.root / rel_path
        if not full.exists():
            return None
        return full.read_text(encoding="utf-8", errors="replace")

    def write_file(self, rel_path, content):
        full = self.root / rel_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")
        return str(full)

    def delete_file(self, rel_path):
        full = self.root / rel_path
        if full.exists():
            full.unlink()
            return True
        return False

    def list_folders(self):
        folders = set()
        for f in self.root.rglob("*"):
            if f.is_dir() and ".git" not in f.parts and self.config.index_dir not in str(f):
                rel = f.relative_to(self.root)
                if str(rel) != ".":
                    folders.add(str(rel))
        return sorted(folders)

    def create_folder(self, name):
        path = self.root / name
        path.mkdir(parents=True, exist_ok=True)
        return str(path)

    def cleanup_empty_folders(self):
        removed = 0
        for dirpath, dirnames, filenames in os.walk(str(self.root), topdown=False):
            if not dirnames and not filenames:
                rel = os.path.relpath(dirpath, str(self.root))
                if ".git" not in rel and self.config.index_dir not in rel:
                    try:
                        os.rmdir(dirpath)
                        removed += 1
                    except OSError:
                        pass
        return removed

    def get_recent_files(self, limit=10):
        files = []
        for f in self.root.rglob("*"):
            if f.is_file() and ".git" not in f.parts and f.suffix in (".md", ".txt"):
                files.append((f, f.stat().st_mtime))
        files.sort(key=lambda x: x[1], reverse=True)
        return [
            {
                "path": str(f.relative_to(self.root)),
                "modified": datetime.fromtimestamp(mtime).isoformat(),
            }
            for f, mtime in files[:limit]
        ]

    def sync_docs_to_files(self, docs):
        synced = 0
        for doc in docs:
            if not doc.folder:
                folder = "notes"
            else:
                folder = doc.folder

            filename = f"{doc.slug or doc.id}.md"
            rel_path = os.path.join(folder, filename)

            frontmatter = (
                f"---\n"
                f"id: {doc.id}\n"
                f"title: {doc.title}\n"
                f"type: {doc.doc_type.value}\n"
                f"tags: [{', '.join(doc.tags)}]\n"
                f"created: {doc.created_at.isoformat()}\n"
                f"---\n\n"
            )

            self.write_file(rel_path, frontmatter + doc.content)
            synced += 1

        return synced

    def import_files_to_vault(self, service, folder=""):
        from docvault.export.exporter import VaultImporter
        importer = VaultImporter()
        files = self.find_markdown_files(folder)
        imported = 0
        errors = []

        for file_info in files:
            try:
                full_path = str(self.root / file_info["path"])
                doc = importer.from_markdown_file(full_path)
                doc.folder = str(Path(file_info["path"]).parent)
                if doc.folder == ".":
                    doc.folder = ""
                service.create_doc(
                    title=doc.title,
                    content=doc.content,
                    tags=doc.tags,
                    folder=doc.folder,
                )
                imported += 1
            except Exception as e:
                errors.append({"file": file_info["path"], "error": str(e)})

        return {"imported": imported, "errors": errors}

    def calculate_folder_stats(self):
        stats = defaultdict(lambda: {"files": 0, "size": 0, "words": 0})
        for f in self.root.rglob("*.md"):
            if ".git" in f.parts:
                continue
            rel_dir = str(f.parent.relative_to(self.root))
            if rel_dir == ".":
                rel_dir = "root"
            stats[rel_dir]["files"] += 1
            stats[rel_dir]["size"] += f.stat().st_size
            try:
                content = f.read_text(errors="replace")
                stats[rel_dir]["words"] += len(content.split())
            except Exception:
                pass

        return [
            {
                "folder": folder,
                "file_count": data["files"],
                "total_size_bytes": data["size"],
                "total_words": data["words"],
            }
            for folder, data in sorted(stats.items(), key=lambda x: x[1]["files"], reverse=True)
        ]
