import pytest
from docvault.core.pipeline import (
    ValidationPipeline, PipelineStep, PipelineResult, StepStatus,
    validate_title_not_empty, validate_content_length, validate_tags_format,
    validate_markdown_structure, validate_content_quality, validate_no_broken_links,
    create_default_pipeline, run_validation,
)
from docvault.core.models import Document, DocType


def _doc(title="Test", content="", tags=None, folder=""):
    return Document(title=title, content=content, tags=tags or [], folder=folder)


class TestValidators:
    def test_title_valid(self):
        r = validate_title_not_empty(_doc("Good Title"))
        assert r["valid"]

    def test_title_empty(self):
        r = validate_title_not_empty(_doc(""))
        assert not r["valid"]

    def test_content_ok(self):
        r = validate_content_length(_doc(content="word " * 20))
        assert r["valid"]

    def test_content_too_short(self):
        r = validate_content_length(_doc(content="short"))
        assert not r["valid"]

    def test_tags_valid(self):
        r = validate_tags_format(_doc(tags=["python", "api-design"]))
        assert r["valid"]

    def test_tags_invalid(self):
        r = validate_tags_format(_doc(tags=["ok", "@invalid!"]))
        assert not r["valid"]

    def test_tags_too_many(self):
        r = validate_tags_format(_doc(tags=[f"t{i}" for i in range(25)]))
        assert not r["valid"]

    def test_markdown_valid(self):
        r = validate_markdown_structure(_doc(content="# H1\n\n## H2\n\nText"))
        assert r["valid"]

    def test_markdown_unclosed_code(self):
        r = validate_markdown_structure(_doc(content="```python\ncode"))
        assert not r["valid"]

    def test_quality_high(self):
        content = "# Title\n\n## Section\n\nSome text with details.\n\n- item 1\n- item 2\n- item 3\n\n[link](url)\n\n```py\ncode\n```\n\nMore " + "words " * 30
        r = validate_content_quality(_doc(content=content, tags=["test"], folder="docs"))
        assert r["valid"]
        assert r["score"] >= 50

    def test_quality_low(self):
        r = validate_content_quality(_doc(content="meh"))
        assert r["score"] < 30

    def test_links_valid(self):
        r = validate_no_broken_links(_doc(content="[Google](https://google.com) and [local](#section)"))
        assert r["valid"]

    def test_links_broken(self):
        r = validate_no_broken_links(_doc(content="[broken](relative/path.md)"))
        assert not r["valid"]


class TestPipeline:
    def test_all_pass(self):
        content = "# Hello\n\n" + "word " * 50
        doc = _doc("Valid Doc", content, tags=["test"])
        result = run_validation(doc)
        assert result.passed

    def test_empty_title_fails(self):
        result = run_validation(_doc("", "word " * 50))
        assert not result.passed
        assert result.steps[0].status == StepStatus.FAILED

    def test_short_content_fails(self):
        result = run_validation(_doc("Title", "short"))
        assert not result.passed

    def test_skips_after_required_failure(self):
        result = run_validation(_doc("", ""))
        skipped = [s for s in result.steps if s.status == StepStatus.SKIPPED]
        assert len(skipped) > 0

    def test_result_to_dict(self):
        result = run_validation(_doc("Title", "word " * 50))
        d = result.to_dict()
        assert "passed" in d
        assert "steps" in d
        assert "total_duration_ms" in d

    def test_custom_pipeline(self):
        p = ValidationPipeline()
        p.add_step("always_pass", lambda doc: True)
        p.add_step("always_fail", lambda doc: False, required=False)
        result = p.run(_doc())
        assert result.passed

    def test_exception_handling(self):
        p = ValidationPipeline()
        p.add_step("crasher", lambda doc: 1 / 0, required=False)
        result = p.run(_doc())
        assert result.steps[0].status == StepStatus.FAILED
        assert "division" in result.steps[0].error
