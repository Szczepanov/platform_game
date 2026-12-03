.PHONY: venv
venv:
	uv sync

.PHONY: run
run:
	uv run python game/main.py

.PHONY: test
test:
	uv run pytest

.PHONY: lint
lint:
	uv run ruff check .
	uv run ruff format --check .

.PHONY: format
format:
	uv run ruff check --fix .
	uv run ruff format .
