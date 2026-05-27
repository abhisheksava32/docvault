import os
import json
import tempfile
import shutil
import pytest
from datetime import datetime, timedelta
from docvault.core.config import VaultConfig
from docvault.core.service import VaultService
from docvault.core.models import Document, DocType, DocStatus
from docvault.core.analytics import VaultAnalytics
from docvault.core.batch import BatchOperations
from docvault.core.graph import DocGraph
from docvault.core.diff import compute_diff, summarize_changes
from docvault.export.exporter import VaultExporter, VaultImporter
from docvault.export.report_gen import ReportGenerator
from docvault.render.markdown_render import DocRenderer
from docvault.render.extensions import process_all_extensions, extract_metadata_from_content
from docvault.plugins.word_counter import WordCountPlugin
from docvault.plugins.auto_tagger import AutoTaggerPlugin
from docvault.storage.backup import BackupManager
from docvault.utils.text import word_count, extract_keywords, slugify, truncate, strip_markdown
from docvault.utils.dates import time_ago, format_date, date_bucket
from docvault.utils.statistics import mean, median, std_dev, trend_direction, detect_outliers
from docvault.utils.formatting import human_size, human_number, format_progress_bar


@pytest.fixture
def vault():
    d = tempfile.mkdtemp()
    config = VaultConfig(vault_path=d, db_name="int_test.db", index_dir=os.path.join(d, ".idx"))
    svc = VaultService(config)
    yield svc, config, d
    shutil.rmtree(d, ignore_errors=True)


class TestDocumentLifecycle:
    def test_create_edit_publish_archive(self, vault):
        svc, config, d = vault
        doc = svc.create_doc("Lifecycle Test", "initial content", tags=["test"])
        assert doc.status == DocStatus.DRAFT

        svc.update_doc(doc.id, content="updated content with more detail added here")
        versions = svc.get_versions(doc.id)
        assert len(versions) >= 2

        svc.update_doc(doc.id, status="published")
        doc = svc.get_doc(doc.id)
        assert doc.status == DocStatus.PUBLISHED

        svc.update_doc(doc.id, status="archived")
        doc = svc.get_doc(doc.id)
        assert doc.status == DocStatus.ARCHIVED

    def test_create_and_search(self, vault):
        svc, config, d = vault
        svc.create_doc("Python Tutorial", "Learn python programming basics step by step")
        svc.create_doc("JavaScript Guide", "Understanding async await in modern javascript")
        svc.create_doc("Docker Setup", "containerize your python application with docker")

        results = svc.search_docs("python")
        assert len(results) >= 1

        results = svc.search_docs("javascript")
        assert len(results) >= 1

    def test_tag_management(self, vault):
        svc, config, d = vault
        doc = svc.create_doc("Tag Test", "content", tags=["alpha", "beta"])
        assert len(doc.tags) == 2

        svc.update_doc(doc.id, tags=["alpha", "beta", "gamma"])
        doc = svc.get_doc(doc.id)
        assert "gamma" in doc.tags

        svc.update_doc(doc.id, tags=["alpha"])
        doc = svc.get_doc(doc.id)
        assert len(doc.tags) == 1

    def test_folder_organization(self, vault):
        svc, config, d = vault
        svc.create_doc("Project A", "content a", folder="projects")
        svc.create_doc("Project B", "content b", folder="projects")
        svc.create_doc("Random Note", "random content")

        projects = svc.list_docs(folder="projects")
        assert len(projects) == 2

        all_docs = svc.list_docs()
        assert len(all_docs) == 3

    def test_version_restore(self, vault):
        svc, config, d = vault
        doc = svc.create_doc("Version Test", "version 1 content here")
        svc.update_doc(doc.id, content="version 2 with changes applied")
        svc.update_doc(doc.id, content="version 3 more changes now")

        versions = svc.get_versions(doc.id)
        assert len(versions) >= 3

        svc.restore_version(doc.id, 1)
        doc = svc.get_doc(doc.id)
        assert "version 1" in doc.content

    def test_linking(self, vault):
        svc, config, d = vault
        doc1 = svc.create_doc("Source Doc", "This links to target")
        doc2 = svc.create_doc("Target Doc", "This is the target")

        svc.add_link(doc1.id, doc2.id, "see also")
        links = svc.get_links(doc1.id)
        assert len(links["outgoing"]) == 1

        backlinks = svc.get_links(doc2.id)
        assert len(backlinks["incoming"]) == 1


