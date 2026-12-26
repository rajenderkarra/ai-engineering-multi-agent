.PHONY: test integration lint format

test:
	python -m pytest tests/unit -v

integration:
	python -m pytest tests/integration -v

lint:
	ruff check .

format:
	ruff format .
