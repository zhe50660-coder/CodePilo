"""
Code Analyzer — Understands code at the project level using MiMo's 1M token context.
"""

import os
import subprocess
from pathlib import Path
from typing import Optional

from .client import MiMoClient


class CodeAnalyzer:
    """
    Performs deep code analysis across entire projects.

    Leverages MiMo's 1M token context window to analyze
    thousands of files in a single pass.
    """

    def __init__(self, project_path: str, client: Optional[MiMoClient] = None):
        self.project_path = Path(project_path)
        self.client = client or MiMoClient(api_key=os.environ.get("MIMO_API_KEY"))

    def get_project_context(self, max_files: int = 100) -> dict:
        """
        Load the full project into a context dict.

        Returns:
            Dict with 'tree' (file structure) and 'files' (filename -> content).
        """
        tree = self._get_file_tree()
        files = {}
        py_files = list(self.project_path.rglob("*.py"))
        for f in py_files[:max_files]:
            if self._should_ignore(f):
                continue
            try:
                rel_path = str(f.relative_to(self.project_path))
                content = f.read_text(encoding="utf-8", errors="ignore")
                files[rel_path] = content
            except Exception:
                pass
        return {"tree": tree, "files": files}

    def _get_file_tree(self) -> str:
        """Get the project file tree."""
        try:
            result = subprocess.run(
                ["find", ".", "-type", "f",
                 "-not", "-path", "*/.git/*",
                 "-not", "-path", "*/node_modules/*",
                 "-not", "-path", "*/__pycache__/*",
                 "-not", "-name", "*.pyc",
                 "-not", "-name", "*.pyo"],
                capture_output=True, text=True, timeout=30,
                cwd=self.project_path
            )
            return result.stdout
        except Exception:
            lines = []
            for p in sorted(self.project_path.rglob("*")):
                if p.is_file() and not self._should_ignore(p):
                    lines.append(str(p.relative_to(self.project_path)))
            return "\n".join(lines)

    def _should_ignore(self, path: Path) -> bool:
        """Check if a path should be ignored in analysis."""
        ignored_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv",
                        ".idea", ".vscode", "dist", "build", ".eggs"}
        return any(part in ignored_dirs for part in path.parts)

    def analyze_function(self, function_name: str, file_path: Optional[str] = None) -> str:
        """
        Trace a function across the entire codebase.

        Args:
            function_name: Name of the function to analyze.
            file_path: Optional specific file to start from.

        Returns:
            A trace of how the function is defined and used.
        """
        # Find all occurrences of the function
        occurrences = []
        for f in self.project_path.rglob("*.py"):
            if self._should_ignore(f):
                continue
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if function_name in content:
                    lines = content.split("\n")
                    for i, line in enumerate(lines):
                        if function_name in line:
                            occurrences.append({
                                "file": str(f.relative_to(self.project_path)),
                                "line": i + 1,
                                "context": "\n".join(lines[max(0, i-2):i+3])
                            })
            except Exception:
                pass

        prompt = (
            f"Trace the function '{function_name}' across the codebase.\n"
            f"Found {len(occurrences)} occurrences.\n\n"
        )
        for occ in occurrences[:20]:
            prompt += f"\nFile: {occ['file']}:{occ['line']}\n{occ['context']}\n"

        return self.client.chat([{"role": "user", "content": prompt}])

    def find_security_issues(self) -> str:
        """Scan the entire project for security issues."""
        ctx = self.get_project_context(max_files=50)
        prompt = (
            "You are a security expert. Review this codebase for security vulnerabilities.\n"
            "Check for: SQL injection, XSS, auth bypass, secrets in code, "
            "insecure deserialization, path traversal, and other OWASP Top 10 issues.\n\n"
            f"Project structure:\n{ctx['tree']}\n\n"
        )
        for fname, content in list(ctx["files"].items())[:30]:
            prompt += f"\n=== {fname} ===\n{content[:3000]}\n"

        return self.client.chat([{"role": "user", "content": prompt}])

    def find_performance_issues(self) -> str:
        """Scan for performance bottlenecks."""
        ctx = self.get_project_context(max_files=50)
        prompt = (
            "You are a performance expert. Review this codebase for performance issues.\n"
            "Check for: N+1 queries, missing indexes, inefficient loops, "
            "memory leaks, missing caching, expensive operations in hot paths.\n\n"
            f"Project structure:\n{ctx['tree']}\n\n"
        )
        for fname, content in list(ctx["files"].items())[:30]:
            prompt += f"\n=== {fname} ===\n{content[:3000]}\n"

        return self.client.chat([{"role": "user", "content": prompt}])
