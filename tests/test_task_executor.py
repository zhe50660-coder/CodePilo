"""Unit tests for task executor module."""

import pytest
from unittest.mock import patch, MagicMock

from codepilo.task_executor import TaskExecutor


class TestTaskExecutor:
    """Tests for TaskExecutor."""

    def test_parse_subtasks_extracts_blocks(self):
        """_parse_subtasks correctly parses subtask blocks."""
        with patch("codepilo.task_executor.MiMoClient"):
            executor = TaskExecutor(project_path="/tmp")

        text = """
[SUBTASK]
description: Add authentication middleware
files: src/middleware/auth.py, src/app.py
expected: JWT validation implemented
[/SUBTASK]

[SUBTASK]
description: Add unit tests
files: tests/test_auth.py
expected: 90% coverage
[/SUBTASK]
"""
        subtasks = executor._parse_subtasks(text)

        assert len(subtasks) == 2
        assert "Add authentication middleware" in subtasks[0]["description"]
        assert "src/middleware/auth.py" in subtasks[0]["files"]

    def test_extract_code_blocks_parses_filelang_blocks(self):
        """_extract_code_blocks extracts file:filename blocks."""
        with patch("codepilo.task_executor.MiMoClient"):
            executor = TaskExecutor(project_path="/tmp")

        text = """
Some text before

```file:src/main.py
def main():
    print("hello")
```

More text

```file:src/utils.py
def helper():
    pass
```
"""
        blocks = executor._extract_code_blocks(text)

        assert len(blocks) == 2
        assert blocks[0] == ("src/main.py", 'def main():\n    print("hello")')
        assert blocks[1] == ("src/utils.py", "def helper():\n    pass")

    def test_extract_code_blocks_handles_empty(self):
        """_extract_code_blocks handles text with no blocks."""
        with patch("codepilo.task_executor.MiMoClient"):
            executor = TaskExecutor(project_path="/tmp")

        blocks = executor._extract_code_blocks("No code blocks here")
        assert blocks == []

    def test_get_relevant_files_filters_by_name(self):
        """_get_relevant_files only returns mentioned files."""
        with patch("codepilo.task_executor.MiMoClient"):
            executor = TaskExecutor(project_path="/tmp")

        all_files = {
            "src/main.py": "content1",
            "src/utils.py": "content2",
            "src/auth.py": "content3",
            "tests/test_main.py": "content4",
        }

        result = executor._get_relevant_files("src/main.py, src/auth.py")

        assert "src/main.py" in result
        assert "src/auth.py" in result
        assert "src/utils.py" not in result
        assert "tests/test_main.py" not in result

    @patch("codepilo.task_executor.Path")
    def test_should_ignore_standard_dirs(self, mock_path_class):
        """Standard ignored directories are correctly filtered."""
        with patch("codepilo.task_executor.MiMoClient"):
            executor = TaskExecutor(project_path="/tmp")

        from pathlib import Path
        assert executor._should_ignore(Path(".git/config"))
        assert executor._should_ignore(Path("node_modules/foo"))
        assert not executor._should_ignore(Path("src/app.py"))
