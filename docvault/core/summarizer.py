import re
from collections import Counter
from docvault.core.models import Document
from docvault.utils.text import word_count, extract_keywords, count_sentences


class DocSummarizer:
    def summarize(self, doc, max_sentences=3):
        if not doc.content:
            return ""
        sentences = self._split_sentences(doc.content)
        if len(sentences) <= max_sentences:
            return doc.content.strip()

        scored = self._score_sentences(sentences, doc)
        top = sorted(scored, key=lambda x: x[1], reverse=True)[:max_sentences]
        top_ordered = sorted(top, key=lambda x: x[2])
        return " ".join(s[0] for s in top_ordered)

    def generate_abstract(self, doc):
        content = doc.content
        if not content:
            return {"summary": "", "keywords": [], "stats": {}}

        summary = self.summarize(doc, max_sentences=3)
        keywords = extract_keywords(content, top_n=8)
        headings = re.findall(r'^#{1,3}\s+(.+)$', content, re.MULTILINE)
        links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', content)
        code_blocks = re.findall(r'```(\w*)', content)
        todos_pending = len(re.findall(r'- \[ \]', content))
        todos_done = len(re.findall(r'- \[x\]', content))

        return {
            "summary": summary,
            "keywords": [k[0] for k in keywords],
            "headings": headings[:10],
            "link_count": len(links),
            "code_languages": list(set(l for l in code_blocks if l)),
            "has_todos": todos_pending + todos_done > 0,
            "todos_pending": todos_pending,
            "todos_done": todos_done,
            "stats": {
                "words": doc.word_count,
                "sentences": count_sentences(content),
                "paragraphs": len(re.findall(r'\n\n', content)) + 1,
                "reading_time_min": doc.reading_time_min,
            },
        }

    def compare_docs(self, doc1, doc2):
        kw1 = set(k[0] for k in extract_keywords(doc1.content, 15))
        kw2 = set(k[0] for k in extract_keywords(doc2.content, 15))

        if not kw1 or not kw2:
            return {"similarity": 0, "common_keywords": [], "unique_to_first": [], "unique_to_second": []}

        common = kw1 & kw2
        union = kw1 | kw2
        similarity = len(common) / len(union) if union else 0

        return {
            "similarity": round(similarity * 100, 1),
            "common_keywords": sorted(common),
            "unique_to_first": sorted(kw1 - kw2),
            "unique_to_second": sorted(kw2 - kw1),
            "doc1_words": doc1.word_count,
            "doc2_words": doc2.word_count,
        }

    def suggest_related(self, target_doc, all_docs, limit=5):
        target_kw = set(k[0] for k in extract_keywords(target_doc.content, 20))
        target_tags = set(t.lower() for t in target_doc.tags)

        scored = []
        for doc in all_docs:
            if doc.id == target_doc.id:
                continue
            doc_kw = set(k[0] for k in extract_keywords(doc.content, 20))
            doc_tags = set(t.lower() for t in doc.tags)

            kw_overlap = len(target_kw & doc_kw) / max(len(target_kw | doc_kw), 1)
            tag_overlap = len(target_tags & doc_tags) / max(len(target_tags | doc_tags), 1)
            type_match = 0.1 if doc.doc_type == target_doc.doc_type else 0
            folder_match = 0.15 if doc.folder == target_doc.folder and doc.folder else 0

            score = kw_overlap * 0.5 + tag_overlap * 0.25 + type_match + folder_match
            if score > 0.05:
                scored.append((doc, round(score * 100, 1)))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [
            {"id": d.id, "title": d.title, "score": s, "tags": d.tags[:5]}
            for d, s in scored[:limit]
        ]

    def extract_action_items(self, doc):
        items = []
        patterns = [
            (r'- \[ \]\s*(.+)', "pending"),
            (r'- \[x\]\s*(.+)', "done"),
            (r'(?:TODO|FIXME|HACK):\s*(.+)', "pending"),
            (r'(?:action item|follow.up|next step):\s*(.+)', "pending"),
        ]
        for pattern, status in patterns:
            for match in re.finditer(pattern, doc.content, re.IGNORECASE | re.MULTILINE):
                text = match.group(1).strip()
                if len(text) > 5:
                    items.append({"text": text, "status": status})

        return items

    def generate_outline(self, doc):
        headings = []
        for match in re.finditer(r'^(#{1,6})\s+(.+)$', doc.content, re.MULTILINE):
            level = len(match.group(1))
            text = match.group(2).strip()
            headings.append({"level": level, "text": text})

        if not headings:
            paragraphs = doc.content.split('\n\n')
            return [
                {"level": 1, "text": p.split('\n')[0][:80]}
                for p in paragraphs[:10] if p.strip()
            ]

        return headings

    def _split_sentences(self, text):
        text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        text = re.sub(r'`[^`]+`', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = re.sub(r'[-*]\s+\[.\]\s*', '', text)
        text = re.sub(r'^[-*+]\s+', '', text, flags=re.MULTILINE)

        raw = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in raw if len(s.strip()) > 15]

    def _score_sentences(self, sentences, doc):
        all_text = " ".join(sentences)
        word_freq = Counter(re.findall(r'\b[a-zA-Z]{3,}\b', all_text.lower()))

        scored = []
        for idx, sentence in enumerate(sentences):
            words = re.findall(r'\b[a-zA-Z]{3,}\b', sentence.lower())
            if not words:
                continue
            freq_score = sum(word_freq.get(w, 0) for w in words) / len(words)
            position_score = 1.0 / (idx + 1) * 3
            length_score = min(len(words) / 20, 1.0)
            tag_bonus = sum(1 for t in doc.tags if t.lower() in sentence.lower()) * 2
            total = freq_score + position_score + length_score + tag_bonus
            scored.append((sentence, total, idx))

        return scored
