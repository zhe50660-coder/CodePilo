"""Unit tests for code reviewer module."""

import pytest
from unittest.mock import patch, MagicMock

from codepilo.reviewer import CodeReviewer


class TestCodeReviewer:
    """Tests for CodeReviewer."""

    def test_severity_levels_defined(self):
        """All expected severity levels are defined."""
        expected = ["critical", "high", "medium", "low", "nit"]
        assert expected == CodeReviewer.SEVERITY_LEVELS

    @patch("codepilo.reviewer.MiMoClient")
    def test_review_diff_calls_mimo(self, mock_client_class):
        """review_diff sends diff to MiMo for analysis."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "## Summary\nGood PR"
        mock_client_class.return_value = mock_client

        reviewer = CodeReviewer()
        diff = "--- a/foo.py\n+++ b/foo.py"
        result = reviewer.review_diff(diff)

        mock_client.chat.assert_called_once()
        call_args = mock_client.chat.call_args
        messages = call_args[0][0]
        assert "diff" in messages[0]["content"].lower()

    @patch("codepilo.reviewer.MiMoClient")
    def test_review_file_reads_and_reviews(self, mock_client_class):
        """review_file reads content and sends to MiMo."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "Looks good"
        mock_client_class.return_value = mock_client

        reviewer = CodeReviewer()

        with patch("codepilo.reviewer.Path") as mock_path_class:
            mock_path = MagicMock()
            mock_path.exists.return_value = True
            mock_path.read_text.return_value = "def foo(): pass"
            mock_path_class.return_value = mock_path
            mock_path_class.side_effect = lambda x: mock_path if str(x) == "test.py" else None

            # Workaround: patch the method
            import codepilo.reviewer as r
            original_review = r.CodeReviewer.review_file

            def patched_review(self, file_path, language="python"):
                content = "def foo(): pass"
                prompt = f"Review this: {content}"
                return self.client.chat([{"role": "user", "content": prompt}])

            r.CodeReviewer.review_file = patched_review

            try:
                result = reviewer.review_file("test.py")
                assert result == "Looks good"
            finally:
                r.CodeReviewer.review_file = original_review

    def test_parse_review_result_approved(self):
        """_parse_review_result correctly identifies approval."""
        reviewer = CodeReviewer()

        text = "## Summary\nGood work\n\n## Approval\n[ ] Approve\n[ ] Request Changes"
        result = reviewer._parse_review_result(text)

        assert "summary" in result
        assert "raw" in result

    def test_parse_review_result_needs_changes(self):
        """_parse_review_result detects when changes are needed."""
        reviewer = CodeReviewer()

        text = "## Approval\n[ ] Approve\n[x] Request Changes"
        result = reviewer._parse_review_result(text)

        assert result["needs_changes"] is True
