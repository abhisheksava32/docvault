import os
import yaml
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class VaultConfig:
    vault_path: str = "."
    db_name: str = "vault.db"
    index_dir: str = ".vault_index"
    default_author: str = ""
    default_doc_type: str = "note"
    auto_save: bool = True
    max_versions: int = 50
    search_results_limit: int = 20
    date_format: str = "%Y-%m-%d %H:%M"
    editor: str = ""
    template_dir: str = "templates"
    export_dir: str = "exports"
    backup_dir: str = "backups"
    plugins_dir: str = "plugins"
    enable_git_sync: bool = False
    enable_watcher: bool = False

    @property
    def db_path(self) -> str:
        return os.path.join(self.vault_path, self.db_name)

    @property
    def index_path(self) -> str:
        return os.path.join(self.vault_path, self.index_dir)

    @property
    def templates_path(self) -> str:
        return os.path.join(self.vault_path, self.template_dir)


def load_config(config_path: str = None) -> VaultConfig:
    config = VaultConfig()

    search_paths = [
        config_path,
        "docvault.yaml",
        "docvault.yml",
        os.path.expanduser("~/.docvault.yaml"),
        os.path.expanduser("~/.config/docvault/config.yaml"),
    ]

    for path in search_paths:
        if path and os.path.exists(path):
            with open(path) as f:
                data = yaml.safe_load(f) or {}
            for key, val in data.items():
                if hasattr(config, key):
                    setattr(config, key, val)
            break

    env_map = {
        "DOCVAULT_PATH": "vault_path",
        "DOCVAULT_DB": "db_name",
        "DOCVAULT_AUTHOR": "default_author",
        "DOCVAULT_EDITOR": "editor",
    }
    for env_key, attr in env_map.items():
        val = os.getenv(env_key)
        if val:
            setattr(config, attr, val)

    return config


def save_config(config: VaultConfig, path: str):
    data = {}
    for key in config.__dataclass_fields__:
        val = getattr(config, key)
        if val != getattr(VaultConfig(), key):
            data[key] = val
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)
