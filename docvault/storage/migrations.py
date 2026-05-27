import json
import os
import logging
from datetime import datetime
from sqlalchemy import text
from docvault.storage.database import VaultDB

logger = logging.getLogger(__name__)

MIGRATIONS = [
    {
        "version": 1,
        "name": "initial_schema",
        "description": "Create base tables",
        "sql": [],
    },
    {
        "version": 2,
        "name": "add_content_hash_index",
        "description": "Index on content_hash for deduplication",
        "sql": [
            "CREATE INDEX IF NOT EXISTS ix_doc_content_hash ON documents (content_hash)",
        ],
    },
    {
        "version": 3,
        "name": "add_reading_time",
        "description": "Add reading_time column",
        "sql": [
            "ALTER TABLE documents ADD COLUMN reading_time_min INTEGER DEFAULT 0",
        ],
    },
    {
        "version": 4,
        "name": "add_version_index",
        "description": "Composite index on versions for faster lookup",
        "sql": [
            "CREATE INDEX IF NOT EXISTS ix_version_doc_ver ON versions (doc_id, version)",
        ],
    },
]


class MigrationManager:
    def __init__(self, db: VaultDB):
        self.db = db
        self._ensure_migration_table()

    def _ensure_migration_table(self):
        session = self.db.Session()
        try:
            session.execute(text("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at TEXT NOT NULL
                )
            """))
            session.commit()
        finally:
            session.close()

    def get_current_version(self):
        session = self.db.Session()
        try:
            result = session.execute(text("SELECT MAX(version) FROM schema_migrations"))
            row = result.fetchone()
            return row[0] or 0
        except Exception:
            return 0
        finally:
            session.close()

    def get_applied(self):
        session = self.db.Session()
        try:
            result = session.execute(text(
                "SELECT version, name, applied_at FROM schema_migrations ORDER BY version"
            ))
            return [{"version": r[0], "name": r[1], "applied_at": r[2]} for r in result]
        except Exception:
            return []
        finally:
            session.close()

    def get_pending(self):
        current = self.get_current_version()
        return [m for m in MIGRATIONS if m["version"] > current]

    def apply_migration(self, migration):
        session = self.db.Session()
        try:
            for sql_stmt in migration.get("sql", []):
                try:
                    session.execute(text(sql_stmt))
                except Exception as e:
                    logger.warning(f"Migration SQL warning: {e}")

            session.execute(text(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (:v, :n, :a)"
            ), {"v": migration["version"], "n": migration["name"], "a": datetime.utcnow().isoformat()})
            session.commit()
            logger.info(f"Applied migration v{migration['version']}: {migration['name']}")
            return True
        except Exception as e:
            session.rollback()
            logger.error(f"Migration failed: {e}")
            return False
        finally:
            session.close()

    def migrate(self):
        pending = self.get_pending()
        if not pending:
            return {"applied": 0, "message": "Already up to date"}

        applied = 0
        for migration in pending:
            if self.apply_migration(migration):
                applied += 1
            else:
                return {"applied": applied, "error": f"Failed at v{migration['version']}"}

        return {"applied": applied, "current_version": self.get_current_version()}

    def get_status(self):
        return {
            "current_version": self.get_current_version(),
            "latest_version": max(m["version"] for m in MIGRATIONS) if MIGRATIONS else 0,
            "applied": self.get_applied(),
            "pending": [{"version": m["version"], "name": m["name"]} for m in self.get_pending()],
            "up_to_date": len(self.get_pending()) == 0,
        }
