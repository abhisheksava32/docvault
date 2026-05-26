import json
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from docvault.core.models import Document
from docvault.utils.text import word_count, extract_keywords
from docvault.utils.statistics import mean, median, std_dev, trend_direction


class ReportGenerator:
    def __init__(self, docs):
        self.docs = docs

    def overview_report(self):
        if not self.docs:
            return {"empty": True}

        word_counts = [d.word_count for d in self.docs]
        created_dates = [d.created_at for d in self.docs]
        
        type_dist = Counter(d.doc_type.value for d in self.docs)
        status_dist = Counter(d.status.value for d in self.docs)
        
        all_tags = []
        for d in self.docs:
            all_tags.extend(d.tags)
        tag_dist = Counter(all_tags)
        
        folder_dist = Counter(d.folder or "unfiled" for d in self.docs)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "total_documents": len(self.docs),
            "total_words": sum(word_counts),
            "avg_words": round(mean(word_counts), 1),
            "median_words": median(word_counts),
            "std_dev_words": round(std_dev(word_counts), 1),
            "longest": max(word_counts) if word_counts else 0,
            "shortest": min(word_counts) if word_counts else 0,
            "by_type": dict(type_dist),
            "by_status": dict(status_dist),
            "top_tags": tag_dist.most_common(15),
            "by_folder": dict(folder_dist.most_common(10)),
            "date_range": {
                "first": min(created_dates).isoformat() if created_dates else None,
                "last": max(created_dates).isoformat() if created_dates else None,
            },
        }

    def writing_velocity_report(self, days=90):
        now = datetime.utcnow()
        cutoff = now - timedelta(days=days)
        
        daily_words = defaultdict(int)
        daily_docs = defaultdict(int)
        
        for doc in self.docs:
            if doc.created_at >= cutoff:
                day = doc.created_at.strftime("%Y-%m-%d")
                daily_words[day] += doc.word_count
                daily_docs[day] += 1

        word_values = list(daily_words.values()) if daily_words else [0]
        doc_values = list(daily_docs.values()) if daily_docs else [0]

        return {
            "period_days": days,
            "active_days": len(daily_words),
            "total_words_written": sum(word_values),
            "avg_words_per_active_day": round(mean(word_values), 1),
            "max_words_in_day": max(word_values) if word_values else 0,
            "docs_created": sum(doc_values),
            "avg_docs_per_active_day": round(mean(doc_values), 1),
            "word_trend": trend_direction(word_values),
            "daily_breakdown": [
                {"date": d, "words": w, "docs": daily_docs.get(d, 0)}
                for d, w in sorted(daily_words.items())
            ],
        }

    def content_quality_report(self):
        quality_scores = []
        
        for doc in self.docs:
            score = 0
            factors = []
            
            if doc.word_count >= 100:
                score += 20
                factors.append("sufficient length")
            elif doc.word_count >= 50:
                score += 10
            
            if doc.tags:
                score += 15
                factors.append("tagged")
            
            if doc.folder:
                score += 10
                factors.append("organized in folder")
            
            if doc.content:
                import re
                headings = len(re.findall(r'^#{1,6}\s', doc.content, re.MULTILINE))
                if headings >= 2:
                    score += 15
                    factors.append("structured with headings")
                
                links = len(re.findall(r'\[.*?\]\(.*?\)', doc.content))
                if links > 0:
                    score += 10
                    factors.append("contains links")
                
                code_blocks = len(re.findall(r'```', doc.content))
                if code_blocks >= 2:
                    score += 10
                    factors.append("includes code")
                
                lists = len(re.findall(r'^\s*[-*]\s', doc.content, re.MULTILINE))
                if lists >= 3:
                    score += 10
                    factors.append("uses lists")
            
            if doc.status.value == "published":
                score += 10
                factors.append("published")
            
            score = min(score, 100)
            quality_scores.append({
                "id": doc.id,
                "title": doc.title,
                "score": score,
                "factors": factors,
                "word_count": doc.word_count,
            })

        quality_scores.sort(key=lambda x: x["score"], reverse=True)
        scores = [q["score"] for q in quality_scores]

        return {
            "avg_quality_score": round(mean(scores), 1) if scores else 0,
            "median_quality_score": median(scores) if scores else 0,
            "high_quality": len([s for s in scores if s >= 70]),
            "medium_quality": len([s for s in scores if 40 <= s < 70]),
            "low_quality": len([s for s in scores if s < 40]),
            "top_docs": quality_scores[:10],
            "needs_improvement": quality_scores[-5:] if len(quality_scores) > 5 else [],
        }

    def tag_analysis_report(self):
        tag_docs = defaultdict(list)
        tag_words = defaultdict(int)
        
        for doc in self.docs:
            for tag in doc.tags:
                tag_docs[tag].append(doc.id)
                tag_words[tag] += doc.word_count
        
        co_occurrence = defaultdict(lambda: defaultdict(int))
        for doc in self.docs:
            for i, t1 in enumerate(doc.tags):
                for t2 in doc.tags[i + 1:]:
                    co_occurrence[t1][t2] += 1
                    co_occurrence[t2][t1] += 1
        
        top_pairs = []
        seen = set()
        for t1, related in co_occurrence.items():
            for t2, count in related.items():
                pair = tuple(sorted([t1, t2]))
                if pair not in seen and count >= 2:
                    seen.add(pair)
                    top_pairs.append({"tags": list(pair), "count": count})
        top_pairs.sort(key=lambda x: x["count"], reverse=True)
        
        untagged = [d for d in self.docs if not d.tags]
        
        return {
            "total_unique_tags": len(tag_docs),
            "most_used": sorted(
                [{"tag": t, "doc_count": len(ids), "total_words": tag_words[t]}
                 for t, ids in tag_docs.items()],
                key=lambda x: x["doc_count"], reverse=True
            )[:15],
            "rarely_used": sorted(
                [{"tag": t, "doc_count": len(ids)} for t, ids in tag_docs.items() if len(ids) == 1],
                key=lambda x: x["tag"]
            ),
            "co_occurring_pairs": top_pairs[:10],
            "untagged_count": len(untagged),
            "avg_tags_per_doc": round(sum(len(d.tags) for d in self.docs) / max(len(self.docs), 1), 1),
        }

    def full_report(self):
        return {
            "overview": self.overview_report(),
            "velocity": self.writing_velocity_report(),
            "quality": self.content_quality_report(),
            "tags": self.tag_analysis_report(),
        }

    def to_markdown(self):
        report = self.full_report()
        ov = report["overview"]
        vel = report["velocity"]
        qual = report["quality"]
        
        lines = [
            f"# Vault Report",
            f"",
            f"Generated: {ov.get('generated_at', 'N/A')}",
            f"",
            f"## Overview",
            f"",
            f"- Total documents: {ov['total_documents']}",
            f"- Total words: {ov['total_words']:,}",
            f"- Average words/doc: {ov['avg_words']}",
            f"- Longest document: {ov['longest']} words",
            f"",
            f"### By Type",
            f"",
        ]
        
        for dtype, count in ov.get("by_type", {}).items():
            lines.append(f"- {dtype}: {count}")
        
        lines.extend([
            f"",
            f"## Writing Velocity",
            f"",
            f"- Active days (last {vel['period_days']}d): {vel['active_days']}",
            f"- Words written: {vel['total_words_written']:,}",
            f"- Trend: {vel['word_trend']}",
            f"",
            f"## Quality",
            f"",
            f"- Avg quality score: {qual['avg_quality_score']}/100",
            f"- High quality: {qual['high_quality']}",
            f"- Needs improvement: {qual['low_quality']}",
        ])
        
        return "\n".join(lines)
