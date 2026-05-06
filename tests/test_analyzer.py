"""Unit tests for code analyzer module."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from codepilo.analyzer import CodeAnalyzer


class TestCodeAnalyzer:
    """Tests for CodeAnalyzer."""

    def test_should_ignore_common_dirs(self):
        """Common ignored directories are correctly filtered."""
        analyzer = CodeAnalyzer(project_path="/tmp")

        assert analyzer._should_ignore(Path(".git/config"))
        assert analyzer._should_ignore(Path("node_modules/package.json"))
        assert analyzer._should_ignore(Path("__pycache__/foo.pyc"))
        assert analyzer._should_ignore(Path("venv/lib/python.py"))
        assert analyzer._should_ignore(Path(".venv/activate"))
        assert analyzer._should_ignore(Path("build/setup.py"))

    def test_should_not_ignore_src_files(self):
        """Source files are not filtered."""
        analyzer = CodeAnalyzer(project_path="/tmp")

        assert not analyzer._should_ignore(Path("src/main.py"))
        assert not analyzer._should_ignore(Path("lib/utils.py"))
        assert not analyzer._should_ignore(Path("app/models/user.py"))

    @patch("codepilo.analyzer.MiMoClient")
    @patch("pathlib.Path.rglob")
    @patch("pathlib.Path.read_text")
    def test_get_project_context_loads_files(
        self, mock_read, mock_rglob, mock_client_class
    ):
        """get_project_context loads Python files correctly."""
        mock_rglob.return_value = [
            Path("/tmp/src/main.py"),
            Path("/tmp/src/utils.py"),
        ]
        mock_read.side_effect = [
            "def main(): pass",
            "def helper(): pass",
        ]

        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        analyzer = CodeAnalyzer(project_path="/tmp")
        ctx = analyzer.get_project_context(max_files=10)

        assert "tree" in ctx
        assert "files" in ctx
        assert "src/main.py" in ctx["files"]
        assert "src/utils.py" in ctx["files"]

    @patch("codepilo.analyzer.MiMoClient")
    @patch("pathlib.Path.rglob")
    def test_analyze_function_finds_occurrences(
        self, mock_rglob, mock_client_class
    ):
        """analyze_function finds the function across files."""
        mock_rglob.return_value = [Path("/tmp/main.py")]
        mock_file = MagicMock()
        mock_file.relative_to.return_value = Path("main.py")
        mock_file.read_text.return_value = (
            "def foo():\n    pass\n\ndef bar():\n    foo()\n"
        )

        mock_client = MagicMock()
        mock_client.chat.return_value = "foo is used at line 4"
        mock_client_class.return_value = mock_client

        with patch("codepilo.analyzer.Path.rglob", return_value=[mock_file]):
            analyzer = CodeAnalyzer(project_path="/tmp")
            result = analyzer.analyze_function("foo")

        assert "foo is used" in result
