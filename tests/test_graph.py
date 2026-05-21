import pytest
from docvault.core.graph import DocGraph
from docvault.core.models import DocLink


def test_add_nodes():
    g = DocGraph()
    g.add_node("a")
    g.add_node("b")
    assert g.get_stats()["nodes"] == 2


def test_add_edges():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("a", "c")
    assert g.get_outgoing("a") == ["b", "c"] or set(g.get_outgoing("a")) == {"b", "c"}
    assert g.get_incoming("b") == ["a"]


def test_neighbors():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("c", "a")
    neighbors = set(g.get_neighbors("a"))
    assert "b" in neighbors
    assert "c" in neighbors


def test_find_path():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    g.add_edge("c", "d")
    path = g.find_path("a", "d")
    assert path == ["a", "b", "c", "d"]


def test_find_path_no_path():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_node("c")
    path = g.find_path("a", "c")
    assert path == []


def test_clusters():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    g.add_node("d")
    g.add_edge("e", "f")
    clusters = g.find_clusters()
    assert len(clusters) == 3


def test_hub_nodes():
    g = DocGraph()
    g.add_edge("hub", "a")
    g.add_edge("hub", "b")
    g.add_edge("hub", "c")
    g.add_edge("d", "hub")
    hubs = g.get_hub_nodes(1)
    assert hubs[0][0] == "hub"


def test_orphans():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_node("c")
    orphans = g.get_orphan_nodes()
    assert "c" in orphans


def test_detect_cycles():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    g.add_edge("c", "a")
    cycles = g.detect_cycles()
    assert len(cycles) >= 1


def test_no_cycles():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    cycles = g.detect_cycles()
    assert len(cycles) == 0


def test_from_links():
    links = [
        DocLink(source_id="a", target_id="b"),
        DocLink(source_id="b", target_id="c"),
    ]
    g = DocGraph.from_links(links, ["a", "b", "c", "d"])
    assert g.get_stats()["nodes"] == 4
    assert g.get_stats()["edges"] == 2


def test_remove_node():
    g = DocGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    g.remove_node("b")
    assert "b" not in g.get_outgoing("a")
    assert g.get_stats()["nodes"] == 2
