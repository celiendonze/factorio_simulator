# AGENTS.md — factorio_simulator

## Setup

- **Package manager**: `uv`. Install deps with `uv sync` (creates `.venv` automatically).
- **Python**: 3.12+ (pinned in `.python-version`).
- **Dependencies**: flask, loguru, numpy, tqdm (see `pyproject.toml`).

## Layout

| Directory | Purpose |
|-----------|---------|
| `src/factorio_simulator/` | Library package (PEP 420 namespace, `py.typed` present). Currently a stub with `hello()`. |
| `app/main.py` | Flask web server entrypoint. Runs on `0.0.0.0:5000`. |
| `app/templates/` and `app/static/` | Flask HTML template and CSS. |
| `scripts/` | CLI utilities — not part of the library or app. |
| `data/` | Factorio JSON data files (items, recipes, raw dump). |

## Running Things

- **Start web server**: `python app/main.py` (debug mode, port 5000).
- **Run simulation loop**: `python scripts/simple_loop.py` — simulates Factorio quality/recycling mechanics using numpy random.
- **Extract data**: `python scripts/main.py` — reads `data/data-raw-dump.json`, splits into `items.json` and `recipes.json`.
- **Note**: `app/main.py` duplicates `app = Flask(__name__)` on lines 5-10; the second call overrides the first with explicit static config. If you touch this file, deduplicate the instantiation.

## Toolchain

- No test framework, linter, formatter, type checker, or CI configured yet.
- No `__init__.py` imports in `scripts/` — treat those files as standalone entrypoints.

## Data

- `data/data-raw-dump.json` is the raw source of truth for Factorio items and recipes.
- `data/items.json` and `data/recipes.json` are derived outputs from `scripts/main.py`.
