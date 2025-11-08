import pytest
from docvault.core.models import DocType, DocStatus


class TestCreateDoc:
    def test_basic(self, service):
        doc = service.create_doc("Test Doc", "Some content")
        assert doc.title == "Test Doc"
        assert doc.content == "Some content"
        assert doc.doc_type == DocType.NOTE

    def test_with_tags(self, service):
        doc = service.create_doc("Tagged", tags=["python", "testing"])
        assert len(doc.tags) == 2

    def test_with_type(self, service):
        doc = service.create_doc("Snippet", doc_type="snippet")
        assert doc.doc_type == DocType.SNIPPET

    def test_creates_version(self, service):
        doc = service.create_doc("Versioned", "content v1")
        versions = service.get_versions(doc.id)
        assert len(versions) == 1
        assert versions[0].version == 1


class TestGetDoc:
    def test_existing(self, service, sample_docs):
        doc = service.get_doc(sample_docs[0].id)
        assert doc is not None
        assert doc.title == "Python Best Practices"

    def test_not_found(self, service):
        assert service.get_doc("nonexistent") is None


class TestUpdateDoc:
    def test_update_title(self, service, sample_docs):
        doc = service.update_doc(sample_docs[0].id, title="Updated Title")
        assert doc.title == "Updated Title"

    def test_update_content_creates_version(self, service, sample_docs):
        service.update_doc(sample_docs[0].id, content="new content here")
        versions = service.get_versions(sample_docs[0].id)
        assert len(versions) >= 2

    def test_update_tags(self, service, sample_docs):
        doc = service.update_doc(sample_docs[0].id, tags=["new-tag"])
        assert doc.tags == ["new-tag"]

    def test_update_status(self, service, sample_docs):
        doc = service.update_doc(sample_docs[0].id, status="published")
        assert doc.status == DocStatus.PUBLISHED

    def test_update_nonexistent(self, service):
        assert service.update_doc("fake", title="x") is None


class TestDeleteDoc:
    def test_delete_existing(self, service, sample_docs):
        assert service.delete_doc(sample_docs[0].id)
        assert service.get_doc(sample_docs[0].id) is None

    def test_delete_nonexistent(self, service):
        assert not service.delete_doc("fake_id")


class TestListDocs:
    def test_list_all(self, service, sample_docs):
        docs = service.list_docs()
        assert len(docs) == 5

    def test_filter_by_tag(self, service, sample_docs):
        docs = service.list_docs(tag="python")
        assert len(docs) >= 1
        assert all("python" in d.tags for d in docs)

    def test_filter_by_type(self, service, sample_docs):
        docs = service.list_docs(doc_type="snippet")
        assert len(docs) == 1

    def test_search_filter(self, service, sample_docs):
        docs = service.list_docs(search="Docker")
        assert len(docs) >= 1

    def test_sort_by_title(self, service, sample_docs):
        docs = service.list_docs(sort_by="title")
        titles = [d.title for d in docs]
        assert titles == sorted(titles)


class TestVersions:
    def test_restore(self, service, sample_docs):
        doc = sample_docs[0]
        original = doc.content
        service.update_doc(doc.id, content="changed content")
        service.restore_version(doc.id, 1)
        restored = service.get_doc(doc.id)
        assert restored.content == original


class TestLinks:
    def test_add_link(self, service, sample_docs):
        service.add_link(sample_docs[0].id, sample_docs[1].id, "related")
        links = service.get_links(sample_docs[0].id)
        assert len(links["outgoing"]) == 1
        assert links["outgoing"][0].target_id == sample_docs[1].id

    def test_backlinks(self, service, sample_docs):
        service.add_link(sample_docs[0].id, sample_docs[1].id)
        links = service.get_links(sample_docs[1].id)
        assert len(links["incoming"]) == 1


class TestStats:
    def test_stats(self, service, sample_docs):
        stats = service.get_stats()
        assert stats["total_docs"] == 5
        assert stats["total_words"] > 0

    def test_tag_cloud(self, service, sample_docs):
        cloud = service.get_tag_cloud()
        assert len(cloud) > 0

    def test_recent(self, service, sample_docs):
        recent = service.get_recent(limit=3)
        assert len(recent) == 3

    def test_word_count_stats(self, service, sample_docs):
        stats = service.get_word_count_stats()
        assert stats["total"] > 0
        assert stats["doc_count"] == 5
