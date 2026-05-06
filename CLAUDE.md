# CLAUDE.md — CodePilo Development Guide

## Project Overview

CodePilo is an AI-powered coding agent built on Xiaomi MiMo's V2.5-Pro model. It provides project-wide code analysis, autonomous code review, architecture understanding, and task planning.

## Tech Stack

- **Language**: Python 3.10+
- **AI Model**: Xiaomi MiMo (OpenAI-compatible API)
- **Key Libraries**: `openai`, `networkx`, `click`, `rich`, `tree-sitter`
- **Testing**: `pytest`, `pytest-cov`

## Project Structure

```
CodePilo/
├── src/codepilo/           # Main package
│   ├── __init__.py
│   ├── client.py           # MiMo API wrapper
│   ├── cli.py              # CLI entry point
│   ├── analyzer.py         # Project-level code analysis
│   ├── reviewer.py          # Autonomous PR review
│   ├── arch_analyzer.py     # Dependency graph & architecture
│   └── task_executor.py     # Task decomposition
├── tests/                  # Unit tests (mirrors src structure)
├── .github/workflows/      # CI/CD
└── README.md
```

## Key Design Decisions

1. **MiMo as the core engine** — All AI capabilities flow through the `MiMoClient` wrapper, which uses the OpenAI-compatible API.
2. **1M token context** — CodePilo is designed to leverage MiMo's large context window for project-wide understanding, not just file-level analysis.
3. **Modular architecture** — Each capability (analysis, review, architecture, task execution) is a separate class, making it easy to test and extend.
4. **CLI-first** — The primary interface is the command line, with a clean Python API for programmatic use.

## Environment Variables

- `MIMO_API_KEY` — Your MiMo API key (required)
- `MIMO_BASE_URL` — Override the default API base URL (optional)

## Commands

```bash
# Analyze a project
codepilo analyze ./my-project --focus=security

# Review code
codepilo review ./my-project

# Ask about your codebase
codepilo ask "How does auth work?" ./my-project

# Plan a task
codepilo plan "Add JWT auth" ./my-project
```

## Adding New Features

1. Add the core logic in `src/codepilo/`
2. Add CLI integration in `cli.py`
3. Add tests in `tests/`
4. Update `README.md` with new feature documentation
