import pytest


def test_search_by_title(service, sample_docs):
    results = service.search_docs("Python")
    assert len(results) >= 1


def test_search_by_content(service, sample_docs):
    results = service.search_docs("roadmap")
    assert len(results) >= 1


def test_search_by_tag(service, sample_docs):
    results = service.search_docs("docker")
    assert len(results) >= 1


def test_search_no_results(service, sample_docs):
    results = service.search_docs("zzzznonexistent")
    assert len(results) == 0


def test_search_limit(service, sample_docs):
    results = service.search_docs("test", limit=2)
    assert len(results) <= 2


def test_index_stats(service, sample_docs):
    stats = service.search.get_index_stats()
    assert stats["doc_count"] >= 5
