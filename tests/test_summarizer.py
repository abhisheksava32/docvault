from docvault.core.summarizer import DocSummarizer
from docvault.core.models import Document, DocType


def _make_doc(content="", title="Test", tags=None):
    return Document(title=title, content=content, tags=tags or [])


def test_summarize_short():
    s = DocSummarizer()
    doc = _make_doc("Short sentence here.")
    result = s.summarize(doc, max_sentences=3)
    assert "Short" in result


def test_summarize_long():
    s = DocSummarizer()
    content = ". ".join([f"This is sentence number {i} with enough words to count" for i in range(20)])
    doc = _make_doc(content)
    result = s.summarize(doc, max_sentences=3)
    assert len(result) < len(content)


def test_summarize_empty():
    s = DocSummarizer()
    assert s.summarize(_make_doc("")) == ""


def test_generate_abstract():
    s = DocSummarizer()
    content = "# Introduction\n\nThis is about python programming. Python is great for data science.\n\n## Details\n\nMore info here. Testing is important.\n\n- [ ] write tests\n- [x] setup ci"
    doc = _make_doc(content, tags=["python"])
    abstract = s.generate_abstract(doc)
    assert abstract["summary"]
    assert len(abstract["keywords"]) > 0
    assert abstract["has_todos"]
    assert abstract["todos_pending"] == 1
    assert abstract["todos_done"] == 1


def test_compare_similar():
    s = DocSummarizer()
    d1 = _make_doc("python programming tutorial for beginners learning python basics step by step guide")
    d2 = _make_doc("python tutorial for beginners learn python programming from scratch complete guide")
    result = s.compare_docs(d1, d2)
    assert result["similarity"] > 20
    assert len(result["common_keywords"]) > 0


def test_compare_different():
    s = DocSummarizer()
    d1 = _make_doc("python programming tutorial basics")
    d2 = _make_doc("cooking recipe chocolate cake baking instructions oven temperature")
    result = s.compare_docs(d1, d2)
    assert result["similarity"] < 20


def test_suggest_related():
    s = DocSummarizer()
    target = _make_doc("python testing with pytest unit tests", tags=["python", "testing"])
    candidates = [
        _make_doc("python tutorial programming basics introduction", title="Python Intro", tags=["python"]),
        _make_doc("javascript react frontend components", title="React Guide", tags=["javascript"]),
        _make_doc("python pytest fixtures mocking unit testing", title="Pytest Tips", tags=["python", "testing"]),
    ]
    related = s.suggest_related(target, candidates, limit=3)
    assert len(related) >= 1
    titles = [r["title"] for r in related]
    assert "Pytest Tips" in titles


def test_extract_action_items():
    s = DocSummarizer()
    content = "- [ ] finish the report by friday\n- [x] send email to team\nTODO: review pull requests\nsome normal text"
    doc = _make_doc(content)
    items = s.extract_action_items(doc)
    assert len(items) >= 3
    pending = [i for i in items if i["status"] == "pending"]
    done = [i for i in items if i["status"] == "done"]
    assert len(pending) >= 2
    assert len(done) >= 1


def test_generate_outline():
    s = DocSummarizer()
    content = "# Chapter 1\n\nIntro.\n\n## Section A\n\nDetails.\n\n## Section B\n\nMore details.\n\n### Subsection\n\nDeep."
    doc = _make_doc(content)
    outline = s.generate_outline(doc)
    assert len(outline) == 4
    assert outline[0]["level"] == 1
    assert outline[0]["text"] == "Chapter 1"


def test_outline_no_headings():
    s = DocSummarizer()
    content = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
    doc = _make_doc(content)
    outline = s.generate_outline(doc)
    assert len(outline) >= 1
