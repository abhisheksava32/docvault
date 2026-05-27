import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from docvault.core.config import load_config
from docvault.core.service import VaultService
from docvault.core.analytics import VaultAnalytics
from docvault.export.report_gen import ReportGenerator

console = Console()


@click.group()
def analytics():
    """vault analytics and reports"""
    pass


@analytics.command()
def writing():
    """show writing statistics"""
    config = load_config()
    svc = VaultService(config)
    va = VaultAnalytics(svc.db)
    stats = va.writing_stats()

    console.print(Panel.fit(
        f"Total docs: {stats['total_docs']}\n"
        f"Total words: {stats['total_words']:,}\n"
        f"Avg words/doc: {stats['avg_words_per_doc']}\n"
        f"Longest: {stats.get('longest_doc', {}).get('title', 'N/A')} ({stats.get('longest_doc', {}).get('words', 0)} words)",
        title="Writing Stats",
    ))


@analytics.command()
def activity():
    """show recent activity"""
    config = load_config()
    svc = VaultService(config)
    va = VaultAnalytics(svc.db)
    timeline = va.activity_timeline(days=14)

    table = Table(title="Activity (last 14 days)")
    table.add_column("Date")
    table.add_column("Created", justify="right")
    table.add_column("Updated", justify="right")
    table.add_column("Words", justify="right")

    for day in timeline:
        if day["created"] > 0 or day["updated"] > 0:
            table.add_row(
                day["date"], str(day["created"]),
                str(day["updated"]), str(day["words_added"]),
            )
    console.print(table)


@analytics.command()
@click.option("--format", "fmt", default="text", type=click.Choice(["text", "json", "markdown"]))
@click.option("--output", "-o", default=None)
def report(fmt, output):
    """generate full vault report"""
    config = load_config()
    svc = VaultService(config)
    docs = svc.list_docs(limit=10000)
    rg = ReportGenerator(docs)

    if fmt == "markdown":
        content = rg.to_markdown()
    elif fmt == "json":
        import json
        content = json.dumps(rg.full_report(), indent=2, default=str)
    else:
        content = rg.to_markdown()

    if output:
        with open(output, "w") as f:
            f.write(content)
        console.print(f"[green]Report saved to {output}[/green]")
    else:
        console.print(content)


@analytics.command()
def quality():
    """show content quality scores"""
    config = load_config()
    svc = VaultService(config)
    docs = svc.list_docs(limit=100)
    rg = ReportGenerator(docs)
    qual = rg.content_quality_report()

    console.print(f"\nAvg quality: {qual['avg_quality_score']}/100")
    console.print(f"High: {qual['high_quality']} | Medium: {qual['medium_quality']} | Low: {qual['low_quality']}\n")

    table = Table(title="Top Documents by Quality")
    table.add_column("Title", max_width=40)
    table.add_column("Score", justify="right")
    table.add_column("Words", justify="right")
    table.add_column("Factors")

    for doc in qual["top_docs"][:10]:
        table.add_row(
            doc["title"][:38], str(doc["score"]),
            str(doc["word_count"]), ", ".join(doc["factors"][:3]),
        )
    console.print(table)
