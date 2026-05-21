from collections import defaultdict, deque
from docvault.core.models import DocLink


class DocGraph:
    def __init__(self):
        self._edges = defaultdict(set)
        self._reverse = defaultdict(set)
        self._nodes = set()

    def add_node(self, doc_id):
        self._nodes.add(doc_id)

    def add_edge(self, source, target):
        self._nodes.add(source)
        self._nodes.add(target)
        self._edges[source].add(target)
        self._reverse[target].add(source)

    def remove_node(self, doc_id):
        self._nodes.discard(doc_id)
        for target in list(self._edges.get(doc_id, [])):
            self._reverse[target].discard(doc_id)
        del self._edges[doc_id]
        for source in list(self._reverse.get(doc_id, [])):
            self._edges[source].discard(doc_id)
        del self._reverse[doc_id]

    def get_outgoing(self, doc_id):
        return list(self._edges.get(doc_id, []))

    def get_incoming(self, doc_id):
        return list(self._reverse.get(doc_id, []))

    def get_neighbors(self, doc_id):
        out = set(self._edges.get(doc_id, []))
        inc = set(self._reverse.get(doc_id, []))
        return list(out | inc)

    def find_path(self, start, end, max_depth=10):
        if start == end:
            return [start]
        visited = {start}
        queue = deque([(start, [start])])
        while queue:
            node, path = queue.popleft()
            if len(path) > max_depth:
                continue
            for neighbor in self._edges.get(node, []):
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return []

    def find_clusters(self):
        visited = set()
        clusters = []

        for node in self._nodes:
            if node in visited:
                continue
            cluster = set()
            queue = deque([node])
            while queue:
                current = queue.popleft()
                if current in visited:
                    continue
                visited.add(current)
                cluster.add(current)
                for neighbor in self.get_neighbors(current):
                    if neighbor not in visited:
                        queue.append(neighbor)
            if cluster:
                clusters.append(list(cluster))

        return sorted(clusters, key=len, reverse=True)

    def get_hub_nodes(self, top_n=10):
        scores = {}
        for node in self._nodes:
            out_count = len(self._edges.get(node, []))
            in_count = len(self._reverse.get(node, []))
            scores[node] = out_count + in_count
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    def get_orphan_nodes(self):
        return [
            n for n in self._nodes
            if not self._edges.get(n) and not self._reverse.get(n)
        ]

    def detect_cycles(self):
        visited = set()
        rec_stack = set()
        cycles = []

        def dfs(node, path):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            for neighbor in self._edges.get(node, []):
                if neighbor not in visited:
                    dfs(neighbor, path)
                elif neighbor in rec_stack:
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])
            path.pop()
            rec_stack.discard(node)

        for node in self._nodes:
            if node not in visited:
                dfs(node, [])

        return cycles

    def get_stats(self):
        total_edges = sum(len(targets) for targets in self._edges.values())
        return {
            "nodes": len(self._nodes),
            "edges": total_edges,
            "orphans": len(self.get_orphan_nodes()),
            "clusters": len(self.find_clusters()),
            "avg_connections": round(total_edges * 2 / max(len(self._nodes), 1), 2),
        }

    @classmethod
    def from_links(cls, links: list[DocLink], all_doc_ids: list[str] = None):
        graph = cls()
        if all_doc_ids:
            for doc_id in all_doc_ids:
                graph.add_node(doc_id)
        for link in links:
            graph.add_edge(link.source_id, link.target_id)
        return graph
