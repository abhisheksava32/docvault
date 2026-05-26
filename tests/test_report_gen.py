from docvault.export.report_gen import ReportGenerator
from docvault.core.models import Document, DocType, DocStatus
from datetime import datetime, timedelta


def _sample_docs():
    now = datetime.utcnow()
    return [
        Document(title="Doc A", content="word " * 100, doc_type=DocType.ARTICLE,
                 status=DocStatus.PUBLISHED, tags=["python", "api"],
                 created_at=now - timedelta(days=10)),
        Document(title="Doc B", content="word " * 50, doc_type=DocType.NOTE,
                 status=DocStatus.DRAFT, tags=["python", "testing"],
                 created_at=now - timedelta(days=5)),
        Document(title="Doc C", content="word " * 200, doc_type=DocType.ARTICLE,
                 status=DocStatus.PUBLISHED, tags=["api", "design"],
                 created_at=now - timedelta(days=2)),
        Document(title="Doc D", content="short", doc_type=DocType.SNIPPET,
                 status=DocStatus.DRAFT, tags=[],
                 created_at=now),
    ]


def test_overview_report():
    rg = ReportGenerator(_sample_docs())
    report = rg.overview_report()
    assert report["total_documents"] == 4
    assert report["total_words"] > 0
    assert "by_type" in report


def test_overview_empty():
    rg = ReportGenerator([])
    report = rg.overview_report()
    assert report["empty"]


def test_velocity_report():
    rg = ReportGenerator(_sample_docs())
    report = rg.writing_velocity_report(days=30)
    assert report["active_days"] >= 1
    assert report["total_words_written"] > 0


def test_quality_report():
    rg = ReportGenerator(_sample_docs())
    report = rg.content_quality_report()
    assert "avg_quality_score" in report
    assert len(report["top_docs"]) <= 10


def test_tag_analysis():
    rg = ReportGenerator(_sample_docs())
    report = rg.tag_analysis_report()
    assert report["total_unique_tags"] >= 3
    assert report["untagged_count"] == 1


def test_full_report():
    rg = ReportGenerator(_sample_docs())
    report = rg.full_report()
    assert "overview" in report
    assert "velocity" in report
    assert "quality" in report
    assert "tags" in report


def test_to_markdown():
    rg = ReportGenerator(_sample_docs())
    md = rg.to_markdown()
    assert "# Vault Report" in md
    assert "Total documents" in md
