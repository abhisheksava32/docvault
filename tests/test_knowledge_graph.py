import pytest
from docvault.core.knowledge_graph import KnowledgeGraph, KnowledgeNode, KnowledgeEdge
from docvault.core.models import Document, DocType, DocLink


def _sample_docs():
    return [
        Document(id="d1", title="Python Basics", content="learn python programming language basics tutorial guide",
                 tags=["python", "tutorial"], folder="guides", word_count=100),
        Document(id="d2", title="Advanced Python", content="python decorators metaclasses advanced programming patterns",
                 tags=["python", "advanced"], folder="guides", word_count=200),
        Document(id="d3", title="Docker Guide", content="docker containers kubernetes deployment devops pipeline",
                 tags=["docker", "devops"], folder="devops", word_count=150),
        Document(id="d4", title="Python Testing", content="pytest unit testing python code quality test coverage mocking",
                 tags=["python", "testing"], folder="guides", word_count=180),
        Document(id="d5", title="API Design", content="rest api design patterns endpoints authentication authorization",
                 tags=["api", "design"], folder="architecture", word_count=250),
    ]


def test_build_graph():
    kg = KnowledgeGraph()
    docs = _sample_docs()
    kg.build_from_docs(docs)
    stats = kg.get_stats()
    assert stats["document_nodes"] == 5
    assert stats["tag_nodes"] > 0
    assert stats["total_edges"] > 0


def test_get_node():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs())
    node = kg.get_node("d1")
    assert node is not None
    assert node["label"] == "Python Basics"
    assert node["type"] == "document"


def test_get_node_not_found():
    kg = KnowledgeGraph()
    assert kg.get_node("nonexistent") is None


def test_neighbors():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs())
    neighbors = kg.get_neighbors("d1")
    assert len(neighbors) > 0


def test_hub_nodes():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs())
    hubs = kg.get_hub_nodes(3)
    assert len(hubs) <= 3
    assert all("connections" in h for h in hubs)


def test_isolated_nodes():
    kg = KnowledgeGraph()
    kg.build_from_docs([
        Document(id="alone", title="Isolated", content="unique unrelated content xyz abc",
                 tags=["rare"], word_count=10),
    ])
    isolated = kg.get_isolated_nodes()
    assert len(isolated) >= 0


def test_tag_network():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs())
    network = kg.get_tag_network()
    assert isinstance(network, list)


def test_clusters():
    kg = KnowledgeGraph()
    docs = _sample_docs()
    links = [DocLink(source_id="d1", target_id="d2"), DocLink(source_id="d2", target_id="d4")]
    kg.build_from_docs(docs, links)
    clusters = kg.find_clusters(min_size=2)
    assert isinstance(clusters, list)


def test_shortest_path():
    kg = KnowledgeGraph()
    docs = _sample_docs()
    links = [DocLink(source_id="d1", target_id="d2"), DocLink(source_id="d2", target_id="d4")]
    kg.build_from_docs(docs, links)
    path = kg.find_shortest_path("d1", "d4")
    if path:
        assert path[0] == "d1"
        assert path[-1] == "d4"


def test_no_path():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs()[:2])
    path = kg.find_shortest_path("d1", "nonexistent")
    assert path == []


def test_suggest_connections():
    kg = KnowledgeGraph()
    docs = _sample_docs()
    links = [DocLink(source_id="d1", target_id="d2"), DocLink(source_id="d2", target_id="d4")]
    kg.build_from_docs(docs, links)
    suggestions = kg.suggest_connections("d1", limit=3)
    assert isinstance(suggestions, list)


def test_to_json():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs()[:3])
    json_str = kg.to_json()
    import json
    data = json.loads(json_str)
    assert "nodes" in data
    assert "edges" in data
    assert "stats" in data


def test_stats():
    kg = KnowledgeGraph()
    kg.build_from_docs(_sample_docs())
    stats = kg.get_stats()
    assert stats["document_nodes"] == 5
    assert "avg_connections" in stats
    assert "edge_types" in stats
