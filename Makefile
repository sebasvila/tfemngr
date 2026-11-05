PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn
WORKER := $(VENV)/bin/python -m worker.main
SEED := $(VENV)/bin/python -m backend.cli.seed
BOOTSTRAP := $(VENV)/bin/python -m backend.cli.bootstrap
ALEMBIC := $(VENV)/bin/alembic
RUFF := $(VENV)/bin/ruff
MYPY := $(VENV)/bin/mypy
PYTEST := $(VENV)/bin/pytest
COMPOSE := docker compose -f deploy/compose.yaml
COMPOSE_DEV := $(COMPOSE) --profile dev
RUFF_TARGETS := backend worker tests tools/openapi tools/e2e
ARCHITECTURE_FORMAT ?= html
ARCHITECTURE_OUTPUT_DIR ?= build

.PHONY: help install migrate seed bootstrap backend-run worker-run lint format typecheck test \
	openapi api-check check frontend-install frontend-dev frontend-build frontend-lint \
	frontend-typecheck frontend-test docker-build up down logs backup backup-verify e2e-smoke \
	delivery-smoke security-scan pdf architecture architecture-html architecture-pdf \
	dev-accounts dev-reset dev-reset-data

help:
	@printf '%s\n' \
		'Targets:' \
		'  install             Create the Python venv and install backend dependencies' \
		'  migrate             Apply Alembic migrations to the configured database' \
		'  seed                Apply idempotent synthetic seed data' \
		'  bootstrap           Create the first superuser; needs EMAIL, NAME, and a password' \
		'                      Optional: LOGIN_ID, FIRST_NAME, LAST_NAME' \
		'  backend-run         Run the FastAPI development server' \
		'  worker-run          Run the worker process' \
		'  lint                Run Python and frontend lint' \
		'  format              Format Python code' \
		'  typecheck           Run Python and frontend type checks' \
		'  test                Run Python tests' \
		'  openapi             Regenerate the OpenAPI document and typed SPA client' \
		'  api-check           Verify generated API artifacts are current' \
		'  check               Run all local checks' \
		'  frontend-install    Install frontend dependencies from the lockfile' \
		'  frontend-dev        Run the Vite development server' \
		'  frontend-build      Build the production SPA' \
		'  docker-build        Build the Compose images' \
		'  up                  Start the development Compose stack, including Mailpit' \
		'  down                Stop the Compose stack' \
		'  logs                Follow Compose logs' \
		'  backup              Create a verified backup in the running stack' \
		'  backup-verify       Verify BACKUP=/backups/... in the running stack' \
		'  e2e-smoke           Run the foundation E2E smoke against the running stack' \
		'  delivery-smoke      Run TLS, container, metrics, backup, and restore checks' \
		'  dev-accounts        List local accounts with known synthetic passwords' \
		'  security-scan       Run dependency and image scans and generate SBOMs' \
		'  pdf                 Render DOC=docs/<file>.md to build/pdf/<file>.pdf' \
		'  architecture        Render architecture: ARCHITECTURE_FORMAT=html|pdf|both' \
		'  architecture-html   Render build/architecture.html' \
		'  architecture-pdf    Render build/architecture.pdf' \
		'  dev-reset           Remove all dev volumes; requires TFEM_ENVIRONMENT=development' \
		'  dev-reset-data      Remove dev data, keeping backups and TLS'

install:
	@if [ ! -x "$(VENV)/bin/python" ]; then \
		if command -v uv >/dev/null 2>&1; then \
			uv venv --python $(PYTHON) --seed "$(VENV)"; \
		else \
			$(PYTHON) -m venv "$(VENV)"; \
		fi; \
	fi
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

migrate:
	$(ALEMBIC) -c alembic.ini upgrade head

seed:
	$(SEED)

bootstrap:
	@if [ -z "$(EMAIL)" ] || [ -z "$(NAME)" ]; then \
		echo "Usage: make bootstrap EMAIL=admin@example.com NAME='Administrator'" >&2; \
		echo "Set TFEM_BOOTSTRAP_PASSWORD for non-interactive use; otherwise the command prompts." >&2; \
		exit 2; \
	fi
	@login_id="$(LOGIN_ID)"; [ -n "$$login_id" ] || login_id="$${EMAIL%%@*}"; \
	first_name="$(FIRST_NAME)"; [ -n "$$first_name" ] || first_name="$(firstword $(NAME))"; \
	last_name="$(LAST_NAME)"; [ -n "$$last_name" ] || last_name="$(wordlist 2,$(words $(NAME)),$(NAME))"; \
	[ -n "$$last_name" ] || last_name="User"; \
	$(BOOTSTRAP) --login-id "$$login_id" --email "$(EMAIL)" \
		--first-name "$$first_name" --last-name "$$last_name"

