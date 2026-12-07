.PHONY: install lint test

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src
test:
	uv run pytest -v

