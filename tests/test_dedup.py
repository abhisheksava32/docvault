from docvault.core.dedup import DuplicateDetector, DuplicateGroup
from docvault.core.models import Document


def _docs():
    return [
        Document(id="d1", title="Python Guide", content="learn python programming language basics tutorial"),
        Document(id="d2", title="Python Guide", content="learn python programming language basics tutorial"),
        Document(id="d3", title="Docker Setup", content="docker containers kubernetes deployment devops"),
        Document(id="d4", title="Python Tutorial", content="learn python programming basics with examples"),
        Document(id="d5", title="Cooking Recipes", content="chocolate cake baking oven sugar flour eggs butter"),
    ]


def test_find_exact():
    dd = DuplicateDetector()
    dups = dd.find_exact_duplicates(_docs())
    assert len(dups) >= 1
    assert dups[0].match_type == "exact"
    assert dups[0].similarity == 1.0


def test_find_near():
    dd = DuplicateDetector(similarity_threshold=0.5)
    dups = dd.find_near_duplicates(_docs())
    found_python = any(
        any("Python" in d["title"] for d in dup.documents)
        for dup in dups
    )
    assert found_python


def test_find_title_dups():
    dd = DuplicateDetector()
    dups = dd.find_title_duplicates(_docs())
    assert len(dups) >= 1


def test_find_all():
    dd = DuplicateDetector()
    dups = dd.find_all_duplicates(_docs())
    assert len(dups) >= 1


def test_no_duplicates():
    docs = [
        Document(id="a", title="Unique A", content="completely different content here"),
        Document(id="b", title="Unique B", content="another totally distinct document text"),
    ]
    dd = DuplicateDetector(similarity_threshold=0.8)
    exact = dd.find_exact_duplicates(docs)
    assert len(exact) == 0


def test_report():
    dd = DuplicateDetector()
    report = dd.generate_report(_docs())
    assert report["total_documents"] == 5
    assert report["duplicate_groups"] >= 1
    assert report["affected_documents"] >= 2


def test_suggest_merges():
    dd = DuplicateDetector()
    suggestions = dd.suggest_merges(_docs())
    assert len(suggestions) >= 1
    assert suggestions[0]["action"] == "merge"
    assert "keep" in suggestions[0]


def test_empty_docs():
    dd = DuplicateDetector()
    assert dd.find_exact_duplicates([]) == []
    assert dd.find_near_duplicates([]) == []


def test_single_doc():
    dd = DuplicateDetector()
    docs = [Document(id="solo", title="Solo", content="only one doc")]
    assert dd.find_exact_duplicates(docs) == []
