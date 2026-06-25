.PHONY: setup test run clean

setup:
	python -m venv .venv
	. .venv/bin/activate && pip install -e ".[dev]"

test:
	. .venv/bin/activate && python -m pytest -v

run:
	@echo "E1+ not implemented yet. E0 provides contracts, config, and seeding."

clean:
	rm -rf .pytest_cache **/__pycache__ *.egg-info src/*.egg-info
