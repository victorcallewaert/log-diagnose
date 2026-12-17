.PHONY: install lint test eval

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src
test:
	uv run pytest -v
eval:
	uv run python evals/run_evals.py
