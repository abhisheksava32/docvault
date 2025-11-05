import pytest
from datetime import datetime
from docvault.core.models import Document, DocType, DocStatus, DocVersion, DocLink, SearchResult, Folder, Tag


class TestDocument:
    def test_create_default(self):
        doc = Document()
        assert doc.doc_type == DocType.NOTE
        assert doc.status == DocStatus.DRAFT
        assert doc.tags == []
        assert len(doc.id) == 12

    def test_create_with_content(self):
        doc = Document(title="Test", content="Hello world this is a test")
        assert doc.word_count == 6
        assert doc.reading_time_min == 1

    def test_slug(self):
        doc = Document(title="My Great Article!")
        assert doc.slug == "my-great-article"

    def test_slug_special_chars(self):
        doc = Document(title="What's new in Python 3.12?")
        assert "whats" in doc.slug
        assert "?" not in doc.slug

    def test_excerpt(self):
        doc = Document(content="Short content")
        assert doc.excerpt == "Short content"

    def test_excerpt_long(self):
        doc = Document(content="word " * 100)
        assert len(doc.excerpt) <= 200
        assert doc.excerpt.endswith("...")

    def test_is_empty(self):
        assert Document(content="").is_empty
        assert Document(content="   ").is_empty
        assert not Document(content="hello").is_empty

    def test_content_hash(self):
        doc1 = Document(content="hello")
        doc2 = Document(content="hello")
        doc3 = Document(content="world")
        assert doc1.content_hash == doc2.content_hash
        assert doc1.content_hash != doc3.content_hash

    def test_tags(self):
        doc = Document(tags=["python", "testing"])
        assert doc.has_tag("python")
        assert doc.has_tag("Python")
        assert not doc.has_tag("java")

    def test_add_tag(self):
        doc = Document()
        doc.add_tag("python")
        doc.add_tag("Python")
        assert len(doc.tags) == 1

    def test_remove_tag(self):
        doc = Document(tags=["python", "java"])
        doc.remove_tag("python")
        assert len(doc.tags) == 1
        assert not doc.has_tag("python")

    def test_to_dict(self):
        doc = Document(title="Test", content="Hello", tags=["a"])
        d = doc.to_dict()
        assert d["title"] == "Test"
        assert d["tags"] == ["a"]
        assert "id" in d

    def test_from_dict(self):
        data = {"title": "Test", "content": "Hello", "doc_type": "article", "tags": ["x"]}
        doc = Document.from_dict(data)
        assert doc.title == "Test"
        assert doc.doc_type == DocType.ARTICLE


class TestDocVersion:
    def test_content_hash(self):
        v = DocVersion(doc_id="abc", version=1, content="test", title="Test")
        assert len(v.content_hash) == 16


class TestFolder:
    def test_full_path(self):
        f = Folder(name="sub", parent="root")
        assert f.full_path == "root/sub"

    def test_full_path_no_parent(self):
        f = Folder(name="root")
        assert f.full_path == "root"


class TestSearchResult:
    def test_create(self):
        doc = Document(title="Test")
        sr = SearchResult(doc=doc, score=1.5)
        assert sr.score == 1.5
        assert sr.doc.title == "Test"
