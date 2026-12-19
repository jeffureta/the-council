# Contributing to `the-council`

Thank you for helping improve `the-council`!

## Development Setup

1. Fork the repository and create a feature branch.
2. Install dependencies:
   ```bash
   python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
   ```
3. Run the test suite before opening a pull request:
   ```bash
   .venv/bin/pytest -q --tb=short
   ```

## Guidelines

- **Declarative First:** Keep member definitions in `council.yaml` validated via `councilctl validate`.
- **No Secrets or Reports:** Never commit API keys, admin tokens, or generated files under `research/`.
- **Keep Tests Passing:** Update unit tests under `tests/` alongside CLI or sync changes.
