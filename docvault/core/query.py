import re
import operator
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from docvault.core.models import Document, DocType, DocStatus


class SortField(str, Enum):
    TITLE = "title"
    CREATED = "created_at"
    UPDATED = "updated_at"
    WORDS = "word_count"
    STATUS = "status"
    TYPE = "doc_type"


class FilterOp(str, Enum):
    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    LT = "lt"
    GTE = "gte"
    LTE = "lte"
    CONTAINS = "contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    IN = "in"
    NOT_IN = "not_in"
    REGEX = "regex"
    EXISTS = "exists"


@dataclass
class Filter:
    field: str
    op: FilterOp
    value: object = None

    def matches(self, doc: Document) -> bool:
        actual = self._get_field(doc)
        if self.op == FilterOp.EXISTS:
            return actual is not None and actual != "" and actual != []

        if actual is None:
            return False

        if self.op == FilterOp.EQ:
            return actual == self.value
        elif self.op == FilterOp.NEQ:
            return actual != self.value
        elif self.op == FilterOp.GT:
            return actual > self.value
        elif self.op == FilterOp.LT:
            return actual < self.value
        elif self.op == FilterOp.GTE:
            return actual >= self.value
        elif self.op == FilterOp.LTE:
            return actual <= self.value
        elif self.op == FilterOp.CONTAINS:
            if isinstance(actual, str):
                return str(self.value).lower() in actual.lower()
            if isinstance(actual, list):
                return self.value in actual
            return False
        elif self.op == FilterOp.STARTS_WITH:
            return str(actual).lower().startswith(str(self.value).lower())
        elif self.op == FilterOp.ENDS_WITH:
            return str(actual).lower().endswith(str(self.value).lower())
        elif self.op == FilterOp.IN:
            return actual in self.value
        elif self.op == FilterOp.NOT_IN:
            return actual not in self.value
        elif self.op == FilterOp.REGEX:
            try:
                return bool(re.search(str(self.value), str(actual), re.IGNORECASE))
            except re.error:
                return False
        return False

    def _get_field(self, doc):
        field_map = {
            "title": doc.title,
            "content": doc.content,
            "doc_type": doc.doc_type.value if isinstance(doc.doc_type, DocType) else doc.doc_type,
            "status": doc.status.value if isinstance(doc.status, DocStatus) else doc.status,
            "tags": doc.tags,
            "folder": doc.folder,
            "author": doc.author,
            "word_count": doc.word_count,
            "pinned": doc.pinned,
            "created_at": doc.created_at,
            "updated_at": doc.updated_at,
            "source_url": doc.source_url,
            "id": doc.id,
        }
        return field_map.get(self.field)


@dataclass
class SortSpec:
    field: SortField
    reverse: bool = True


@dataclass
class Query:
    filters: list[Filter] = field(default_factory=list)
    sort: SortSpec = field(default_factory=lambda: SortSpec(SortField.UPDATED))
    limit: int = 50
    offset: int = 0
    text_search: str = ""

    def add_filter(self, field_name, op, value=None):
        self.filters.append(Filter(field=field_name, op=FilterOp(op), value=value))
        return self

    def where(self, field_name, op, value=None):
        return self.add_filter(field_name, op, value)

    def sort_by(self, field_name, reverse=True):
        self.sort = SortSpec(field=SortField(field_name), reverse=reverse)
        return self

    def paginate(self, page, per_page=50):
        self.offset = (page - 1) * per_page
        self.limit = per_page
        return self

    def search(self, text):
        self.text_search = text
        return self

    def execute(self, docs: list[Document]) -> list[Document]:
        result = list(docs)

        if self.text_search:
            term = self.text_search.lower()
            result = [
                d for d in result
                if term in d.title.lower() or term in d.content.lower()
                or any(term in t.lower() for t in d.tags)
            ]

        for f in self.filters:
            result = [d for d in result if f.matches(d)]

        sort_key = {
            SortField.TITLE: lambda d: d.title.lower(),
            SortField.CREATED: lambda d: d.created_at,
            SortField.UPDATED: lambda d: d.updated_at,
            SortField.WORDS: lambda d: d.word_count,
            SortField.STATUS: lambda d: d.status.value,
            SortField.TYPE: lambda d: d.doc_type.value,
        }
        key_fn = sort_key.get(self.sort.field, lambda d: d.updated_at)
        result.sort(key=key_fn, reverse=self.sort.reverse)

        total = len(result)
        result = result[self.offset:self.offset + self.limit]

        return result

    def count(self, docs: list[Document]) -> int:
        result = docs
        if self.text_search:
            term = self.text_search.lower()
            result = [
                d for d in result
                if term in d.title.lower() or term in d.content.lower()
            ]
        for f in self.filters:
            result = [d for d in result if f.matches(d)]
        return len(result)


class QueryBuilder:
    def __init__(self):
        self._query = Query()

    def title_contains(self, text):
        self._query.add_filter("title", "contains", text)
        return self

    def content_contains(self, text):
        self._query.add_filter("content", "contains", text)
        return self

    def has_tag(self, tag):
        self._query.add_filter("tags", "contains", tag)
        return self

    def in_folder(self, folder):
        self._query.add_filter("folder", "eq", folder)
        return self

    def of_type(self, doc_type):
        self._query.add_filter("doc_type", "eq", doc_type)
        return self

    def with_status(self, status):
        self._query.add_filter("status", "eq", status)
        return self

    def is_pinned(self):
        self._query.add_filter("pinned", "eq", True)
        return self

    def created_after(self, dt):
        self._query.add_filter("created_at", "gte", dt)
        return self

    def created_before(self, dt):
        self._query.add_filter("created_at", "lte", dt)
        return self

    def min_words(self, count):
        self._query.add_filter("word_count", "gte", count)
        return self

    def max_words(self, count):
        self._query.add_filter("word_count", "lte", count)
        return self

    def title_matches(self, pattern):
        self._query.add_filter("title", "regex", pattern)
        return self

    def has_source_url(self):
        self._query.add_filter("source_url", "exists")
        return self

    def search(self, text):
        self._query.search(text)
        return self

    def sort_by(self, field, reverse=True):
        self._query.sort_by(field, reverse)
        return self

    def page(self, num, per_page=50):
        self._query.paginate(num, per_page)
        return self

    def limit(self, n):
        self._query.limit = n
        return self

    def build(self):
        return self._query


def parse_query_string(query_str):
    builder = QueryBuilder()
    parts = query_str.split()

    i = 0
    while i < len(parts):
        part = parts[i]

        if part.startswith("tag:"):
            builder.has_tag(part[4:])
        elif part.startswith("folder:"):
            builder.in_folder(part[7:])
        elif part.startswith("type:"):
            builder.of_type(part[5:])
        elif part.startswith("status:"):
            builder.with_status(part[7:])
        elif part == "is:pinned":
            builder.is_pinned()
        elif part.startswith("words>"):
            builder.min_words(int(part[6:]))
        elif part.startswith("words<"):
            builder.max_words(int(part[6:]))
        elif part.startswith("title:"):
            builder.title_contains(part[6:])
        elif part.startswith("has:url"):
            builder.has_source_url()
        elif part.startswith("sort:"):
            field = part[5:]
            reverse = True
            if field.startswith("-"):
                field = field[1:]
                reverse = False
            builder.sort_by(field, reverse)
        else:
            builder.search(part)

        i += 1

    return builder.build()
