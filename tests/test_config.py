import os
import tempfile
import yaml
from docvault.core.config import load_config, save_config, VaultConfig


def test_default_config():
    config = VaultConfig()
    assert config.db_name == "vault.db"
    assert config.max_versions == 50
    assert config.auto_save is True


def test_load_no_file():
    config = load_config("/nonexistent/path.yaml")
    assert config.db_name == "vault.db"


def test_load_from_file():
    data = {"db_name": "custom.db", "max_versions": 10, "default_author": "tester"}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(data, f)
        path = f.name
    try:
        config = load_config(path)
        assert config.db_name == "custom.db"
        assert config.max_versions == 10
        assert config.default_author == "tester"
    finally:
        os.remove(path)


def test_save_config():
    config = VaultConfig()
    config.default_author = "test_user"
    config.max_versions = 25
    with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
        path = f.name
    try:
        save_config(config, path)
        loaded = load_config(path)
        assert loaded.default_author == "test_user"
        assert loaded.max_versions == 25
    finally:
        os.remove(path)


def test_env_override(monkeypatch):
    monkeypatch.setenv("DOCVAULT_AUTHOR", "env_user")
    config = load_config("/nonexistent.yaml")
    assert config.default_author == "env_user"


def test_db_path():
    config = VaultConfig(vault_path="/tmp/test")
    assert config.db_path == "/tmp/test/vault.db"


def test_index_path():
    config = VaultConfig(vault_path="/tmp/test")
    assert ".vault_index" in config.index_path
