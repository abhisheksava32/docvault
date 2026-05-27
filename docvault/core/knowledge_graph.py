import re
import json
from collections import defaultdict, Counter
from datetime import datetime
from dataclasses import dataclass, field
from docvault.core.models import Document, DocLink
from docvault.utils.text import extract_keywords


@dataclass
class KnowledgeNode:
    id: str
    label: str
    node_type: str = "document"
    weight: float = 1.0
    properties: dict = field(default_factory=dict)
    connections: int = 0


@dataclass
class KnowledgeEdge:
    source: str
    target: str
    edge_type: str = "reference"
    weight: float = 1.0
    label: str = ""


class KnowledgeGraph:
    def __init__(self):
        self._nodes = {}
        self._edges = []
        self._adjacency = defaultdict(list)
        self._reverse_adj = defaultdict(list)
        self._tag_nodes = {}
        self._keyword_nodes = {}

    def add_document_node(self, doc):
        node = KnowledgeNode(
            id=doc.id,
            label=doc.title,
            node_type="document",
            weight=max(1, doc.word_count / 100),
            properties={
                "type": doc.doc_type.value,
                "status": doc.status.value,
                "tags": doc.tags,
                "folder": doc.folder,
                "words": doc.word_count,
                "created": doc.created_at.isoformat(),
            },
        )
        self._nodes[doc.id] = node

        for tag in doc.tags:
            tag_id = f"tag:{tag}"
            if tag_id not in self._tag_nodes:
                self._tag_nodes[tag_id] = KnowledgeNode(
                    id=tag_id, label=tag, node_type="tag", weight=0,
                )
                self._nodes[tag_id] = self._tag_nodes[tag_id]
            self._tag_nodes[tag_id].weight += 1

            edge = KnowledgeEdge(
                source=doc.id, target=tag_id,
                edge_type="tagged", label=tag,
            )
            self._edges.append(edge)
            self._adjacency[doc.id].append(tag_id)
            self._reverse_adj[tag_id].append(doc.id)

    def add_content_edges(self, doc, all_docs):
        keywords = extract_keywords(doc.content, top_n=10)
        doc_keywords = set(k[0] for k in keywords)

        for other in all_docs:
            if other.id == doc.id:
                continue
            other_kw = set(k[0] for k in extract_keywords(other.content, top_n=10))
            common = doc_keywords & other_kw
            if len(common) >= 3:
                similarity = len(common) / max(len(doc_keywords | other_kw), 1)
                if similarity >= 0.2:
                    edge = KnowledgeEdge(
                        source=doc.id, target=other.id,
                        edge_type="similar", weight=round(similarity, 3),
                        label=f"shared: {', '.join(list(common)[:3])}",
                    )
                    self._edges.append(edge)
                    self._adjacency[doc.id].append(other.id)

    def add_link_edge(self, link):
        edge = KnowledgeEdge(
            source=link.source_id, target=link.target_id,
            edge_type=link.link_type, label=link.link_text,
        )
        self._edges.append(edge)
        self._adjacency[link.source_id].append(link.target_id)
        self._reverse_adj[link.target_id].append(link.source_id)

    def build_from_docs(self, docs, links=None):
        for doc in docs:
            self.add_document_node(doc)

        for doc in docs:
            self.add_content_edges(doc, docs)

        if links:
            for link in links:
                self.add_link_edge(link)

        for node_id in self._nodes:
            out = len(self._adjacency.get(node_id, []))
            inc = len(self._reverse_adj.get(node_id, []))
            self._nodes[node_id].connections = out + inc

    def get_node(self, node_id):
        node = self._nodes.get(node_id)
        if not node:
            return None
        return {
            "id": node.id,
            "label": node.label,
            "type": node.node_type,
            "weight": node.weight,
            "connections": node.connections,
            "properties": node.properties,
        }

    def get_neighbors(self, node_id, edge_type=None):
        neighbors = []
        for target in self._adjacency.get(node_id, []):
            if target in self._nodes:
                neighbors.append(self.get_node(target))

        for source in self._reverse_adj.get(node_id, []):
            if source in self._nodes and source not in [n["id"] for n in neighbors]:
                neighbors.append(self.get_node(source))

        return neighbors

    def find_shortest_path(self, start, end, max_depth=6):
        if start not in self._nodes or end not in self._nodes:
            return []
        if start == end:
            return [start]

        from collections import deque
        visited = {start}
        queue = deque([(start, [start])])

        while queue:
            current, path = queue.popleft()
            if len(path) > max_depth:
                continue

            all_neighbors = set(self._adjacency.get(current, []))
            all_neighbors |= set(self._reverse_adj.get(current, []))

            for neighbor in all_neighbors:
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return []

    def find_clusters(self, min_size=2):
        visited = set()
        clusters = []

        for node_id in self._nodes:
            if node_id in visited:
                continue
            if self._nodes[node_id].node_type != "document":
                continue

            from collections import deque
            cluster = set()
            queue = deque([node_id])

            while queue:
                current = queue.popleft()
                if current in visited:
                    continue
                if self._nodes.get(current, KnowledgeNode("", "")).node_type != "document":
                    continue
                visited.add(current)
                cluster.add(current)

                for neighbor in self._adjacency.get(current, []):
                    if neighbor not in visited and self._nodes.get(neighbor, KnowledgeNode("", "")).node_type == "document":
                        queue.append(neighbor)
                for neighbor in self._reverse_adj.get(current, []):
                    if neighbor not in visited and self._nodes.get(neighbor, KnowledgeNode("", "")).node_type == "document":
                        queue.append(neighbor)

            if len(cluster) >= min_size:
                cluster_docs = []
                for cid in cluster:
                    node = self._nodes.get(cid)
                    if node:
                        cluster_docs.append({"id": cid, "title": node.label})
                clusters.append({
                    "size": len(cluster),
                    "docs": cluster_docs,
                })

        return sorted(clusters, key=lambda c: c["size"], reverse=True)

    def get_hub_nodes(self, limit=10):
        scored = []
        for node_id, node in self._nodes.items():
            if node.node_type == "document":
                scored.append({
                    "id": node.id,
                    "title": node.label,
                    "connections": node.connections,
                    "weight": node.weight,
                })

        return sorted(scored, key=lambda x: x["connections"], reverse=True)[:limit]

    def get_isolated_nodes(self):
        return [
            {"id": n.id, "title": n.label}
            for n in self._nodes.values()
            if n.node_type == "document" and n.connections == 0
        ]

    def get_tag_network(self):
        tag_pairs = defaultdict(int)
        for node_id, node in self._nodes.items():
            if node.node_type != "document":
                continue
            tags = node.properties.get("tags", [])
            for i, t1 in enumerate(tags):
                for t2 in tags[i + 1:]:
                    pair = tuple(sorted([t1, t2]))
                    tag_pairs[pair] += 1

        network = []
        for (t1, t2), count in sorted(tag_pairs.items(), key=lambda x: x[1], reverse=True):
            if count >= 2:
                network.append({"tags": [t1, t2], "strength": count})

        return network[:20]

    def get_stats(self):
        doc_nodes = sum(1 for n in self._nodes.values() if n.node_type == "document")
        tag_nodes = sum(1 for n in self._nodes.values() if n.node_type == "tag")
        edge_types = Counter(e.edge_type for e in self._edges)

        return {
            "total_nodes": len(self._nodes),
            "document_nodes": doc_nodes,
            "tag_nodes": tag_nodes,
            "total_edges": len(self._edges),
            "edge_types": dict(edge_types),
            "clusters": len(self.find_clusters()),
            "isolated": len(self.get_isolated_nodes()),
            "avg_connections": round(
                sum(n.connections for n in self._nodes.values() if n.node_type == "document") / max(doc_nodes, 1), 1
            ),
        }

    def to_json(self, indent=2):
        data = {
            "nodes": [self.get_node(nid) for nid in self._nodes],
            "edges": [
                {
                    "source": e.source, "target": e.target,
                    "type": e.edge_type, "weight": e.weight, "label": e.label,
                }
                for e in self._edges
            ],
            "stats": self.get_stats(),
        }
        return json.dumps(data, indent=indent, default=str)

    def suggest_connections(self, doc_id, limit=5):
        if doc_id not in self._nodes:
            return []

        connected = set(self._adjacency.get(doc_id, []))
        connected |= set(self._reverse_adj.get(doc_id, []))
        connected.add(doc_id)

        candidates = []
        for neighbor in connected:
            for second_hop in self._adjacency.get(neighbor, []):
                if second_hop not in connected and self._nodes.get(second_hop, KnowledgeNode("", "")).node_type == "document":
                    candidates.append(second_hop)
            for second_hop in self._reverse_adj.get(neighbor, []):
                if second_hop not in connected and self._nodes.get(second_hop, KnowledgeNode("", "")).node_type == "document":
                    candidates.append(second_hop)

        counted = Counter(candidates)
        suggestions = []
        for cid, count in counted.most_common(limit):
            node = self._nodes.get(cid)
            if node:
                suggestions.append({
                    "id": cid,
                    "title": node.label,
                    "shared_connections": count,
                    "reason": f"Connected through {count} shared node(s)",
                })

        return suggestions
