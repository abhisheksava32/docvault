import click
from rich.console import Console
from rich.table import Table
from docvault.core.config import load_config
from docvault.core.service import VaultService
from docvault.storage.backup import BackupManager

console = Console()


@click.group()
def backup():
    """backup management commands"""
    pass


@backup.command("create")
@click.option("--label", "-l", default="", help="Backup label")
def create(label):
    """create a new backup"""
    config = load_config()
    svc = VaultService(config)
    bm = BackupManager(svc.db, config.backup_dir)
    path = bm.create_backup(label)
    console.print(f"[green]Backup created:[/green] {path}")


@backup.command("list")
def list_backups():
    """list available backups"""
    config = load_config()
    svc = VaultService(config)
    bm = BackupManager(svc.db, config.backup_dir)
    backups = bm.list_backups()

    if not backups:
        console.print("[dim]No backups found[/dim]")
        return

    table = Table(title="Backups")
    table.add_column("Name")
    table.add_column("Label")
    table.add_column("Docs")
    table.add_column("Date")

    for b in backups:
        table.add_row(
            b.get("name", ""),
            b.get("label", ""),
            str(b.get("doc_count", "?")),
            b.get("created_at", "")[:19],
        )
    console.print(table)


@backup.command("restore")
@click.argument("name")
@click.confirmation_option(prompt="This will merge backup data. Continue?")
def restore(name):
    """restore from a backup"""
    config = load_config()
    svc = VaultService(config)
    bm = BackupManager(svc.db, config.backup_dir)
    count = bm.restore_backup(name)
    console.print(f"[green]Restored {count} documents[/green]")


@backup.command("cleanup")
@click.option("--keep", "-k", default=5, help="Number of backups to keep")
def cleanup(keep):
    """remove old backups"""
    config = load_config()
    svc = VaultService(config)
    bm = BackupManager(svc.db, config.backup_dir)
    deleted = bm.cleanup_old(keep=keep)
    console.print(f"[green]Removed {deleted} old backup(s)[/green]")
