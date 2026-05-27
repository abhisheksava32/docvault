import click
from rich.console import Console
from docvault.core.config import load_config, save_config
from docvault.core.service import VaultService
from docvault.core.health import HealthChecker
from docvault.storage.migrations import MigrationManager

console = Console()


@click.group()
def admin():
    """admin and maintenance commands"""
    pass


@admin.command()
def health():
    """run health checks"""
    config = load_config()
    hc = HealthChecker(config)
    result = hc.run_all()

    status_colors = {"ok": "green", "warning": "yellow", "error": "red", "critical": "bold red"}
    color = status_colors.get(result["status"], "white")
    console.print(f"\nOverall: [{color}]{result['status'].upper()}[/{color}]\n")

    for check in result["checks"]:
        color = status_colors.get(check["status"], "white")
        console.print(f"  [{color}]{check['status']:>8}[/{color}]  {check['name']}")
        for key, val in check.get("details", {}).items():
            if key != "error":
                console.print(f"{'':>12}  {key}: {val}")


@admin.command()
def migrate():
    """run database migrations"""
    config = load_config()
    svc = VaultService(config)
    mm = MigrationManager(svc.db)
    result = mm.migrate()
    if "error" in result:
        console.print(f"[red]Migration error: {result['error']}[/red]")
    else:
        console.print(f"[green]Applied {result['applied']} migration(s)[/green]")


@admin.command("migration-status")
def migration_status():
    """show migration status"""
    config = load_config()
    svc = VaultService(config)
    mm = MigrationManager(svc.db)
    status = mm.get_status()

    console.print(f"\nCurrent version: {status['current_version']}")
    console.print(f"Latest version: {status['latest_version']}")
    console.print(f"Up to date: {'yes' if status['up_to_date'] else 'no'}")

    if status["pending"]:
        console.print("\nPending migrations:")
        for m in status["pending"]:
            console.print(f"  v{m['version']}: {m['name']}")


@admin.command()
def reindex():
    """rebuild the search index"""
    config = load_config()
    svc = VaultService(config)
    docs = svc.list_docs(limit=100000)
    svc.search.reindex_all(docs)
    console.print(f"[green]Reindexed {len(docs)} documents[/green]")


@admin.command()
def init():
    """initialize a new vault"""
    import os
    config = load_config()
    os.makedirs(config.vault_path, exist_ok=True)
    os.makedirs(config.index_path, exist_ok=True)
    svc = VaultService(config)
    console.print(f"[green]Vault initialized at {config.vault_path}[/green]")


@admin.command("set-config")
@click.argument("key")
@click.argument("value")
def set_config(key, value):
    """set a config value"""
    config = load_config()
    if not hasattr(config, key):
        console.print(f"[red]Unknown config key: {key}[/red]")
        return
    current = getattr(config, key)
    if isinstance(current, bool):
        value = value.lower() in ("true", "1", "yes")
    elif isinstance(current, int):
        value = int(value)
    setattr(config, key, value)
    save_config(config, "docvault.yaml")
    console.print(f"[green]Set {key} = {value}[/green]")
