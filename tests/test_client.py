"""Unit tests for MiMo client module."""

import pytest
from unittest.mock import patch, MagicMock

from codepilo.client import MiMoClient


class TestMiMoClient:
    """Tests for MiMoClient."""

    def test_init_with_api_key(self):
        """Client initializes with explicit API key."""
        client = MiMoClient(api_key="test-key-123")
        assert client.api_key == "test-key-123"
        assert client.model == "mimo-v2.5-pro"
        assert client.max_tokens == 8192

    def test_init_with_env_var(self):
        """Client reads API key from env var when not provided."""
        with patch.dict("os.environ", {"MIMO_API_KEY": "env-key-456"}):
            client = MiMoClient()
            assert client.api_key == "env-key-456"

    def test_init_raises_without_key(self):
        """Client raises ValueError when no API key is available."""
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="MIMO_API_KEY"):
                MiMoClient()

    def test_custom_model_and_params(self):
        """Client respects custom model and token settings."""
        client = MiMoClient(
            api_key="test-key",
            model="mimo-v2.5",
            max_tokens=4096,
            temperature=0.5,
        )
        assert client.model == "mimo-v2.5"
        assert client.max_tokens == 4096
        assert client.temperature == 0.5

    @patch("codepilo.client.OpenAI")
    def test_chat_basic(self, mock_openai_class):
        """Basic chat request is constructed correctly."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        client = MiMoClient(api_key="test-key")
        result = client.chat([{"role": "user", "content": "Hello"}])

        assert result == "Test response"
        mock_client.chat.completions.create.assert_called_once()

    @patch("codepilo.client.OpenAI")
    def test_analyze_code_security_focus(self, mock_openai_class):
        """Security-focused code analysis uses correct prompt."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "No vulnerabilities found"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        client = MiMoClient(api_key="test-key")
        code = "def foo(): return os.system('ls')"
        result = client.analyze_code(code, focus="security")

        assert "No vulnerabilities" in result
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs["messages"]
        user_content = messages[1]["content"]
        assert "security" in user_content.lower()

    @patch("codepilo.client.OpenAI")
    def test_review_pr_returns_report(self, mock_openai_class):
        """PR review returns structured report."""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "## Summary\nLGTM"

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        client = MiMoClient(api_key="test-key")
        diff = "--- a/foo.py\n+++ b/foo.py\n@@ -1 +1 @@\n-old\n+new"
        result = client.review_pr(diff)

        assert "LGTM" in result