class TestBatchOperations:
    def test_bulk_tag_and_move(self, vault):
        svc, config, d = vault
        docs = [svc.create_doc(f"Batch {i}", f"content {i}") for i in range(5)]
        ids = [d.id for d in docs]

        batch = BatchOperations(svc)
        batch.bulk_tag(ids, tags_to_add=["batch-test"])
        for doc_id in ids:
            doc = svc.get_doc(doc_id)
            assert "batch-test" in doc.tags

        batch.bulk_move(ids[:3], "moved-folder")
        moved = svc.list_docs(folder="moved-folder")
        assert len(moved) == 3

    def test_find_and_merge_duplicates(self, vault):
        svc, config, d = vault
        svc.create_doc("Dup A", "exact same content here")
        svc.create_doc("Dup B", "exact same content here")

        batch = BatchOperations(svc)
        dups = batch.find_duplicates()
        assert len(dups) >= 1

    def test_archive_old(self, vault):
        svc, config, d = vault
        for i in range(3):
            svc.create_doc(f"Old {i}", "old content")

        batch = BatchOperations(svc)
        result = batch.archive_old_drafts(days=0)
        assert result["checked"] >= 3


class TestAnalytics:
    def test_full_analytics(self, vault):
        svc, config, d = vault
        for i in range(10):
            svc.create_doc(
                f"Analytics Doc {i}",
                f"content with various words for analysis test number {i} " * 10,
                tags=[f"tag{i % 3}", "common"],
                doc_type=["note", "article", "snippet"][i % 3],
            )

        va = VaultAnalytics(svc.db)
        stats = va.writing_stats()
        assert stats["total_docs"] == 10
        assert stats["total_words"] > 0

        tags = va.tag_analysis()
        assert tags["total_tags"] > 0
        assert tags["avg_tags_per_doc"] > 0

        content = va.content_analysis(limit=10)
        assert len(content["top_keywords"]) > 0

    def test_report_generation(self, vault):
        svc, config, d = vault
        for i in range(5):
            svc.create_doc(f"Report Doc {i}", "word " * (50 + i * 20), tags=["report"])

        docs = svc.list_docs(limit=100)
        rg = ReportGenerator(docs)
        report = rg.full_report()
        assert "overview" in report
        assert "quality" in report
        assert report["overview"]["total_documents"] == 5


class TestExportImport:
    def test_json_roundtrip(self, vault):
        svc, config, d = vault
        svc.create_doc("Export 1", "content one", tags=["x"])
        svc.create_doc("Export 2", "content two", tags=["y"])

        docs = svc.list_docs()
        exporter = VaultExporter()
        json_str = exporter.to_json(docs)

        importer = VaultImporter()
        imported = importer.from_json(json_str)
        assert len(imported) == 2
        assert imported[0].title in ["Export 1", "Export 2"]

    def test_csv_export(self, vault):
        svc, config, d = vault
        svc.create_doc("CSV Test", "some content", tags=["a", "b"])

        docs = svc.list_docs()
        exporter = VaultExporter()
        csv_str = exporter.to_csv(docs)
        assert "CSV Test" in csv_str

    def test_markdown_export(self, vault):
        svc, config, d = vault
        svc.create_doc("MD Export", "# Hello\n\nWorld")

        docs = svc.list_docs()
        exporter = VaultExporter()
        out_dir = os.path.join(d, "md_export")
        exporter.to_markdown_files(docs, out_dir)
        assert os.path.isdir(out_dir)
        assert len(os.listdir(out_dir)) == 1


