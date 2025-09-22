import os
import re
from whoosh import index
from whoosh.fields import Schema, TEXT, ID, KEYWORD, DATETIME, NUMERIC, BOOLEAN
from whoosh.qparser import MultifieldParser, OrGroup
from whoosh.analysis import StemmingAnalyzer
from whoosh.writing import AsyncWriter
from docvault.core.models import Document, SearchResult


def get_schema():
    return Schema(
        id=ID(stored=True, unique=True),
        title=TEXT(stored=True, analyzer=StemmingAnalyzer()),
        content=TEXT(analyzer=StemmingAnalyzer()),
        tags=KEYWORD(stored=True, commas=True, lowercase=True),
        folder=ID(stored=True),
        doc_type=ID(stored=True),
        status=ID(stored=True),
        author=TEXT(stored=True),
        word_count=NUMERIC(stored=True),
    )


class SearchIndex:
    def __init__(self, index_dir: str):
        self.index_dir = index_dir
        self._ix = None

    def _get_index(self):
        if self._ix is not None:
            return self._ix
        if not os.path.exists(self.index_dir):
            os.makedirs(self.index_dir)
        if index.exists_in(self.index_dir):
            self._ix = index.open_dir(self.index_dir)
        else:
            self._ix = index.create_in(self.index_dir, get_schema())
        return self._ix

    def index_doc(self, doc: Document):
        ix = self._get_index()
        writer = AsyncWriter(ix)
        writer.update_document(
            id=doc.id,
            title=doc.title,
            content=doc.content,
            tags=",".join(doc.tags),
            folder=doc.folder,
            doc_type=doc.doc_type.value,
            status=doc.status.value,
            author=doc.author,
            word_count=doc.word_count,
        )
        writer.commit()

    def remove_doc(self, doc_id: str):
        ix = self._get_index()
        writer = AsyncWriter(ix)
        writer.delete_by_term("id", doc_id)
        writer.commit()

    def search(self, query_str: str, limit: int = 20,
               doc_type: str = None, folder: str = None,
               tag: str = None) -> list[SearchResult]:
        ix = self._get_index()
        parser = MultifieldParser(
            ["title", "content", "tags"],
            schema=ix.schema,
            group=OrGroup,
        )
        query = parser.parse(query_str)

        results = []
        with ix.searcher() as searcher:
            hits = searcher.search(query, limit=limit)
            for hit in hits:
                doc_id = hit["id"]
                if doc_type and hit.get("doc_type") != doc_type:
                    continue
                if folder and hit.get("folder") != folder:
                    continue
                if tag and tag.lower() not in hit.get("tags", "").lower():
                    continue

                highlights = []
                if hit.highlights("content"):
                    highlights.append(hit.highlights("content"))
                if hit.highlights("title"):
                    highlights.append(hit.highlights("title"))

                results.append(SearchResult(
                    doc=Document(id=doc_id, title=hit.get("title", "")),
                    score=hit.score,
                    highlights=highlights,
                    matched_field="content" if hit.highlights("content") else "title",
                ))

        return results

    def reindex_all(self, documents: list[Document]):
        ix = self._get_index()
        writer = ix.writer()
        writer.mergetype = index.writing.CLEAR
        for doc in documents:
            writer.add_document(
                id=doc.id, title=doc.title, content=doc.content,
                tags=",".join(doc.tags), folder=doc.folder,
                doc_type=doc.doc_type.value, status=doc.status.value,
                author=doc.author, word_count=doc.word_count,
            )
        writer.commit()

    def get_index_stats(self) -> dict:
        ix = self._get_index()
        with ix.searcher() as s:
            return {
                "doc_count": s.doc_count(),
                "index_dir": self.index_dir,
            }
