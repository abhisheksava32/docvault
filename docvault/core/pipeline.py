import re
import os
import json
import logging
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
from docvault.core.models import Document, DocType, DocStatus
from docvault.utils.text import word_count, extract_keywords, strip_markdown
from docvault.utils.dates import format_date

logger = logging.getLogger(__name__)


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PipelineStep:
    name: str
    description: str = ""
    status: StepStatus = StepStatus.PENDING
    error: str = ""
    result: dict = field(default_factory=dict)
    duration_ms: float = 0

    def to_dict(self):
        return {
            "name": self.name, "status": self.status.value,
            "error": self.error, "result": self.result,
            "duration_ms": round(self.duration_ms, 2),
        }


@dataclass
class PipelineResult:
    steps: list[PipelineStep] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    doc_id: str = ""

    @property
    def passed(self):
        return all(s.status in (StepStatus.PASSED, StepStatus.SKIPPED) for s in self.steps)

    @property
    def total_duration_ms(self):
        return sum(s.duration_ms for s in self.steps)

    def to_dict(self):
        return {
            "passed": self.passed,
            "doc_id": self.doc_id,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "steps": [s.to_dict() for s in self.steps],
        }


class ValidationPipeline:
    def __init__(self):
        self._steps = []

    def add_step(self, name, validator_fn, description="", required=True):
        self._steps.append({
            "name": name,
            "fn": validator_fn,
            "description": description,
            "required": required,
        })

    def run(self, doc):
        import time
        result = PipelineResult(doc_id=doc.id)

        for step_def in self._steps:
            step = PipelineStep(name=step_def["name"], description=step_def["description"])
            result.steps.append(step)

            step.status = StepStatus.RUNNING
            start = time.time()

            try:
                outcome = step_def["fn"](doc)
                step.duration_ms = (time.time() - start) * 1000

                if isinstance(outcome, dict):
                    step.result = outcome
                    step.status = StepStatus.PASSED if outcome.get("valid", True) else StepStatus.FAILED
                    if not outcome.get("valid", True):
                        step.error = outcome.get("error", "validation failed")
                elif isinstance(outcome, bool):
                    step.status = StepStatus.PASSED if outcome else StepStatus.FAILED
                elif outcome is None:
                    step.status = StepStatus.PASSED
                else:
                    step.status = StepStatus.PASSED
                    step.result = {"output": str(outcome)}

            except Exception as e:
                step.duration_ms = (time.time() - start) * 1000
                step.status = StepStatus.FAILED
                step.error = str(e)

            if step.status == StepStatus.FAILED and step_def["required"]:
                for remaining in self._steps[self._steps.index(step_def) + 1:]:
                    skip_step = PipelineStep(name=remaining["name"], status=StepStatus.SKIPPED)
                    result.steps.append(skip_step)
                break

        result.completed_at = datetime.utcnow()
        return result


def validate_title_not_empty(doc):
    if not doc.title or not doc.title.strip():
        return {"valid": False, "error": "title is empty"}
    return {"valid": True, "title_length": len(doc.title)}


def validate_content_length(doc, min_words=10, max_words=50000):
    wc = word_count(doc.content)
    if wc < min_words:
        return {"valid": False, "error": f"content too short ({wc} words, min {min_words})"}
    if wc > max_words:
        return {"valid": False, "error": f"content too long ({wc} words, max {max_words})"}
    return {"valid": True, "word_count": wc}


def validate_tags_format(doc):
    issues = []
    for tag in doc.tags:
        if len(tag) > 50:
            issues.append(f"tag too long: {tag[:20]}...")
        if not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9\-_]*$', tag):
            issues.append(f"invalid tag format: {tag}")
    if len(doc.tags) > 20:
        issues.append("too many tags (max 20)")

    if issues:
        return {"valid": False, "error": "; ".join(issues)}
    return {"valid": True, "tag_count": len(doc.tags)}


