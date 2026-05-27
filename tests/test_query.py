import pytest
from datetime import datetime, timedelta
from docvault.core.query import (
    Filter, FilterOp, Query, QueryBuilder, parse_query_string,
    SortField, SortSpec,
)
from docvault.core.models import Document, DocType, DocStatus


@pytest.fixture
def docs():
    now = datetime.utcnow()
    return [
        Document(title="Python Guide", content="learn python basics", doc_type=DocType.ARTICLE,
                 status=DocStatus.PUBLISHED, tags=["python", "tutorial"], folder="guides",
                 word_count=100, created_at=now - timedelta(days=10)),
        Document(title="Docker Cheatsheet", content="docker commands", doc_type=DocType.SNIPPET,
                 status=DocStatus.PUBLISHED, tags=["docker", "devops"], folder="cheatsheets",
                 word_count=50, created_at=now - timedelta(days=5), pinned=True),
        Document(title="Meeting Notes", content="discussed roadmap", doc_type=DocType.NOTE,
                 status=DocStatus.DRAFT, tags=["meeting"], folder="notes",
                 word_count=200, created_at=now - timedelta(days=1)),
        Document(title="Bug Fix TODO", content="fix login issue", doc_type=DocType.TODO,
                 status=DocStatus.DRAFT, tags=["todo", "bug"],
                 word_count=30, created_at=now),
        Document(title="Architecture RFC", content="propose new api design", doc_type=DocType.ARTICLE,
                 status=DocStatus.ARCHIVED, tags=["architecture", "api"], folder="rfcs",
                 word_count=500, source_url="https://example.com",
                 created_at=now - timedelta(days=30)),
    ]


class TestFilter:
    def test_eq(self, docs):
        f = Filter("status", FilterOp.EQ, "published")
        assert f.matches(docs[0])
        assert not f.matches(docs[2])

    def test_contains_string(self, docs):
        f = Filter("title", FilterOp.CONTAINS, "python")
        assert f.matches(docs[0])
        assert not f.matches(docs[1])

    def test_contains_list(self, docs):
        f = Filter("tags", FilterOp.CONTAINS, "docker")
        assert f.matches(docs[1])
        assert not f.matches(docs[0])

    def test_gt(self, docs):
        f = Filter("word_count", FilterOp.GT, 100)
        matching = [d for d in docs if f.matches(d)]
        assert len(matching) == 2

    def test_regex(self, docs):
        f = Filter("title", FilterOp.REGEX, r"^(Python|Docker)")
        matching = [d for d in docs if f.matches(d)]
        assert len(matching) == 2

    def test_exists(self, docs):
        f = Filter("source_url", FilterOp.EXISTS)
        matching = [d for d in docs if f.matches(d)]
        assert len(matching) == 1

    def test_starts_with(self, docs):
        f = Filter("title", FilterOp.STARTS_WITH, "bug")
        assert f.matches(docs[3])


class TestQuery:
    def test_basic_query(self, docs):
        q = Query()
        q.add_filter("status", "eq", "published")
        result = q.execute(docs)
        assert len(result) == 2

    def test_multiple_filters(self, docs):
        q = Query()
        q.add_filter("status", "eq", "draft")
        q.add_filter("word_count", "gt", 50)
        result = q.execute(docs)
        assert len(result) == 1
        assert result[0].title == "Meeting Notes"

    def test_text_search(self, docs):
        q = Query()
        q.search("python")
        result = q.execute(docs)
        assert len(result) >= 1

    def test_sort(self, docs):
        q = Query()
        q.sort_by("word_count", reverse=True)
        result = q.execute(docs)
        assert result[0].word_count >= result[-1].word_count

    def test_pagination(self, docs):
        q = Query()
        q.paginate(1, 2)
        result = q.execute(docs)
        assert len(result) == 2

    def test_count(self, docs):
        q = Query()
        q.add_filter("status", "eq", "draft")
        assert q.count(docs) == 2


class TestQueryBuilder:
    def test_fluent_api(self, docs):
        q = (QueryBuilder()
             .has_tag("python")
             .with_status("published")
             .sort_by("title", reverse=False)
             .limit(10)
             .build())
        result = q.execute(docs)
        assert len(result) == 1

    def test_min_words(self, docs):
        q = QueryBuilder().min_words(100).build()
        result = q.execute(docs)
        assert all(d.word_count >= 100 for d in result)

    def test_pinned(self, docs):
        q = QueryBuilder().is_pinned().build()
        result = q.execute(docs)
        assert len(result) == 1
        assert result[0].pinned

    def test_search(self, docs):
        q = QueryBuilder().search("roadmap").build()
        result = q.execute(docs)
        assert len(result) >= 1

    def test_title_matches(self, docs):
        q = QueryBuilder().title_matches(r".*TODO$").build()
        result = q.execute(docs)
        assert len(result) == 1

    def test_folder(self, docs):
        q = QueryBuilder().in_folder("guides").build()
        result = q.execute(docs)
        assert len(result) == 1


class TestParseQueryString:
    def test_tag_filter(self, docs):
        q = parse_query_string("tag:python")
        result = q.execute(docs)
        assert len(result) >= 1

    def test_status_filter(self, docs):
        q = parse_query_string("status:draft")
        result = q.execute(docs)
        assert all(d.status == DocStatus.DRAFT for d in result)

    def test_word_count(self, docs):
        q = parse_query_string("words>100")
        result = q.execute(docs)
        assert all(d.word_count > 100 for d in result)

    def test_combined(self, docs):
        q = parse_query_string("tag:python status:published")
        result = q.execute(docs)
        assert len(result) == 1

    def test_text_search(self, docs):
        q = parse_query_string("docker")
        result = q.execute(docs)
        assert len(result) >= 1

    def test_pinned(self, docs):
        q = parse_query_string("is:pinned")
        result = q.execute(docs)
        assert len(result) == 1
