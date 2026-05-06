"""
MiMo API Client — Powers all CodePilo interactions with Xiaomi MiMo
"""

import os
from typing import Any, Optional

from openai import OpenAI


class MiMoClient:
    """
    Thin wrapper around the OpenAI-compatible MiMo API.

    Supports both pay-as-you-go and Token Plan credentials.
    """

    DEFAULT_BASE_URL = "https://api.xiaomimimo.com/v1"
    TOKEN_PLAN_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"

    # Recommended system prompt for coding tasks
    SYSTEM_PROMPT = (
        "You are MiMo, an AI assistant developed by Xiaomi. "
        "Today is Wednesday, May 6, 2026. "
        "Your knowledge cutoff date is December 2024. "
        "You are an expert software engineer specializing in code analysis, "
        "review, and architecture. You reason step by step and provide precise, "
        "actionable feedback."
    )

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "mimo-v2.5-pro",
        max_tokens: int = 8192,
        temperature: float = 0.3,
    ):
        self.api_key = api_key or os.environ.get("MIMO_API_KEY")
        if not self.api_key:
            raise ValueError(
                "MiMo API key not provided. Set MIMO_API_KEY env var or pass api_key."
            )

        self.base_url = base_url or os.environ.get(
            "MIMO_BASE_URL", self.DEFAULT_BASE_URL
        )
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

        self._client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        system: Optional[str] = None,
        tools: Optional[list[dict[str, Any]]] = None,
        tool_choice: str = "auto",
        **kwargs,
    ) -> str:
        """
        Send a chat completion request to MiMo.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            system: System prompt override.
            tools: Tool definitions for function calling.
            tool_choice: Tool choice strategy.
            **kwargs: Additional OpenAI completion params.

        Returns:
            The model's response content as a string.
        """
        # Prepend system prompt
        full_messages = []
        if system or self.SYSTEM_PROMPT:
            full_messages.append({
                "role": "system",
                "content": system or self.SYSTEM_PROMPT,
            })
        full_messages.extend(messages)

        params = {
            "model": self.model,
            "messages": full_messages,
            "max_completion_tokens": kwargs.pop("max_tokens", self.max_tokens),
            "temperature": kwargs.pop("temperature", self.temperature),
            "top_p": kwargs.pop("top_p", 0.95),
            "frequency_penalty": kwargs.pop("frequency_penalty", 0),
            "presence_penalty": kwargs.pop("presence_penalty", 0),
        }

        if tools:
            params["tools"] = tools
            params["tool_choice"] = tool_choice

        params.update(kwargs)

        response = self._client.chat.completions.create(**params)

        # Handle tool calls
        if response.choices[0].finish_reason == "tool_calls":
            return self._handle_tool_calls(response, full_messages)

        return response.choices[0].message.content or ""

    def _handle_tool_calls(self, response, messages):
        """Process tool calls in a loop until we get a final response."""
        full_messages = list(messages)
        for choice in response.choices:
            msg = choice.message
            if msg.tool_calls:
                full_messages.append({
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            }
                        }
                        for tc in msg.tool_calls
                    ]
                })
                for tc in msg.tool_calls:
                    # Execute the tool (simplified — real impl would route to actual tools)
                    result = self._execute_tool(tc.function.name, tc.function.arguments)
                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": str(result),
                    })
                # Continue conversation
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=full_messages,
                    max_completion_tokens=self.max_tokens,
                    temperature=self.temperature,
                )
        return response.choices[0].message.content or ""

    def _execute_tool(self, name: str, arguments: str) -> str:
        """Route tool calls to actual implementations."""
        # Placeholder — real implementation connects to file system, git, etc.
        return f"Tool '{name}' called with: {arguments}"

    def analyze_code(self, code: str, focus: str = "general") -> str:
        """
        Analyze a code snippet with optional focus area.

        Args:
            code: The code to analyze.
            focus: Area of focus — 'general', 'security', 'performance', 'correctness'.

        Returns:
            Analysis result as a string.
        """
        focus_prompts = {
            "general": "Provide a thorough code review covering correctness, readability, and maintainability.",
            "security": "Focus specifically on security vulnerabilities: injection, auth issues, data exposure, etc.",
            "performance": "Analyze computational complexity, memory usage, and potential bottlenecks.",
            "correctness": "Verify logical correctness, edge case handling, and adherence to requirements.",
        }
        focus_prompt = focus_prompts.get(focus, focus_prompts["general"])

        messages = [
            {
                "role": "user",
                "content": (
                    f"{focus_prompt}\n\n"
                    f"Code to analyze:\n```\n{code}\n```\n\n"
                    f"Provide your analysis with specific line references and actionable suggestions."
                ),
            }
        ]
        return self.chat(messages)

    def review_pr(self, diff: str, language: str = "python") -> str:
        """
        Review a pull request diff.

        Args:
            diff: The git diff output to review.
            language: Primary language of the codebase.

        Returns:
            A structured code review report.
        """
        messages = [
            {
                "role": "user",
                "content": (
                    f"You are a senior {language} code reviewer. "
                    f"Review the following pull request diff holistically — check for bugs, "
                    f"security issues, performance problems, architectural consistency, "
                    f"and test coverage. Be specific and constructive.\n\n"
                    f"DIFF:\n```diff\n{diff}\n```\n\n"
                    f"Format your review with sections: Summary, Issues (with severity), "
                    f"Suggestions, and Approval recommendation."
                ),
            }
        ]
        return self.chat(messages)

    def explain_architecture(self, file_tree: str, file_contents: dict[str, str]) -> str:
        """
        Explain the architecture of a codebase given its file tree and key contents.

        Args:
            file_tree: Output of `find` or `tree` showing the project structure.
            file_contents: Dict mapping filenames to their contents.

        Returns:
            An architectural overview.
        """
        summary_parts = ["# Architecture Analysis\n\n## File Structure\n", file_tree, "\n\n## Key Files\n"]
        for filename, content in list(file_contents.items())[:20]:  # Limit to prevent token overflow
            summary_parts.append(f"\n### {filename}\n```\n{content[:2000]}\n```\n")

        messages = [
            {
                "role": "user",
                "content": (
                    "Analyze the architecture of this project. "
                    "Identify: (1) main components and their responsibilities, "
                    "(2) data flow between modules, (3) patterns used, "
                    "(4) potential architectural problems, "
                    "(5) dependency direction and circular dependencies.\n"
                    + "".join(summary_parts)
                ),
            }
        ]
        return self.chat(messages)

    def plan_task(self, task: str, context: str) -> list[dict[str, str]]:
        """
        Decompose a high-level task into step-by-step subtasks.

        Args:
            task: The user's task description.
            context: Relevant project context (file structure, existing code, etc.).

        Returns:
            A list of subtask dicts with 'description' and 'priority'.
        """
        messages = [
            {
                "role": "user",
                "content": (
                    f"You are a senior software engineer. "
                    f"Given the following task and project context, "
                    f"break it down into concrete, ordered subtasks.\n\n"
                    f"Task: {task}\n\n"
                    f"Project context:\n{context}\n\n"
                    f"Return a numbered list of subtasks. For each, provide:\n"
                    f"1. A concise description\n"
                    f"2. Which files need to be changed\n"
                    f"3. The expected outcome\n"
                    f"Format each subtask as:\n[TASK] description | files | expected_outcome"
                ),
            }
        ]
        result = self.chat(messages)

        # Parse into structured format
        subtasks = []
        for line in result.split("\n"):
            if "[TASK]" in line or line.strip().startswith(("1.", "2.", "3.", "4.", "5.")):
                subtasks.append({"description": line, "priority": "high"})
        return subtasks or [{"description": result, "priority": "high"}]