def validate_no_broken_links(doc):
    links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', doc.content)
    broken = []
    for text, url in links:
        if url.startswith("doc:"):
            continue
        if not url.startswith(("http://", "https://", "#", "/")):
            broken.append({"text": text, "url": url})

    if broken:
        return {"valid": False, "error": f"{len(broken)} broken links", "broken": broken[:5]}
    return {"valid": True, "link_count": len(links)}


def validate_markdown_structure(doc):
    if not doc.content:
        return {"valid": True}

    headings = re.findall(r'^(#{1,6})\s+(.+)$', doc.content, re.MULTILINE)
    unclosed_code = doc.content.count('```') % 2 != 0

    issues = []
    if unclosed_code:
        issues.append("unclosed code block (odd number of ```)")

    prev_level = 0
    for hashes, text in headings:
        level = len(hashes)
        if prev_level > 0 and level > prev_level + 1:
            issues.append(f"heading level skip: h{prev_level} to h{level}")
        prev_level = level

    if issues:
        return {"valid": False, "error": "; ".join(issues)}
    return {"valid": True, "heading_count": len(headings)}


def validate_content_quality(doc):
    if not doc.content:
        return {"valid": True, "score": 0}

    score = 0
    factors = []

    wc = word_count(doc.content)
    if wc >= 50:
        score += 20
        factors.append("sufficient length")

    headings = len(re.findall(r'^#{1,6}\s', doc.content, re.MULTILINE))
    if headings >= 2:
        score += 15
        factors.append("structured headings")

    if doc.tags:
        score += 10
        factors.append("has tags")

    links = len(re.findall(r'\[.*?\]\(.*?\)', doc.content))
    if links > 0:
        score += 10
        factors.append("contains links")

    code_blocks = doc.content.count('```')
    if code_blocks >= 2:
        score += 10
        factors.append("includes code")

    lists = len(re.findall(r'^\s*[-*]\s', doc.content, re.MULTILINE))
    if lists >= 3:
        score += 10
        factors.append("uses lists")

    paragraphs = len(re.findall(r'\n\n', doc.content)) + 1
    if paragraphs >= 3:
        score += 10
        factors.append("multiple paragraphs")

    if doc.folder:
        score += 5
        factors.append("organized")

    score = min(score, 100)

    threshold = 30
    return {
        "valid": score >= threshold,
        "score": score,
        "factors": factors,
        "error": f"quality score {score} below threshold {threshold}" if score < threshold else "",
    }


def create_default_pipeline():
    pipeline = ValidationPipeline()
    pipeline.add_step("title_check", validate_title_not_empty, "Verify title is not empty")
    pipeline.add_step("content_length", validate_content_length, "Check word count bounds")
    pipeline.add_step("tags_format", validate_tags_format, "Validate tag format", required=False)
    pipeline.add_step("markdown_structure", validate_markdown_structure, "Check markdown validity", required=False)
    pipeline.add_step("content_quality", validate_content_quality, "Assess content quality", required=False)
    pipeline.add_step("link_check", validate_no_broken_links, "Check for broken links", required=False)
    return pipeline


def run_validation(doc):
    pipeline = create_default_pipeline()
    return pipeline.run(doc)


class PublishPipeline:
    def __init__(self, service):
        self.service = service

    def publish(self, doc_id):
        doc = self.service.get_doc(doc_id)
        if not doc:
            return {"error": "document not found"}

        result = run_validation(doc)
        if not result.passed:
            failed_steps = [s.name for s in result.steps if s.status == StepStatus.FAILED]
            return {
                "published": False,
                "reason": f"validation failed: {', '.join(failed_steps)}",
                "details": result.to_dict(),
            }

        self.service.update_doc(doc_id, status="published")
        return {
            "published": True,
            "doc_id": doc_id,
            "validation": result.to_dict(),
        }

    def bulk_publish(self, doc_ids):
        results = {"published": 0, "failed": 0, "errors": []}
        for doc_id in doc_ids:
            outcome = self.publish(doc_id)
            if outcome.get("published"):
                results["published"] += 1
            else:
                results["failed"] += 1
                results["errors"].append({
                    "doc_id": doc_id,
                    "reason": outcome.get("reason", "unknown"),
                })
        return results
