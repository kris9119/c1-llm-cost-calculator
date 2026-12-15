# Rules for AI coding assistants

- Setup: `uv sync`. Tests: `uv run pytest -q`. Lint: `uv run ruff check . && uv run ruff format --check .`
- Keep `calc.py` free of I/O; every formula there needs a test with a hand-worked number.
- `data/baseline.yaml` holds measurements. Never invent, round or "fix" a measured value; add a new run instead.
- No prices from memory: electricity comes from the config or `--price`, API prices only from `--api-price`.
- Don't add dependencies without asking. No network calls, no secrets, no `.env` contents in code or tests.
- Python 3.12+, type hints, ruff line length 110.
