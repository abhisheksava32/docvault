import os
import sys
from datetime import datetime
from docvault.storage.database import VaultDB
from docvault.search.indexer import SearchIndex
from docvault.core.config import VaultConfig


class HealthChecker:
    def __init__(self, config: VaultConfig):
        self.config = config
        self.checks = []

    def check_database(self):
        result = {"name": "database", "status": "ok", "details": {}}
        try:
            db = VaultDB(self.config.db_path)
            stats = db.get_stats()
            result["details"] = {
                "path": self.config.db_path,
                "exists": os.path.exists(self.config.db_path),
                "size_bytes": os.path.getsize(self.config.db_path) if os.path.exists(self.config.db_path) else 0,
                "doc_count": stats.get("total_docs", 0),
            }
        except Exception as e:
            result["status"] = "error"
            result["details"]["error"] = str(e)
        self.checks.append(result)
        return result

    def check_search_index(self):
        result = {"name": "search_index", "status": "ok", "details": {}}
        try:
            idx = SearchIndex(self.config.index_path)
            stats = idx.get_index_stats()
            result["details"] = {
                "path": self.config.index_path,
                "exists": os.path.exists(self.config.index_path),
                "indexed_docs": stats.get("doc_count", 0),
            }
        except Exception as e:
            result["status"] = "error"
            result["details"]["error"] = str(e)
        self.checks.append(result)
        return result

    def check_disk_space(self):
        result = {"name": "disk_space", "status": "ok", "details": {}}
        try:
            stat = os.statvfs(self.config.vault_path)
            free_bytes = stat.f_bavail * stat.f_frsize
            total_bytes = stat.f_blocks * stat.f_frsize
            used_pct = round((1 - free_bytes / total_bytes) * 100, 1)
            result["details"] = {
                "free_mb": round(free_bytes / 1024 / 1024, 1),
                "total_mb": round(total_bytes / 1024 / 1024, 1),
                "used_percent": used_pct,
            }
            if used_pct > 95:
                result["status"] = "critical"
            elif used_pct > 85:
                result["status"] = "warning"
        except Exception as e:
            result["status"] = "unknown"
            result["details"]["error"] = str(e)
        self.checks.append(result)
        return result

    def check_python_version(self):
        v = sys.version_info
        result = {
            "name": "python",
            "status": "ok" if v >= (3, 10) else "warning",
            "details": {"version": f"{v.major}.{v.minor}.{v.micro}"},
        }
        self.checks.append(result)
        return result

    def check_config(self):
        result = {"name": "config", "status": "ok", "details": {}}
        issues = []
        if not self.config.vault_path:
            issues.append("vault_path not set")
        if not os.path.isdir(self.config.vault_path):
            issues.append(f"vault_path does not exist: {self.config.vault_path}")
        if issues:
            result["status"] = "warning"
            result["details"]["issues"] = issues
        result["details"]["vault_path"] = self.config.vault_path
        self.checks.append(result)
        return result

    def run_all(self):
        self.checks = []
        self.check_database()
        self.check_search_index()
        self.check_disk_space()
        self.check_python_version()
        self.check_config()

        overall = "ok"
        for check in self.checks:
            if check["status"] == "critical":
                overall = "critical"
                break
            if check["status"] == "error":
                overall = "error"
            elif check["status"] == "warning" and overall == "ok":
                overall = "warning"

        return {
            "status": overall,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": self.checks,
        }
