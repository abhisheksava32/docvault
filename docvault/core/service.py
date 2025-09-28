import re
from datetime import datetime
from collections import defaultdict, Counter
from docvault.core.models import Document, DocVersion, DocLink, DocType, DocStatus, SearchResult
from docvault.storage.database import VaultDB
from docvault.search.indexer import SearchIndex
from docvault.core.config import VaultConfig


class VaultService:
    def __init__(self, config: VaultConfig = None):
        self.config = config or VaultConfig()
        self.db = VaultDB(self.config.db_path)
        self.search = SearchIndex(self.config.index_path)

    def create_doc(self, title: str, content: str = "", doc_type: str = "note",
                   tags: list[str] = None, folder: str = "",
                   author: str = "", source_url: str = "") -> Document:
        doc = Document(
            title=title, content=content,
            doc_type=DocType(doc_type),
            tags=tags or [],
            folder=folder,
            author=author or self.config.default_author,
            source_url=source_url,
        )
        self.db.save_doc(doc)
        self.search.index_doc(doc)
        self._save_version(doc, 1)
        return doc

    def get_doc(self, doc_id: str) -> Document | None:
        return self.db.get_doc(doc_id)

    def update_doc(self, doc_id: str, title: str = None, content: str = None,
                   tags: list[str] = None, folder: str = None,
                   status: str = None, pinned: bool = None) -> Document | None:
        doc = self.db.get_doc(doc_id)
        if not doc:
            return None

        old_hash = doc.content_hash
        if title is not None:
            doc.title = title
        if content is not None:
            doc.content = content
            doc.word_count = len(content.split()) if content else 0
            doc.reading_time_min = max(1, doc.word_count // 200)
        if tags is not None:
            doc.tags = tags
        if folder is not None:
            doc.folder = folder
        if status is not None:
            doc.status = DocStatus(status)
        if pinned is not None:
            doc.pinned = pinned

        doc.updated_at = datetime.utcnow()
        self.db.save_doc(doc)
        self.search.index_doc(doc)

        if content is not None and doc.content_hash != old_hash:
            versions = self.db.get_versions(doc_id)
            next_ver = (versions[0].version + 1) if versions else 2
            self._save_version(doc, next_ver)

        return doc

    def delete_doc(self, doc_id: str) -> bool:
        result = self.db.delete_doc(doc_id)
        if result:
            self.search.remove_doc(doc_id)
        return result

    def list_docs(self, **kwargs) -> list[Document]:
        return self.db.list_docs(**kwargs)

    def search_docs(self, query: str, **kwargs) -> list[SearchResult]:
        return self.search.search(query, **kwargs)

    def get_versions(self, doc_id: str) -> list[DocVersion]:
        return self.db.get_versions(doc_id)

    def restore_version(self, doc_id: str, version_num: int) -> Document | None:
        versions = self.db.get_versions(doc_id)
        target = None
        for v in versions:
            if v.version == version_num:
                target = v
                break
        if not target:
            return None
        return self.update_doc(doc_id, title=target.title, content=target.content)

    def add_link(self, source_id: str, target_id: str, text: str = "", link_type: str = "reference"):
        link = DocLink(source_id=source_id, target_id=target_id, link_text=text, link_type=link_type)
        self.db.save_link(link)

    def get_links(self, doc_id: str) -> dict:
        outgoing = self.db.get_links_from(doc_id)
        incoming = self.db.get_backlinks(doc_id)
        return {"outgoing": outgoing, "incoming": incoming}

    def get_stats(self) -> dict:
        db_stats = self.db.get_stats()
        idx_stats = self.search.get_index_stats()
        return {**db_stats, **idx_stats}

    def get_tag_cloud(self) -> list[dict]:
        self.db.update_tag_counts()
        tags = self.db.get_all_tags()
        return [{"name": t.name, "count": t.doc_count} for t in tags]

    def get_recent(self, limit: int = 10) -> list[Document]:
        return self.db.list_docs(sort_by="updated_at", limit=limit)

    def _save_version(self, doc: Document, version_num: int):
        version = DocVersion(
            doc_id=doc.id, version=version_num,
            content=doc.content, title=doc.title,
        )
        self.db.save_version(version)

    def extract_links_from_content(self, doc: Document) -> list[tuple[str, str]]:
        patterns = [
            re.compile(r'\[\[([^\]]+)\]\]'),
            re.compile(r'\[([^\]]+)\]\(doc:([a-f0-9]+)\)'),
        ]
        links = []
        for pattern in patterns:
            for match in pattern.finditer(doc.content):
                if match.lastindex == 1:
                    links.append((match.group(1), ""))
                elif match.lastindex == 2:
                    links.append((match.group(1), match.group(2)))
        return links

    def find_orphan_docs(self) -> list[Document]:
        all_docs = self.db.list_docs(limit=10000)
        linked_ids = set()
        for doc in all_docs:
            outgoing = self.db.get_links_from(doc.id)
            for link in outgoing:
                linked_ids.add(link.target_id)
            incoming = self.db.get_backlinks(doc.id)
            for link in incoming:
                linked_ids.add(link.source_id)

        orphans = [d for d in all_docs if d.id not in linked_ids and not d.tags and not d.folder]
        return orphans

    def get_word_count_stats(self) -> dict:
        docs = self.db.list_docs(limit=10000)
        if not docs:
            return {"total": 0, "average": 0, "max": 0, "min": 0}
        counts = [d.word_count for d in docs]
        return {
            "total": sum(counts),
            "average": round(sum(counts) / len(counts), 1),
            "max": max(counts),
            "min": min(counts),
            "doc_count": len(docs),
        }

    def find_similar_titles(self, title: str, threshold: float = 0.6) -> list[Document]:
        docs = self.db.list_docs(limit=5000)
        title_words = set(title.lower().split())
        similar = []
        for doc in docs:
            doc_words = set(doc.title.lower().split())
            if not title_words or not doc_words:
                continue
            intersection = title_words & doc_words
            union = title_words | doc_words
            jaccard = len(intersection) / len(union)
            if jaccard >= threshold:
                similar.append(doc)
        return similar
