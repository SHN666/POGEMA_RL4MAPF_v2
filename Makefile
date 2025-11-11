PYTHON ?= python3
PIP ?= pip

PROJECT_ROOT := $(shell pwd)

.PHONY: setup lint test reproduce bench format precommit

setup:
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements/requirements.txt
	pre-commit install

lint:
	pre-commit run black --all-files
	pre-commit run isort --all-files
	pre-commit run ruff --all-files
	pre-commit run mypy --all-files

format:
	pre-commit run black --all-files
	pre-commit run isort --all-files

test:
	pytest --cov=env --cov=agents --cov=ppe --cov=scripts --cov=tools --cov-report=term-missing

reproduce:
	$(PYTHON) scripts/reproduce.py --config configs/experiments.yaml --out results/bundles

bench:
	$(PYTHON) scripts/bench.py --config configs/baseline_maddpg.yaml

precommit:
	pre-commit run --all-files