backend-run:
	$(UVICORN) backend.main:app --reload --host 0.0.0.0 --port 8000

worker-run:
	$(WORKER)

lint:
	$(RUFF) check $(RUFF_TARGETS)
	$(RUFF) format --check $(RUFF_TARGETS)
	npm --prefix frontend run lint

format:
	$(RUFF) format $(RUFF_TARGETS)
	$(RUFF) check --fix $(RUFF_TARGETS)

typecheck:
	$(MYPY)
	npm --prefix frontend run typecheck

test:
	$(PYTEST)

openapi:
	$(VENV)/bin/python tools/openapi/build.py
	npm --prefix frontend run api:generate

api-check:
	$(VENV)/bin/python tools/openapi/build.py --check
	npm --prefix frontend run api:check

check: lint typecheck test api-check frontend-test frontend-build

frontend-install:
	npm --prefix frontend ci

frontend-dev:
	npm --prefix frontend run dev

frontend-build:
	npm --prefix frontend run build

frontend-lint:
	npm --prefix frontend run lint

frontend-typecheck:
	npm --prefix frontend run typecheck

frontend-test:
	npm --prefix frontend run test

docker-build:
	$(COMPOSE) build

up:
	$(COMPOSE_DEV) up -d --build

down:
	$(COMPOSE_DEV) down

logs:
	$(COMPOSE_DEV) logs -f

backup:
	$(COMPOSE) exec -T backup python -m backend.cli.backup create

backup-verify:
	@if [ -z "$(BACKUP)" ]; then \
		echo "Usage: make backup-verify BACKUP=/backups/tfemngr-backup-..." >&2; \
		exit 2; \
	fi
	$(COMPOSE) exec -T backup python -m backend.cli.backup verify "$(BACKUP)"

e2e-smoke:
	$(VENV)/bin/python tools/e2e/foundation_smoke.py

delivery-smoke:
	$(VENV)/bin/python tools/e2e/delivery_smoke.py

dev-accounts:
	@$(COMPOSE_DEV) ps -q api | grep -q . || { \
		echo "The development API container is not running. Run 'make up' first." >&2; \
		exit 1; \
	}
	$(COMPOSE_DEV) exec -T api python -m backend.cli.accounts

security-scan:
	tools/security/scan.sh

pdf:
	@if [ -z "$(DOC)" ]; then \
		echo "Usage: make pdf DOC=docs/runbook.md [OUT=build/pdf/runbook.pdf]" >&2; \
		exit 2; \
	fi
	@PDF_OUT="$(OUT)" tools/docs/build-pdf.sh "$(DOC)"

architecture:
	@case "$(ARCHITECTURE_FORMAT)" in \
		html) $(MAKE) architecture-html ;; \
		pdf) $(MAKE) architecture-pdf ;; \
		both) $(MAKE) architecture-pdf ;; \
		*) echo "Usage: make architecture ARCHITECTURE_FORMAT=html|pdf|both" >&2; exit 2 ;; \
	esac

architecture-html:
	@mkdir -p "$(abspath $(ARCHITECTURE_OUTPUT_DIR))"
	ARCHITECTURE_HTML_OUTPUT="$(abspath $(ARCHITECTURE_OUTPUT_DIR))/architecture.html" \
		tools/architecture-html/build.sh

architecture-pdf:
	@mkdir -p "$(abspath $(ARCHITECTURE_OUTPUT_DIR))"
	ARCHITECTURE_HTML_OUTPUT="$(abspath $(ARCHITECTURE_OUTPUT_DIR))/architecture.html" \
	ARCHITECTURE_PDF_OUTPUT="$(abspath $(ARCHITECTURE_OUTPUT_DIR))/architecture.pdf" \
		tools/architecture-pdf/build.sh

dev-reset:
	tools/dev/reset-data.sh all

dev-reset-data:
	tools/dev/reset-data.sh data
