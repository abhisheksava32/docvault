from datetime import datetime, timedelta
from collections import defaultdict, Counter
from docvault.core.models import Document, DocType, DocStatus
from docvault.storage.database import VaultDB
from docvault.utils.text import extract_keywords, word_count


class VaultAnalytics:
    def __init__(self, db: VaultDB):
        self.db = db

    def writing_stats(self) -> dict:
        docs = self.db.list_docs(limit=10000)
        if not docs:
            return {"total_docs": 0}

        total_words = sum(d.word_count for d in docs)
        avg_words = total_words / len(docs) if docs else 0

        by_type = defaultdict(int)
        by_status = defaultdict(int)
        by_month = defaultdict(int)
        words_by_month = defaultdict(int)

        for doc in docs:
            by_type[doc.doc_type.value] += 1
            by_status[doc.status.value] += 1
            month_key = doc.created_at.strftime("%Y-%m")
            by_month[month_key] += 1
            words_by_month[month_key] += doc.word_count

        longest = max(docs, key=lambda d: d.word_count)
        shortest = min(docs, key=lambda d: d.word_count) if docs else None

        return {
            "total_docs": len(docs),
            "total_words": total_words,
            "avg_words_per_doc": round(avg_words, 1),
            "longest_doc": {"title": longest.title, "words": longest.word_count},
            "shortest_doc": {"title": shortest.title, "words": shortest.word_count} if shortest else None,
            "by_type": dict(by_type),
            "by_status": dict(by_status),
            "docs_by_month": dict(sorted(by_month.items())),
            "words_by_month": dict(sorted(words_by_month.items())),
        }

    def tag_analysis(self) -> dict:
        docs = self.db.list_docs(limit=10000)
        tag_counter = Counter()
        tag_cooccurrence = defaultdict(lambda: defaultdict(int))
        untagged = 0

        for doc in docs:
            if not doc.tags:
                untagged += 1
                continue
            for tag in doc.tags:
                tag_counter[tag] += 1
            for i, tag1 in enumerate(doc.tags):
                for tag2 in doc.tags[i + 1:]:
                    tag_cooccurrence[tag1][tag2] += 1
                    tag_cooccurrence[tag2][tag1] += 1

        top_pairs = []
        seen = set()
        for tag1, related in tag_cooccurrence.items():
            for tag2, count in related.items():
                pair = tuple(sorted([tag1, tag2]))
                if pair not in seen:
                    seen.add(pair)
                    top_pairs.append({"tags": list(pair), "count": count})
        top_pairs.sort(key=lambda x: x["count"], reverse=True)

        return {
            "total_tags": len(tag_counter),
            "most_used": tag_counter.most_common(10),
            "least_used": tag_counter.most_common()[-5:] if len(tag_counter) >= 5 else [],
            "untagged_docs": untagged,
            "top_co_occurring": top_pairs[:10],
            "avg_tags_per_doc": round(sum(len(d.tags) for d in docs) / max(len(docs), 1), 1),
        }

    def folder_analysis(self) -> dict:
        docs = self.db.list_docs(limit=10000)
        folder_stats = defaultdict(lambda: {"count": 0, "words": 0})
        no_folder = 0

        for doc in docs:
            if not doc.folder:
                no_folder += 1
            else:
                folder_stats[doc.folder]["count"] += 1
                folder_stats[doc.folder]["words"] += doc.word_count

        return {
            "total_folders": len(folder_stats),
            "unfiled_docs": no_folder,
            "folders": [
                {"path": path, "doc_count": data["count"], "total_words": data["words"]}
                for path, data in sorted(folder_stats.items(), key=lambda x: x[1]["count"], reverse=True)
            ],
        }

    def activity_timeline(self, days: int = 30) -> list[dict]:
        docs = self.db.list_docs(limit=10000)
        now = datetime.utcnow()
        cutoff = now - timedelta(days=days)

        daily = defaultdict(lambda: {"created": 0, "updated": 0, "words_added": 0})

        for doc in docs:
            if doc.created_at >= cutoff:
                day_key = doc.created_at.strftime("%Y-%m-%d")
                daily[day_key]["created"] += 1
                daily[day_key]["words_added"] += doc.word_count
            if doc.updated_at >= cutoff and doc.updated_at != doc.created_at:
                day_key = doc.updated_at.strftime("%Y-%m-%d")
                daily[day_key]["updated"] += 1

        timeline = []
        current = cutoff
        while current <= now:
            day_key = current.strftime("%Y-%m-%d")
            data = daily.get(day_key, {"created": 0, "updated": 0, "words_added": 0})
            timeline.append({"date": day_key, **data})
            current += timedelta(days=1)

        return timeline

    def content_analysis(self, limit: int = 50) -> dict:
        docs = self.db.list_docs(limit=limit, sort_by="updated_at")

        all_text = " ".join(d.content for d in docs if d.content)
        keywords = extract_keywords(all_text, top_n=20)

        avg_reading = sum(d.reading_time_min for d in docs) / max(len(docs), 1)

        type_words = defaultdict(list)
        for doc in docs:
            type_words[doc.doc_type.value].append(doc.word_count)

        type_avg = {}
        for dtype, counts in type_words.items():
            type_avg[dtype] = round(sum(counts) / len(counts), 1)

        return {
            "top_keywords": keywords,
            "avg_reading_time_min": round(avg_reading, 1),
            "avg_words_by_type": type_avg,
            "analyzed_docs": len(docs),
        }

    def generate_report(self) -> dict:
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "writing": self.writing_stats(),
            "tags": self.tag_analysis(),
            "folders": self.folder_analysis(),
            "content": self.content_analysis(),
        }
