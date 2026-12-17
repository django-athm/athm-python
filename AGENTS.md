# Repository Guidelines

## Project Structure

The ATH Móvil Python SDK lives in `athm/`. Keep API requests in `client.py`, webhook handling in `webhooks.py`, and Pydantic payment and webhook schemas in `models/`. Shared exceptions and constants live in `exceptions.py` and `constants.py`.

Unit tests live in `tests/unit/`. Update the guides and API reference in `docs/` when public behavior changes.

## Development Commands

Run these commands from the repository root.

- `uv sync --locked` installs dependencies and development tools.
- `uv run pytest` runs the full suite and generates coverage reports.
- `uv run ruff check athm tests` checks lint rules and applies configured fixes.
- `uv run ruff format athm tests` formats source and tests.
- `uv run ty check athm tests` checks the library and tests.
- `uv run mypy athm` checks package types in strict mode.
- `uv run mkdocs serve` previews the documentation locally.
- `uv build` creates a wheel and source distribution in `dist/`.

## Coding Style and Naming

Use four spaces per indentation level and follow Ruff’s 100-character line limit. Use `snake_case` for functions and variables, `PascalCase` for classes, and `UPPER_CASE` for constants. Annotate parameters and return values. Write Google-style docstrings for public APIs.

## Testing Guidelines

Name files `test_<module>.py` and describe behavior in test names such as `test_create_payment_with_valid_data`. Use `pytest-httpx` to mock requests and use fake credentials. Cover successful responses and error cases.

Run `uv run pytest tests/unit/test_webhooks.py --no-cov` for a focused check. Run the full suite before submitting. Pytest includes branches in coverage and fails below 95%.

## Commits and Pull Requests

Follow Conventional Commits with an optional scope, as in `docs(readme): add webhook usage examples`. Use the pull request template to describe the change, select its type, and link the relevant issue with `Fixes #123`. Update tests and `CHANGELOG.md`, maintain coverage, and confirm that pre-commit hooks pass.
