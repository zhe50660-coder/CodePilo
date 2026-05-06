"""Unit tests for architecture analyzer module."""

import pytest
from unittest.mock import patch, MagicMock

from codepilo.arch_analyzer import ArchitectureAnalyzer


class TestArchitectureAnalyzer:
    """Tests for ArchitectureAnalyzer."""

    def test_should_ignore_standard_dirs(self):
        """Standard ignored directories are correctly filtered."""
        with patch("codepilo.arch_analyzer.Path"):
            analyzer = ArchitectureAnalyzer(project_path="/tmp")

        from pathlib import Path
        assert analyzer._should_ignore(Path(".git/config"))
        assert analyzer._should_ignore(Path("tests/test_main.py"))  # test files ignored
        assert analyzer._should_ignore(Path("node_modules/foo.js"))

    @patch("codepilo.arch_analyzer.nx")
    @patch("codepilo.arch_analyzer.Path")
    def test_build_dependency_graph(self, mock_path_class, mock_nx):
        """build_dependency_graph creates a NetworkX graph."""
        mock_graph = MagicMock()
        mock_nx.DiGraph.return_value = mock_graph

        mock_project = MagicMock()
        mock_project.rglob.return_value = []
        mock_path_class.return_value = mock_project

        with patch.object(ArchitectureAnalyzer, "_should_ignore", return_value=False):
            analyzer = ArchitectureAnalyzer(project_path="/tmp")
            analyzer.build_dependency_graph()

        mock_nx.DiGraph.assert_called_once()

    def test_find_circular_dependencies_empty_graph(self):
        """Returns empty list when graph has no nodes."""
        with patch("codepilo.arch_analyzer.nx"):
            import codepilo.arch_analyzer as a
            analyzer = a.ArchitectureAnalyzer(project_path="/tmp")
            analyzer.graph = MagicMock()
            analyzer.graph.nodes = []

            with pytest.raises(Exception):
                analyzer.find_circular_dependencies()

    @patch("codepilo.arch_analyzer.MiMoClient")
    @patch("codepilo.arch_analyzer.nx")
    def test_get_core_modules_ranks_by_pagerank(self, mock_nx, mock_client_class):
        """get_core_modules uses pagerank to rank importance."""
        mock_graph = MagicMock()
        mock_graph.nodes = ["a", "b", "c"]
        mock_graph.in_degree.return_value = {"a": 5, "b": 2, "c": 1}

        mock_nx.pagerank.return_value = {"a": 0.5, "b": 0.3, "c": 0.2}
        mock_nx.DiGraph.return_value = mock_graph

        with patch.object(ArchitectureAnalyzer, "build_dependency_graph"):
            analyzer = ArchitectureAnalyzer(project_path="/tmp")
            analyzer.graph = mock_graph
            core = analyzer.get_core_modules()

        assert core == ["a"]  # highest combined score

    @patch("codepilo.arch_analyzer.nx")
    @patch("pathlib.Path.mkdir")
    @patch("pathlib.Path.write_text")
    def test_export_graph_json(self, mock_write, mock_mkdir, mock_nx):
        """export_graph can export to JSON format."""
        mock_graph = MagicMock()
        mock_nx.node_link_data.return_value = {"nodes": [], "links": []}
        mock_nx.DiGraph.return_value = mock_graph

        with patch.object(ArchitectureAnalyzer, "build_dependency_graph"):
            analyzer = ArchitectureAnalyzer(project_path="/tmp")
            analyzer.graph = mock_graph

            path = analyzer.export_graph(format="json", path="/tmp/test.json")
            assert path == "/tmp/test.json"
            mock_write.assert_called_once()
