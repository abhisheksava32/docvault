import click
import sys
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from docvault.core.config import load_config
from docvault.core.service import VaultService
from docvault.core.models import DocType, DocStatus

console = Console()


def get_service():
    config = load_config()
    return VaultService(config)


@click.group()
@click.version_option(version="1.2.0")
def cli():
    """DocVault - personal knowledge base manager"""
    pass


@cli.command()
@click.argument("title")
@click.option("--type", "doc_type", default="note", type=click.Choice(["note", "article", "snippet", "reference", "journal", "todo"]))
@click.option("--tags", "-t", default="", help="Comma-separated tags")
@click.option("--folder", "-f", default="", help="Target folder")
@click.option("--content", "-c", default="", help="Document content")
def new(title, doc_type, tags, folder, content):
    """create a new document"""
    svc = get_service()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    doc = svc.create_doc(title=title, content=content, doc_type=doc_type, tags=tag_list, folder=folder)
    console.print(f"[green]Created:[/green] {doc.title} (id: {doc.id})")


@cli.command("list")
@click.option("--folder", "-f", default=None)
@click.option("--tag", "-t", default=None)
@click.option("--type", "doc_type", default=None)
@click.option("--status", "-s", default=None)
@click.option("--limit", "-n", default=20)
@click.option("--sort", default="updated_at", type=click.Choice(["updated_at", "created_at", "title", "word_count"]))
def list_docs(folder, tag, doc_type, status, limit, sort):
    """list documents"""
    svc = get_service()
    docs = svc.list_docs(folder=folder, tag=tag, doc_type=doc_type, status=status, sort_by=sort, limit=limit)

    if not docs:
        console.print("[dim]No documents found[/dim]")
        return

    table = Table(title=f"Documents ({len(docs)})")
    table.add_column("ID", style="dim", width=12)
    table.add_column("Title", style="bold", max_width=40)
    table.add_column("Type", width=10)
    table.add_column("Tags", max_width=20)
    table.add_column("Words", justify="right", width=6)
    table.add_column("Updated", width=12)

    for doc in docs:
        tags_str = ", ".join(doc.tags[:3])
        if len(doc.tags) > 3:
            tags_str += f" +{len(doc.tags) - 3}"
        table.add_row(
            doc.id, doc.title, doc.doc_type.value,
            tags_str, str(doc.word_count),
            doc.updated_at.strftime("%Y-%m-%d"),
        )
    console.print(table)


@cli.command()
@click.argument("doc_id")
def show(doc_id):
    """show document content"""
    svc = get_service()
    doc = svc.get_doc(doc_id)
    if not doc:
        console.print(f"[red]Document {doc_id} not found[/red]")
        sys.exit(1)

    meta = f"Type: {doc.doc_type.value} | Status: {doc.status.value} | Words: {doc.word_count}"
    if doc.tags:
        meta += f" | Tags: {', '.join(doc.tags)}"
    console.print(Panel(doc.content or "[dim]empty[/dim]", title=doc.title, subtitle=meta))


@cli.command()
@click.argument("query")
@click.option("--limit", "-n", default=10)
def search(query, limit):
    """search documents"""
    svc = get_service()
    results = svc.search_docs(query, limit=limit)

    if not results:
        console.print("[dim]No results[/dim]")
        return

    for i, r in enumerate(results, 1):
        score = f"[dim](score: {r.score:.2f})[/dim]"
        console.print(f"  {i}. [bold]{r.doc.title}[/bold] {score} [dim]{r.doc.id}[/dim]")
        if r.highlights:
            console.print(f"     {r.highlights[0][:120]}")


@cli.command()
@click.argument("doc_id")
@click.option("--title", default=None)
@click.option("--content", "-c", default=None)
@click.option("--tags", "-t", default=None)
@click.option("--status", "-s", default=None)
@click.option("--pin/--unpin", default=None)
def edit(doc_id, title, content, tags, status, pin):
    """update a document"""
    svc = get_service()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    doc = svc.update_doc(doc_id, title=title, content=content, tags=tag_list, status=status, pinned=pin)
    if doc:
        console.print(f"[green]Updated:[/green] {doc.title}")
    else:
        console.print(f"[red]Document {doc_id} not found[/red]")


