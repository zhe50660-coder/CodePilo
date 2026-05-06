"""
CodePilo CLI — Command-line interface for CodePilo
"""

import os
import sys
import subprocess
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.markdown import Markdown

from .client import MiMoClient
from .analyzer import CodeAnalyzer
from .reviewer import CodeReviewer
from .arch_analyzer import ArchitectureAnalyzer
from .task_executor import TaskExecutor


console = Console()


def get_mimo_client() -> MiMoClient:
    """Initialize MiMo client from env or prompt."""
    api_key = os.environ.get("MIMO_API_KEY")
    if not api_key:
        console.print("[red]Error: MIMO_API_KEY not set.[/red]")
        console.print("Set it with: export MIMO_API_KEY='your-key'")
        console.print("Get your key at: https://platform.xiaomimimo.com/#/console/api-keys")
        sys.exit(1)
    return MiMoClient(api_key=api_key)


def get_file_tree(root_path: Path) -> str:
    """Get a tree-style view of the project."""
    try:
        result = subprocess.run(
            ["find", str(root_path), "-type", "f",
             "-not", "-path", "*/.git/*",
             "-not", "-path", "*/node_modules/*",
             "-not", "-path", "*/__pycache__/*",
             "-not", "-path", "*.pyc"],
            capture_output=True, text=True, timeout=10
        )
        return result.stdout
    except Exception:
        # Fallback manual walk
        lines = []
        for p in sorted(root_path.rglob("*")):
            if p.is_file() and not any(x in str(p) for x in [".git", "node_modules", "__pycache__"]):
                rel = p.relative_to(root_path)
                lines.append(str(rel))
        return "\n".join(lines)


@click.group()
@click.version_option(version="0.1.0")
def main():
    """CodePilo — AI Coding Agent powered by Xiaomi MiMo"""
    pass


@main.command()
@click.argument("path", type=click.Path(exists=True), default=".")
@click.option("--focus", "-f", default="general",
              type=click.Choice(["general", "security", "performance", "correctness"]),
              help="Area of focus for analysis")
def analyze(path, focus):
    """Analyze a code file or entire project."""
    p = Path(path)
    client = get_mimo_client()

    if p.is_file():
        code = p.read_text()
        console.print(f"[dim]Analyzing {p.name}...[/dim]")
        result = client.analyze_code(code, focus=focus)
        syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
        console.print(Panel(syntax, title=p.name, expand=False))
        console.print(Panel(Markdown(result), title="Analysis Result", expand=False))
    else:
        tree = get_file_tree(p)
        files = {}
        for f in list(p.rglob("*.py"))[:30]:
            if not any(x in str(f) for x in [".git", "node_modules", "__pycache__"]):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    files[str(f.relative_to(p))] = content
                except Exception:
                    pass

        console.print(f"[dim]Analyzing project at {p}...[/dim]")
        result = client.explain_architecture(tree, files)
        console.print(Panel(Markdown(result), title="Architecture Analysis", expand=True))


@main.command()
@click.argument("path", type=click.Path(exists=True), default=".")
@click.option("--focus", "-f", default="general",
              type=click.Choice(["general", "security", "performance", "correctness"]),
              help="Review focus area")
def review(path, focus):
    """Review code files or a diff."""
    p = Path(path)
    client = get_mimo_client()

    if p.is_file():
        code = p.read_text()
        console.print(f"[dim]Reviewing {p.name}...[/dim]")
        result = client.analyze_code(code, focus=focus)
        console.print(Panel(Markdown(result), title="Code Review", expand=True))
    else:
        # Try to get git diff for the whole project
        try:
            diff = subprocess.run(
                ["git", "diff", "HEAD"],
                capture_output=True, text=True, cwd=p, timeout=30
            ).stdout
            if diff:
                console.print(f"[dim]Reviewing uncommitted changes...[/dim]")
                result = client.review_pr(diff)
                console.print(Panel(Markdown(result), title="PR Review", expand=True))
                return
        except Exception:
            pass

        # Fall back to analyzing key files
        console.print("[yellow]No git diff found. Analyzing key files...[/yellow]")
        for f in list(p.rglob("*.py"))[:5]:
            if not any(x in str(f) for x in [".git", "__pycache__"]):
                try:
                    code = f.read_text(encoding="utf-8", errors="ignore")
                    console.print(f"\n[bold blue]--- {f.relative_to(p)} ---[/bold blue]")
                    result = client.analyze_code(code, focus=focus)
                    console.print(Panel(Markdown(result), expand=True))
                except Exception:
                    pass


@main.command()
@click.argument("question")
@click.argument("path", type=click.Path(exists=True), default=".")
def ask(question, path):
    """Ask a question about your codebase."""
    p = Path(path)
    client = get_mimo_client()

    tree = get_file_tree(p)
    files = {}
    for f in list(p.rglob("*.py"))[:20]:
        if not any(x in str(f) for x in [".git", "node_modules", "__pycache__"]):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                files[str(f.relative_to(p))] = content
            except Exception:
                pass

    console.print(f"[dim]Asking: {question}[/dim]")
    result = client.explain_architecture(tree, files)
    # Add the user's specific question
    messages = [
        {"role": "user", "content": f"Context about this project:\n\n{result}\n\n---\nMy specific question: {question}"}
    ]
    answer = client.chat(messages)
    console.print(Panel(Markdown(answer), title="Answer", expand=True))


@main.command()
@click.argument("path", type=click.Path(exists=True), default=".")
def architecture(path):
    """Analyze and visualize project architecture."""
    p = Path(path)
    client = get_mimo_client()

    tree = get_file_tree(p)
    files = {}
    for f in list(p.rglob("*.py"))[:30]:
        if not any(x in str(f) for x in [".git", "node_modules", "__pycache__"]):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                files[str(f.relative_to(p))] = content
            except Exception:
                pass

    console.print(f"[dim]Analyzing architecture of {p}...[/dim]")
    result = client.explain_architecture(tree, files)
    console.print(Panel(Markdown(result), title="Architecture Report", expand=True))


@main.command()
@click.argument("task")
@click.argument("path", type=click.Path(exists=True), default=".")
def plan(task, path):
    """Plan a development task — break it into subtasks."""
    p = Path(path)
    client = get_mimo_client()

    tree = get_file_tree(p)
    files = {}
    for f in list(p.rglob("*.py"))[:20]:
        if not any(x in str(f) for x in [".git", "node_modules", "__pycache__"]):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                files[str(f.relative_to(p))] = content[:3000]
            except Exception:
                pass

    context = f"Project structure:\n{tree}\n\nKey files:\n" + "\n".join(files.keys())
    console.print(f"[dim]Planning task: {task}[/dim]")
    subtasks = client.plan_task(task, context)

    console.print(Panel(
        "\n".join([f"[bold]{i+1}.[/bold] {t['description']}" for i, t in enumerate(subtasks)]),
        title="Task Plan",
        expand=True
    ))


if __name__ == "__main__":
    main()
