"""
Task Executor — Autonomous task decomposition and execution.
"""

import re
from pathlib import Path
from typing import Optional

from .client import MiMoClient


class TaskExecutor:
    """
    Takes a high-level development task and autonomously breaks it down,
    plans execution, and produces the result.

    Uses MiMo's reasoning capabilities to plan multi-step code changes.
    """

    def __init__(self, project_path: str, client: Optional[MiMoClient] = None):
        self.project_path = Path(project_path)
        self.client = client or MiMoClient()
        self.subtasks = []

    def plan(self, task: str) -> list[dict]:
        """
        Break a task into ordered subtasks.

        Args:
            task: High-level description of what to build/change.

        Returns:
            List of subtask dicts with description, files, and expected outcomes.
        """
        context = self._get_project_context()

        prompt = (
            "You are a senior software engineer. Break down this task into concrete, "
            "ordered subtasks. Each subtask should be atomic — it either succeeds "
            "or can be reverted independently.\n\n"
            f"Task: {task}\n\n"
            f"Current project structure:\n{context['tree']}\n\n"
            f"Key files:\n"
        )
        for fname in list(context["files"].keys())[:15]:
            prompt += f"  - {fname}\n"

        prompt += (
            "\nFormat each subtask exactly as:\n"
            "[SUBTASK]\n"
            "description: <what to do>\n"
            "files: <comma-separated list of files to create/modify>\n"
            "expected: <what the file should look like after>\n"
            "[/SUBTASK]\n"
        )

        result = self.client.chat([{"role": "user", "content": prompt}])
        self.subtasks = self._parse_subtasks(result)
        return self.subtasks

    def execute(self, dry_run: bool = False) -> dict:
        """
        Execute the planned subtasks.

        Args:
            dry_run: If True, only show what would be done without writing files.

        Returns:
            Dict with execution results for each subtask.
        """
        results = {}
        for i, task in enumerate(self.subtasks):
            description = task.get("description", task.get("raw", ""))
            results[i] = {
                "task": description,
                "status": "planned",
                "dry_run": dry_run,
            }

            if dry_run:
                continue

            # For each subtask, generate the code using MiMo
            context = self._get_project_context()
            files_to_modify = task.get("files", "")

            code_prompt = (
                f"Generate or modify code for this subtask:\n{description}\n\n"
                f"Files to modify: {files_to_modify}\n\n"
                f"Current relevant code:\n"
            )
            relevant_files = self._get_relevant_files(files_to_modify)
            for fname, content in relevant_files.items():
                code_prompt += f"\n=== {fname} ===\n{content[:2000]}\n"

            code_prompt += (
                "\nProvide the complete, production-ready code for each file. "
                "Use the same style as existing code. Wrap each file in ```file:<filename>``` blocks."
            )

            code_result = self.client.chat([{"role": "user", "content": code_prompt}])
            results[i]["code"] = code_result
            results[i]["status"] = "generated"

            # Write files (simplified — real impl would parse file blocks properly)
            for block in self._extract_code_blocks(code_result):
                fname, content = block
                try:
                    fpath = self.project_path / fname
                    fpath.parent.mkdir(parents=True, exist_ok=True)
                    fpath.write_text(content, encoding="utf-8")
                    results[i]["status"] = "written"
                except Exception as e:
                    results[i]["error"] = str(e)

        return results

    def _get_project_context(self) -> dict:
        """Get project structure and key files."""
        tree_lines = []
        for p in sorted(self.project_path.rglob("*")):
            if p.is_file() and not self._should_ignore(p):
                tree_lines.append(str(p.relative_to(self.project_path)))
        tree = "\n".join(tree_lines)

        files = {}
        for f in list(self.project_path.rglob("*.py"))[:30]:
            if not self._should_ignore(f):
                try:
                    files[str(f.relative_to(self.project_path))] = \
                        f.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    pass

        return {"tree": tree, "files": files}

    def _get_relevant_files(self, files_str: str) -> dict:
        """Get contents of files mentioned in a subtask."""
        if not files_str:
            return {}
        mentioned = [f.strip() for f in files_str.split(",")]
        all_files = self._get_project_context()["files"]
        return {k: v for k, v in all_files.items() if any(m in k for m in mentioned)}

    def _parse_subtasks(self, text: str) -> list[dict]:
        """Parse subtasks from LLM output."""
        subtasks = []
        blocks = re.split(r"\[SUBTASK\]|\[/SUBTASK\]", text)
        for block in blocks:
            if not block.strip():
                continue
            task = {"raw": block}
            for line in block.split("\n"):
                if line.startswith("description:"):
                    task["description"] = line.replace("description:", "").strip()
                elif line.startswith("files:"):
                    task["files"] = line.replace("files:", "").strip()
                elif line.startswith("expected:"):
                    task["expected"] = line.replace("expected:", "").strip()
            subtasks.append(task)
        return subtasks

    def _extract_code_blocks(self, text: str) -> list[tuple[str, str]]:
        """Extract ```file:...``` code blocks from LLM output."""
        blocks = re.findall(
            r"```file:(\S+)\s*\n(.*?)```", text, re.DOTALL
        )
        return [(fname, content.strip()) for fname, content in blocks]

    def _should_ignore(self, path: Path) -> bool:
        ignored = {".git", "node_modules", "__pycache__", ".venv", "venv",
                   ".idea", ".vscode", "dist", "build"}
        return any(part in ignored for part in path.parts)