@cli.command()
@click.argument("doc_id")
@click.confirmation_option(prompt="Are you sure?")
def rm(doc_id):
    """delete a document"""
    svc = get_service()
    if svc.delete_doc(doc_id):
        console.print(f"[green]Deleted {doc_id}[/green]")
    else:
        console.print(f"[red]Not found: {doc_id}[/red]")


@cli.command()
@click.argument("doc_id")
def history(doc_id):
    """show version history"""
    svc = get_service()
    versions = svc.get_versions(doc_id)
    if not versions:
        console.print("[dim]No version history[/dim]")
        return
    for v in versions:
        console.print(f"  v{v.version} [{v.created_at.strftime('%Y-%m-%d %H:%M')}] hash:{v.content_hash}")


@cli.command()
def stats():
    """vault statistics"""
    svc = get_service()
    s = svc.get_stats()
    console.print(Panel.fit(
        f"Documents: {s['total_docs']} (published: {s['published']}, drafts: {s['drafts']})\n"
        f"Total words: {s['total_words']:,}\n"
        f"Tags: {s['total_tags']} | Folders: {s['total_folders']}\n"
        f"Versions: {s['total_versions']} | Links: {s['total_links']}",
        title="Vault Stats",
    ))


@cli.command()
def tags():
    """list all tags"""
    svc = get_service()
    tag_cloud = svc.get_tag_cloud()
    if not tag_cloud:
        console.print("[dim]No tags[/dim]")
        return
    for t in tag_cloud:
        console.print(f"  {t['name']} ({t['count']})")


@cli.command()
@click.argument("format", type=click.Choice(["json", "csv", "markdown", "html", "zip"]))
@click.option("--output", "-o", default=None, help="Output path")
@click.option("--folder", "-f", default=None)
@click.option("--tag", "-t", default=None)
def export(format, output, folder, tag):
    """export documents"""
    from docvault.export.exporter import VaultExporter
    svc = get_service()
    docs = svc.list_docs(folder=folder, tag=tag, limit=10000)
    exporter = VaultExporter()

    if format == "json":
        result = exporter.to_json(docs)
        if output:
            with open(output, "w") as f:
                f.write(result)
        else:
            click.echo(result)
    elif format == "csv":
        result = exporter.to_csv(docs)
        if output:
            with open(output, "w") as f:
                f.write(result)
        else:
            click.echo(result)
    elif format == "markdown":
        out_dir = output or "exported_docs"
        exporter.to_markdown_files(docs, out_dir)
        console.print(f"[green]Exported {len(docs)} docs to {out_dir}/[/green]")
    elif format == "html":
        out_dir = output or "exported_html"
        exporter.to_html_files(docs, out_dir)
        console.print(f"[green]Exported {len(docs)} docs to {out_dir}/[/green]")
    elif format == "zip":
        zip_path = output or "vault_export.zip"
        exporter.to_zip(docs, zip_path, include_html=True)
        console.print(f"[green]Exported {len(docs)} docs to {zip_path}[/green]")


@cli.command("import")
@click.argument("source")
@click.option("--format", "fmt", default="auto", type=click.Choice(["auto", "json", "csv", "markdown"]))
def import_docs(source, fmt):
    """import documents from file or directory"""
    from docvault.export.exporter import VaultImporter
    svc = get_service()
    importer = VaultImporter()
    import os

    if fmt == "auto":
        if os.path.isdir(source):
            fmt = "markdown"
        elif source.endswith(".json"):
            fmt = "json"
        elif source.endswith(".csv"):
            fmt = "csv"
        else:
            fmt = "markdown"

    if fmt == "json":
        with open(source) as f:
            docs = importer.from_json(f.read())
    elif fmt == "csv":
        with open(source) as f:
            docs = importer.from_csv(f.read())
    elif fmt == "markdown":
        if os.path.isdir(source):
            docs = importer.from_directory(source)
        else:
            docs = [importer.from_markdown_file(source)]
    else:
        docs = []

    for doc in docs:
        svc.create_doc(title=doc.title, content=doc.content, doc_type=doc.doc_type.value, tags=doc.tags, folder=doc.folder)

    console.print(f"[green]Imported {len(docs)} document(s)[/green]")


if __name__ == "__main__":
    cli()
