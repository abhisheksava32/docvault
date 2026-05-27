import pytest
from docvault.core.health import HealthChecker
from docvault.core.config import VaultConfig


def test_health_check(tmp_dir):
    config = VaultConfig(vault_path=tmp_dir)
    hc = HealthChecker(config)
    result = hc.run_all()
    assert "status" in result
    assert "checks" in result
    assert len(result["checks"]) >= 4


def test_python_version(tmp_dir):
    config = VaultConfig(vault_path=tmp_dir)
    hc = HealthChecker(config)
    result = hc.check_python_version()
    assert result["status"] in ("ok", "warning")
    assert "version" in result["details"]


def test_config_check(tmp_dir):
    config = VaultConfig(vault_path=tmp_dir)
    hc = HealthChecker(config)
    result = hc.check_config()
    assert result["name"] == "config"


def test_disk_space(tmp_dir):
    config = VaultConfig(vault_path=tmp_dir)
    hc = HealthChecker(config)
    result = hc.check_disk_space()
    assert "free_mb" in result["details"] or "error" in result["details"]
