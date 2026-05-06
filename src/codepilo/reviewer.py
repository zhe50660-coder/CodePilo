"""
Code Reviewer — Autonomous PR/Commit review powered by MiMo.
"""

import subprocess
from pathlib import Path
from typing import Optional

from .client import MiMoClient


class CodeReviewer:
    """
    Runs deep, autonomous code reviews on diffs or individual files.

    Reviews are structured: Summary → Issues (with severity) →
    Suggestions → Approval recommendation.
    """

    SEVERITY_LEVELS = ["critical", "high", "medium", "low", "nit"]

    def __init__(self, client: Optional[MiMoClient] = None):
        self.client = client

    def review_diff(self, diff: str, language: str = "python") -> dict:
        """
        Review a git diff and return a structured report.

        Args:
            diff: The git diff output.
            language: Primary language of the codebase.

        Returns:
            Dict with keys: summary, issues, suggestions, approved.
        """
        if not self.client:
            from .client import MiMoClient
            self.client = MiMoClient()

        prompt = (
            f"You are a senior {language} code reviewer. "
            f"Review this pull request diff holistically.\n\n"
            f"Check for:\n"
            f"1. Logic bugs and incorrect behavior\n"
            f"2. Security vulnerabilities (injection, auth bypass, data exposure)\n"
            f"3. Performance problems (N+1, missing cache, expensive ops)\n"
            f"4. Error handling gaps\n"
            f"5. Test coverage (are new code paths tested?)\n"
            f"6. Architectural consistency with the rest of the codebase\n"
            f"7. Readability and maintainability\n\n"
            f"DIFF:\n```diff\n{diff}\n```\n\n"
            f"Format your response as structured markdown:\n\n"
            f"## Summary\n<2-3 sentence overview>\n\n"
            f"## Issues Found\n"
            f"| Severity | Location | Description | Suggestion |\n"
            f"|---|---|---|---|\n"
            f"| critical | file:line | ... | ... |\n\n"
            f"## Suggestions (Non-blocking)\n"
            f"## Approval Recommendation\n"
            f"[ ] Approve\n"
            f"[ ] Request Changes\n"
            f"[ ] Needs Discussion\n"
        )

        result = self.client.chat([{"role": "user", "content": prompt}])

        # Parse the structured response
        return self._parse_review_result(result)

    def review_file(self, file_path: str, language: str = "python") -> str:
        """Review a single file without a diff context."""
        if not self.client:
            from .client import MiMoClient
            self.client = MiMoClient()

        path = Path(file_path)
        if not path.exists():
            return f"File not found: {file_path}"

        content = path.read_text(encoding="utf-8", errors="ignore")

        prompt = (
            f"You are a senior {language} code reviewer. "
            f"Perform a thorough review of the following file.\n\n"
            f"Check for: bugs, security issues, performance problems, "
            f"error handling, test coverage, readability.\n\n"
            f"```\n{content}\n```\n\n"
            f"Provide a structured review with specific line references."
        )

        return self.client.chat([{"role": "user", "content": prompt}])

    def review_pr_at_url(self, pr_url: str) -> str:
        """
        Fetch and review a GitHub PR.

        Note: Requires `gh` CLI to be authenticated.
        """
        try:
            # Use gh CLI to get PR diff
            result = subprocess.run(
                ["gh", "pr", "view", pr_url, "--json", "body,title,files"],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode != 0:
                return f"Failed to fetch PR: {result.stderr}"

            import json
            pr_data = json.loads(result.stdout)
            diff_result = subprocess.run(
                ["gh", "pr", "diff", pr_url],
                capture_output=True, text=True, timeout=30
            )

            report = f"# Review: {pr_data.get('title', 'Untitled')}\n\n"
            report += f"**URL**: {pr_url}\n\n"
            report += self.review_diff(diff_result.stdout or "", language="python")
            return report
        except FileNotFoundError:
            return "GitHub CLI (`gh`) not found. Please install it to use PR review."
        except Exception as e:
            return f"Error reviewing PR: {e}"

    def _parse_review_result(self, text: str) -> dict:
        """Parse the raw review text into a structured dict."""
        # Basic parsing — real impl would use more robust extraction
        lines = text.split("\n")
        current_section = None
        sections = {"summary": "", "issues": "", "suggestions": "", "approval": ""}

        for line in lines:
            if "## Summary" in line or "## summary" in line.lower():
                current_section = "summary"
            elif "## Issues" in line or "## issues" in line.lower():
                current_section = "issues"
            elif "## Suggestions" in line or "## suggestions" in line.lower():
                current_section = "suggestions"
            elif "## Approval" in line or "## approval" in line.lower():
                current_section = "approval"
            elif current_section:
                sections[current_section] += line + "\n"

        # Determine approval
        approved = any(x in text.lower() for x in ["[ ] approve", "approve\n", "✅ approve", "lgtm"])
        needs_changes = any(x in text.lower() for x in ["request changes", "❌", "[ ] request"])

        return {
            "summary": sections["summary"].strip(),
            "issues": sections["issues"].strip(),
            "suggestions": sections["suggestions"].strip(),
            "approved": approved,
            "needs_changes": needs_changes,
            "raw": text,
        }
