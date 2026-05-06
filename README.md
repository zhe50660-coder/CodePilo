# CodePilo

> Your Intelligent Coding Agent powered by Xiaomi MiMo — understand projects at scale, review with depth, and ship with confidence.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Powered by MiMo](https://img.shields.io/badge/Powered%20by-MiMo%20V2.5%20Pro-green.svg)](https://mimo.xiaomi.com/)

## Overview

CodePilo is a production-grade AI coding agent built on Xiaomi MiMo's flagship `mimo-v2.5-pro` model — **ranked #1 globally on Coding and Agent benchmarks (GDPVal-AA, ClawEval)**. It leverages MiMo's 1M token context window to deliver **project-wide understanding**, not just file-level suggestions.

While most AI coding tools operate at the file level, CodePilo treats your entire codebase as a living knowledge graph. Ask architectural questions, run autonomous code reviews, or let it plan and execute multi-file refactors — all powered by MiMo's industry-leading reasoning.

## Key Features

### Project-Wide Code Q&A
Feed CodePilo an entire repository and ask deep architectural questions. MiMo's 1M token context means it can reason over thousands of files simultaneously without losing fidelity.

### Autonomous Code Review
CodePilo doesn't just spot bugs — it understands intent. It reviews pull requests holistically: logic correctness, security implications, performance bottlenecks, and architectural consistency.

### Task Decomposition & Execution
Give CodePilo a high-level task ("refactor the auth module to use JWT"), and it breaks it down, plans each step, executes, and self-corrects until the goal is met.

### Architecture Analysis
Automatically generate dependency graphs, identify circular dependencies, and summarize architectural patterns across large codebases.

### Multi-Model Support
CodePilo is designed to work with any MiMo V2.5 series model:
- `mimo-v2.5-pro` — Complex reasoning, agentic tasks, code generation
- `mimo-v2.5` — Native multimodal (text + image + audio + video understanding)
- `mimo-v2.5-tts` — Voice synthesis for voice-driven coding workflows

## Why CodePilo + MiMo?

| Capability | Generic Copilot | CodePilo + MiMo |
|---|---|---|
| Context window | ~200K tokens | **1M tokens** (5x larger) |
| Coding benchmark | General purpose | **#1 globally** on GDPVal-AA & ClawEval |
| Architecture understanding | Per-file | **Project-wide** |
| Open source models | ❌ | ✅ MIT licensed |
| Chinese AI company | Various | **Xiaomi** (Fortune 500) |
| Tool-use depth | Limited | **Full function calling**, multi-step agents |

## Installation

```bash
pip install codepilo
```

Or install from source:

```bash
git clone https://github.com/zhe50660-coder/CodePilo.git
cd CodePilo
pip install -e .
```

## Configuration

Set your MiMo API key:

```bash
export MIMO_API_KEY="your-api-key-here"
```

Or use Token Plan credentials for higher rate limits:

```bash
export MIMO_API_KEY="tp-xxxxxxxx"
export MIMO_BASE_URL="https://token-plan-cn.xiaomimimo.com/v1"
```

Get your API key at [platform.xiaomimimo.com](https://platform.xiaomimimo.com/#/console/api-keys).

## Quick Start

### CLI Mode

```bash
# Analyze a project
codepilo analyze ./my-project

# Review code
codepilo review ./my-project --focus=security

# Ask a question about your codebase
codepilo ask "What is the authentication flow in this project?"

# Generate architecture diagram
codepilo architecture ./my-project
```

### Python API

```python
from codepilo import CodePilo

# Initialize with your project
pilo = CodePilo(project_path="./my-project", api_key="your-key")

# Ask project-wide questions
answer = pilo.ask("How does the payment module handle failures?")
print(answer)

# Run a code review
report = pilo.review(changes=["src/payment.py", "src/order.py"])
print(report)

# Analyze architecture
graph = pilo.analyze_architecture()
print(graph.summary)
```

## Architecture

```
CodePilo/
├── src/codepilo/
│   ├── __init__.py
│   ├── cli.py          # CLI interface
│   ├── client.py       # MiMo API client
│   ├── analyzer.py     # Code analysis engine
│   ├── reviewer.py     # Autonomous code review
│   ├── arch_analyzer.py # Architecture analysis
│   └── task_executor.py # Task decomposition & execution
├── tests/
├── docs/
├── README.md
├── requirements.txt
└── setup.py
```

## Technical Stack

- **Model**: Xiaomi MiMo V2.5 Pro (OpenAI-compatible API)
- **Language**: Python 3.10+
- **Dependencies**: `openai` SDK, `tree-sitter` for parsing, `networkx` for graph analysis

## Use Cases

### For Individual Developers
Stop context-switching between files. Ask CodePilo to trace a bug across 50 files in one shot.

### For Teams
Run automated code reviews on every PR. CodePilo checks for security, performance, and architectural drift — then posts comments directly.

### For Enterprises
Analyze code health across large monorepos. Generate architectural summaries for onboarding new team members.

## Roadmap

- [ ] VS Code extension
- [ ] GitHub Actions integration (auto-review on PR)
- [ ] GitLab / Bitbucket plugin
- [ ] Multimodal support (screenshot → code review)
- [ ] Voice-driven coding (MiMo TTS integration)
- [ ] Claude Code / Cursor native integration

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## License

MIT License — see [LICENSE](LICENSE) for details.

## Acknowledgments

Powered by [Xiaomi MiMo](https://mimo.xiaomi.com/) — Xiaomi's self-developed large language model series, V2.5.

---

**Built with ❤️ by a solo developer using Xiaomi MiMo + CodePilo**
