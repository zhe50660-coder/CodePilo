# Contributing to CodePilo

Thank you for your interest in contributing to CodePilo!

## Development Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/zhe50660-coder/CodePilo.git
   cd CodePilo
   ```

2. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/macOS
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install pytest pytest-cov
   ```

## Running Tests

```bash
pytest tests/ -v
```

## Code Style

- Follow PEP 8
- Use type hints where possible
- Run `ruff check src/` before committing
- Run `black src/ tests/` to format code

## Submitting Changes

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes and add tests
4. Ensure all tests pass
5. Submit a pull request

## Reporting Issues

Please report issues on GitHub with:
- Your environment (OS, Python version)
- Steps to reproduce
- Expected vs actual behavior
