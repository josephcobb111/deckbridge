# AGENTS.md

`deckbridge` is a Python package for building customizable presentations and exporting them to PowerPoint (`.pptx`) and Google Slides.

This file provides repository instructions for coding agents (e.g., Antigravity/Gemini, Codex/ChatGPT, and similar tools).

## Workflow Guidelines
- **Branching:** `main` is protected and rejects direct pushes. Always create a feature branch before committing and open a pull request into `main`.
- **Scope & Communication:** Keep responses concise, avoid unnecessary changes outside the requested task, and ask for clarification when requirements are ambiguous.
- **Secrets:** Never read, print, or commit credentials or tokens (e.g., `credentials.json`, `token.pickle`, `.env`).

## Execution Environment
Run project commands in the `deckbridge` conda environment:
```bash
conda run -n deckbridge <command>
```

## Common Commands
- **Tests:**
  ```bash
  pytest
  ```
  `pyproject.toml` configures `--cov=src -vv -ra --cov-report=html --verbose --cov-fail-under=80` by default.
- **Linting & Quality Checks:**
  ```bash
  pre-commit run --all-files
  ```
  Configured hooks include `ruff`, `ruff-format`, `black`, `isort`, `flake8`, `mypy`, whitespace/debug fixers, and `check-manifest`. Configuration lives in `pyproject.toml` and `setup.cfg`.
- **Docs:**
  ```bash
  ./make_docs.sh
  ```
  Builds Sphinx docs (Furo theme + MyST) from `docs/`.

## Repository Structure
- `src/deckbridge/`: Core package code
  - `auth/`: Google OAuth2 authentication (`google_auth.py`), session setup, and Drive folder helpers
  - `backends/`: PPTX and Google Slides backends
  - `deck/`: `Deck`, `DeckConfig`, `ChartBlock`, `ChartSpec`, and `LayoutSpec`
  - `layouts/`: Layout registry (`registry.py`)
  - `renderers/`: Common, PPTX, and Google Slides rendering modules
  - `templates/`: Default `.pptx` template
  - `themes/`: Default theme styling (`default.py`)
- `tests/`: Pytest test suite
- `notebooks/`: Demo and exploration scripts (`demo.py`, `explore_googleapi.py`)
- `docs/`: Sphinx documentation
- `pyproject.toml`: Build metadata, optional dependencies, and tool configuration
- `requirements.txt`: Runtime dependencies
- `CHANGELOG.md`: Release history
- `src/deckbridge/_version.py` & `versioneer.py`: Package versioning

## Code Conventions
- Max line length: `140` characters (enforced by `ruff` and `black`).
- Docstrings: Follow Google style.
- Imports: Use absolute imports (not relative imports); keep sorted with `isort --profile black`.
- Test coverage: Maintain at least `80%` coverage per `pyproject.toml`.
- Packaging: Update `MANIFEST.in` when adding non-Python package data files (`check-manifest` runs in pre-commit).
