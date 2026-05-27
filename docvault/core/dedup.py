import re
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from docvault.core.models import Document
from docvault.utils.text import extract_keywords, strip_markdown


@dataclass
class DuplicateGroup:
    content_hash: str
    similarity: float
    documents: list
    match_type: str


class DuplicateDetector:
    def __init__(self, similarity_threshold=0.7):
        self.threshold = similarity_threshold

    def find_exact_duplicates(self, docs):
        hash_groups = defaultdict(list)
        for doc in docs:
            h = hashlib.sha256(doc.content.encode()).hexdigest()[:16]
            hash_groups[h].append(doc)

        duplicates = []
        for h, group in hash_groups.items():
            if len(group) > 1:
                duplicates.append(DuplicateGroup(
                    content_hash=h,
                    similarity=1.0,
                    documents=[{"id": d.id, "title": d.title, "words": d.word_count} for d in group],
                    match_type="exact",
                ))

        return duplicates

    def find_near_duplicates(self, docs):
        duplicates = []
        checked = set()

        for i, doc1 in enumerate(docs):
            for j, doc2 in enumerate(docs):
                if i >= j:
                    continue
                pair_key = (doc1.id, doc2.id)
                if pair_key in checked:
                    continue
                checked.add(pair_key)

                sim = self._jaccard_similarity(doc1.content, doc2.content)
                if sim >= self.threshold:
                    duplicates.append(DuplicateGroup(
                        content_hash="",
                        similarity=round(sim, 3),
                        documents=[
                            {"id": doc1.id, "title": doc1.title, "words": doc1.word_count},
                            {"id": doc2.id, "title": doc2.title, "words": doc2.word_count},
                        ],
                        match_type="near",
                    ))

        return sorted(duplicates, key=lambda d: d.similarity, reverse=True)

    def find_title_duplicates(self, docs):
        normalized = defaultdict(list)
        for doc in docs:
            key = self._normalize_title(doc.title)
            normalized[key].append(doc)

        duplicates = []
        for key, group in normalized.items():
            if len(group) > 1:
                duplicates.append(DuplicateGroup(
                    content_hash="",
                    similarity=1.0,
                    documents=[{"id": d.id, "title": d.title} for d in group],
                    match_type="title",
                ))

        return duplicates

    def find_all_duplicates(self, docs):
        exact = self.find_exact_duplicates(docs)
        near = self.find_near_duplicates(docs) if len(docs) <= 500 else []
        title = self.find_title_duplicates(docs)

        seen_pairs = set()
        all_dups = []

        for dup in exact:
            ids = tuple(sorted(d["id"] for d in dup.documents))
            if ids not in seen_pairs:
                seen_pairs.add(ids)
                all_dups.append(dup)

        for dup in title:
            ids = tuple(sorted(d["id"] for d in dup.documents))
            if ids not in seen_pairs:
                seen_pairs.add(ids)
                all_dups.append(dup)

        for dup in near:
            ids = tuple(sorted(d["id"] for d in dup.documents))
            if ids not in seen_pairs:
                seen_pairs.add(ids)
                all_dups.append(dup)

        return all_dups

    def generate_report(self, docs):
        all_dups = self.find_all_duplicates(docs)

        exact_count = sum(1 for d in all_dups if d.match_type == "exact")
        near_count = sum(1 for d in all_dups if d.match_type == "near")
        title_count = sum(1 for d in all_dups if d.match_type == "title")

        affected_ids = set()
        for dup in all_dups:
            for doc in dup.documents:
                affected_ids.add(doc["id"])

        return {
            "total_documents": len(docs),
            "duplicate_groups": len(all_dups),
            "affected_documents": len(affected_ids),
            "exact_duplicates": exact_count,
            "near_duplicates": near_count,
            "title_duplicates": title_count,
            "groups": [
                {
                    "type": d.match_type,
                    "similarity": d.similarity,
                    "docs": d.documents,
                }
                for d in all_dups
            ],
            "savings_potential": sum(
                sum(doc.get("words", 0) for doc in dup.documents[1:])
                for dup in all_dups
            ),
        }

    def _jaccard_similarity(self, text1, text2):
        if not text1 or not text2:
            return 0.0
        words1 = set(re.findall(r'\b\w{3,}\b', text1.lower()))
        words2 = set(re.findall(r'\b\w{3,}\b', text2.lower()))
        if not words1 or not words2:
            return 0.0
        intersection = words1 & words2
        union = words1 | words2
        return len(intersection) / len(union)

    def _normalize_title(self, title):
        title = title.lower().strip()
        title = re.sub(r'[^\w\s]', '', title)
        title = re.sub(r'\s+', ' ', title)
        return title

    def suggest_merges(self, docs):
        dups = self.find_all_duplicates(docs)
        suggestions = []

        for dup in dups:
            if len(dup.documents) < 2:
                continue

            doc_list = sorted(dup.documents, key=lambda d: d.get("words", 0), reverse=True)
            keep = doc_list[0]
            merge = doc_list[1:]

            suggestions.append({
                "action": "merge",
                "keep": {"id": keep["id"], "title": keep["title"]},
                "merge_into_keep": [{"id": d["id"], "title": d["title"]} for d in merge],
                "similarity": dup.similarity,
                "match_type": dup.match_type,
                "words_saved": sum(d.get("words", 0) for d in merge),
            })

        return suggestions