class TestBackup:
    def test_backup_and_restore(self, vault):
        svc, config, d = vault
        svc.create_doc("Backup Doc", "important content")

        bm = BackupManager(svc.db, os.path.join(d, "backups"))
        path = bm.create_backup("test")
        assert os.path.exists(path)

        backups = bm.list_backups()
        assert len(backups) == 1

    def test_cleanup_keeps_recent(self, vault):
        svc, config, d = vault
        svc.create_doc("Cleanup Test", "data")

        bm = BackupManager(svc.db, os.path.join(d, "backups"))
        for i in range(5):
            bm.create_backup(f"bak_{i}")

        deleted = bm.cleanup_old(keep=2)
        assert deleted == 3
        assert len(bm.list_backups()) == 2


class TestRendering:
    def test_markdown_to_html(self):
        renderer = DocRenderer()
        html = renderer.render_html("# Title\n\n**bold** text", "Test Page")
        assert "<html>" in html
        assert "Title" in html
        assert "bold" in html

    def test_extract_elements(self):
        renderer = DocRenderer()
        content = "# H1\n\n[link](url)\n\n```python\ncode\n```\n\n- list item"
        counts = renderer.count_elements(content)
        assert counts["headings"] >= 1
        assert counts["links"] >= 1
        assert counts["code_blocks"] >= 1

    def test_extensions(self):
        content = "See [[other doc]] and #tag and ==highlight=="
        result = process_all_extensions(content)
        assert "tag" in result
        assert "mark" in result


class TestGraph:
    def test_link_graph(self, vault):
        svc, config, d = vault
        docs = [svc.create_doc(f"Node {i}", f"content {i}") for i in range(4)]
        svc.add_link(docs[0].id, docs[1].id)
        svc.add_link(docs[0].id, docs[2].id)
        svc.add_link(docs[1].id, docs[3].id)

        graph = DocGraph()
        for doc in docs:
            graph.add_node(doc.id)
        for doc in docs:
            for link in svc.db.get_links_from(doc.id):
                graph.add_edge(link.source_id, link.target_id)

        stats = graph.get_stats()
        assert stats["nodes"] == 4
        assert stats["edges"] == 3

        hubs = graph.get_hub_nodes(1)
        assert hubs[0][0] == docs[0].id


class TestPlugins:
    def test_word_counter_tracking(self, vault):
        svc, config, d = vault
        wc = WordCountPlugin()
        doc = svc.create_doc("Plugin Test", "one two three four five")
        wc.on_doc_create(doc)

        stats = wc.get_stats()
        assert stats["total_words_added"] == 5
        assert stats["tracked_docs"] == 1

    def test_auto_tagger_suggestions(self):
        tagger = AutoTaggerPlugin()
        content = "import os\nimport sys\ndef main():\n    print('hello python world')"
        tags = tagger.suggest_tags(content)
        assert "python" in tags


class TestUtilities:
    def test_text_functions(self):
        assert word_count("hello world") == 2
        assert slugify("Hello World!") == "hello-world"
        assert truncate("word " * 100, 50).endswith("...")
        assert "bold" in strip_markdown("**bold**")

    def test_keyword_extraction(self):
        text = "python testing is important for python development and testing quality"
        kw = extract_keywords(text, top_n=3)
        assert any("python" in k[0] for k in kw)

    def test_date_functions(self):
        now = datetime.utcnow()
        assert time_ago(now - timedelta(seconds=30)) == "just now"
        assert "2024" in format_date(datetime(2024, 1, 15))
        assert date_bucket(now) == "today"

    def test_statistics(self):
        assert mean([1, 2, 3, 4, 5]) == 3.0
        assert median([1, 2, 3, 4, 5]) == 3.0
        assert std_dev([1, 1, 1]) == 0.0
        assert trend_direction([10, 20, 30]) == "increasing"

    def test_formatting(self):
        assert human_size(1024) == "1.0 KB"
        assert "K" in human_number(5000)
        assert "%" in format_progress_bar(50, 100)

    def test_diff(self):
        diff = compute_diff("hello world\n", "hello earth\n")
        assert diff.total_changes > 0
        summary = summarize_changes("old text\n", "new text\n")
        assert summary != "No changes"

    def test_metadata_extraction(self):
        content = "Visit https://example.com on 2024-03-15 for #testing"
        meta = extract_metadata_from_content(content)
        assert "urls" in meta
        assert "dates_mentioned" in meta
