"""
Architecture Analyzer — Understands and visualizes project architecture.
"""

import re
from pathlib import Path
from typing import Optional

import networkx as nx

from .client import MiMoClient


class ArchitectureAnalyzer:
    """
    Analyzes project architecture: module dependencies, data flow,
    patterns, and potential structural issues.
    """

    def __init__(self, project_path: str, client: Optional[MiMoClient] = None):
        self.project_path = Path(project_path)
        self.client = client or MiMoClient()
        self.graph = nx.DiGraph()

    def build_dependency_graph(self) -> nx.DiGraph:
        """
        Build a directed graph of import dependencies between modules.

        Returns:
            A NetworkX DiGraph where nodes are modules and edges are imports.
        """
        self.graph = nx.DiGraph()

        for f in self.project_path.rglob("*.py"):
            if self._should_ignore(f):
                continue
            rel_path = str(f.relative_to(self.project_path))
            module_name = rel_path.replace("/", ".").replace("\\", ".").replace(".py", "")

            self.graph.add_node(module_name, path=str(rel_path))

            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                # Find imports
                import_patterns = [
                    r"^import\s+(\S+)",
                    r"^from\s+(\S+)\s+import",
                ]
                for pattern in import_patterns:
                    for match in re.finditer(pattern, content, re.MULTILINE):
                        imported = match.group(1).split(".")[0]
                        if imported and imported not in {"__future__", "builtins"}:
                            if self.graph.has_node(imported):
                                self.graph.add_edge(module_name, imported)
                            else:
                                # External module
                                self.graph.add_node(imported, external=True)
                                self.graph.add_edge(module_name, imported)
            except Exception:
                pass

        return self.graph

    def find_circular_dependencies(self) -> list[list[str]]:
        """Find cycles in the dependency graph."""
        try:
            cycles = list(nx.simple_cycles(self.graph))
            return [c for c in cycles if len(c) > 1]
        except nx.NetworkXError:
            return []

    def get_core_modules(self) -> list[str]:
        """
        Identify core modules (highest centrality, most depended upon).

        Returns:
            List of module names sorted by importance.
        """
        if not self.graph.nodes:
            return []

        try:
            # Pages Rank for importance
            pagerank = nx.pagerank(self.graph)
            # Degree centrality (how many modules depend on it)
            in_degree = dict(self.graph.in_degree())

            scores = {}
            for node in self.graph.nodes:
                pr = pagerank.get(node, 0)
                deg = in_degree.get(node, 0)
                scores[node] = pr * 0.5 + deg * 0.5

            return sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        except Exception:
            return list(self.graph.nodes)[:10]

    def summarize_architecture(self) -> str:
        """
        Generate an architectural summary using MiMo's deep reasoning.

        Returns:
            A comprehensive architecture report.
        """
        self.build_dependency_graph()
        cycles = self.find_circular_dependencies()
        core_modules = self.get_core_modules()

        # Build text summary of the graph
        edges = list(self.graph.edges())[:100]
        edges_text = "\n".join([f"  {a} → {b}" for a, b in edges])

        prompt = (
            "You are a software architect. Analyze this project's dependency graph "
            "and provide a comprehensive architectural assessment.\n\n"
            f"## Dependency Graph (first 100 edges)\n{edges_text}\n\n"
            f"## Circular Dependencies\n"
            + ("\n".join([f"  {' → '.join(c)} → {c[0]}" for c in cycles[:10]]) or "  None found") + "\n\n"
            f"## Core Modules (by importance)\n"
            + "\n".join([f"  {i+1}. {m}" for i, m in enumerate(core_modules[:10])]) + "\n\n"
            "Provide: (1) Architectural style detected, (2) Module responsibilities, "
            "(3) Data flow patterns, (4) Structural issues, (5) Recommendations."
        )

        return self.client.chat([{"role": "user", "content": prompt}])

    def export_graph(self, format: str = "graphml", path: Optional[str] = None) -> str:
        """
        Export the dependency graph to a file.

        Args:
            format: Export format ('graphml', 'gexf', 'dot', 'json').
            path: Output file path. Defaults to project_root/architecture.{format}.

        Returns:
            Path to the exported file.
        """
        if not self.graph.nodes:
            self.build_dependency_graph()

        output_path = Path(path) or self.project_path / f"architecture.{format}"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if format == "graphml":
            nx.write_graphml(self.graph, str(output_path))
        elif format == "gexf":
            nx.write_gexf(self.graph, str(output_path))
        elif format == "dot":
            nx.drawing.nx_pydot.write_dot(self.graph, str(output_path))
        elif format == "json":
            import json
            data = nx.node_link_data(self.graph)
            output_path.write_text(json.dumps(data, indent=2))
        else:
            raise ValueError(f"Unsupported format: {format}")

        return str(output_path)

    def _should_ignore(self, path: Path) -> bool:
        ignored = {".git", "node_modules", "__pycache__", ".venv", "venv",
                   ".idea", ".vscode", "dist", "build", ".eggs", "tests", ".tox"}
        return any(part in ignored for part in path.parts) or "test" in path.stem.lower()
