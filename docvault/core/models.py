import uuid
import hashlib
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DocStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class DocType(str, Enum):
    NOTE = "note"
    ARTICLE = "article"
    SNIPPET = "snippet"
    REFERENCE = "reference"
    JOURNAL = "journal"
    TODO = "todo"


@dataclass
class Document:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    title: str = ""
    content: str = ""
    doc_type: DocType = DocType.NOTE
    status: DocStatus = DocStatus.DRAFT
    tags: list[str] = field(default_factory=list)
    folder: str = ""
    author: str = ""
    source_url: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)
    pinned: bool = False
    word_count: int = 0
    reading_time_min: int = 0

    def __post_init__(self):
        if self.content:
            self.word_count = len(self.content.split())
            self.reading_time_min = max(1, self.word_count // 200)

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]

    @property
    def slug(self) -> str:
        import re
        s = self.title.lower().strip()
        s = re.sub(r'[^\w\s-]', '', s)
        s = re.sub(r'[\s_]+', '-', s)
        return s[:80].strip('-')

    @property
    def excerpt(self) -> str:
        text = self.content.strip()
        if len(text) <= 200:
            return text
        return text[:197].rsplit(' ', 1)[0] + '...'

    @property
    def is_empty(self) -> bool:
        return not self.content.strip()

    def has_tag(self, tag: str) -> bool:
        return tag.lower() in [t.lower() for t in self.tags]

    def add_tag(self, tag: str):
        tag = tag.strip().lower()
        if tag and tag not in [t.lower() for t in self.tags]:
            self.tags.append(tag)

    def remove_tag(self, tag: str):
        self.tags = [t for t in self.tags if t.lower() != tag.lower()]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "doc_type": self.doc_type.value,
            "status": self.status.value,
            "tags": self.tags,
            "folder": self.folder,
            "author": self.author,
            "source_url": self.source_url,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
            "pinned": self.pinned,
            "word_count": self.word_count,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        data = dict(data)
        if "doc_type" in data and isinstance(data["doc_type"], str):
            data["doc_type"] = DocType(data["doc_type"])
        if "status" in data and isinstance(data["status"], str):
            data["status"] = DocStatus(data["status"])
        if "created_at" in data and isinstance(data["created_at"], str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data and isinstance(data["updated_at"], str):
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Folder:
    name: str
    path: str = ""
    description: str = ""
    parent: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    doc_count: int = 0

    @property
    def full_path(self) -> str:
        if self.parent:
            return f"{self.parent}/{self.name}"
        return self.name


@dataclass
class Tag:
    name: str
    color: str = ""
    doc_count: int = 0
    last_used: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DocVersion:
    doc_id: str
    version: int
    content: str
    title: str
    diff_summary: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    content_hash: str = ""

    def __post_init__(self):
        if not self.content_hash:
            self.content_hash = hashlib.sha256(self.content.encode()).hexdigest()[:16]


@dataclass
class DocLink:
    source_id: str
    target_id: str
    link_text: str = ""
    link_type: str = "reference"
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SearchResult:
    doc: Document
    score: float = 0.0
    highlights: list[str] = field(default_factory=list)
    matched_field: str = ""
