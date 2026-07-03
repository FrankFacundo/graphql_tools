# DBeaver-for-GraphQL — dev orchestration
#
# Python backend (Strawberry + SQLite) on :4000, React/TS frontend (Vite) on :5173.

VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: setup setup-backend setup-web seed backend web dev clean

## Install everything (Python venv + npm) and seed the database.
setup: setup-backend setup-web seed

setup-backend:
	python3 -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r backend/requirements.txt

setup-web:
	npm install

## (Re)generate the SQLite database with reproducible synthetic data.
seed:
	$(PY) -m backend.seed

## Run the GraphQL API + GraphiQL on http://localhost:4000/graphql
backend:
	$(PY) -m backend.server

## Run the Vite dev server (Schema Graph + Query Runner) on http://localhost:5173
web:
	npm run dev:web

## Run backend and frontend together.
dev:
	@echo "Starting backend (:4000) and web (:5173)..."
	@$(PY) -m backend.server & \
	 npm run dev:web; \
	 kill %1 2>/dev/null || true

clean:
	rm -rf $(VENV) node_modules web/node_modules backend/data/bank.db*
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
