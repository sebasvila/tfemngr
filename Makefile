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
HV_PROJECT ?= tfemngr-hv
HV_HTTP_PORT ?= 8081
HV_HTTPS_PORT ?= 8444
HV_MAILPIT_HTTP_PORT ?= 8026
HV_MAILPIT_SMTP_PORT ?= 1026
HV_PUBLIC_BASE_URL ?= http://localhost:$(HV_HTTP_PORT)
HV_WEB_ORIGINS ?= http://localhost:$(HV_HTTP_PORT),https://localhost:$(HV_HTTPS_PORT),http://127.0.0.1:$(HV_HTTP_PORT),https://127.0.0.1:$(HV_HTTPS_PORT)
HV_ENV = TFEM_WEB_HTTP_PORT=$(HV_HTTP_PORT) TFEM_WEB_HTTPS_PORT=$(HV_HTTPS_PORT) TFEM_MAILPIT_HTTP_PORT=$(HV_MAILPIT_HTTP_PORT) TFEM_MAILPIT_SMTP_PORT=$(HV_MAILPIT_SMTP_PORT) TFEM_PUBLIC_BASE_URL=$(HV_PUBLIC_BASE_URL) TFEM_WEB_ORIGINS=$(HV_WEB_ORIGINS)
COMPOSE_HV := $(HV_ENV) docker compose -p $(HV_PROJECT) -f deploy/compose.yaml -f deploy/compose.human-verify.yaml --profile dev
VOLUME_PROJECT ?= tfemngr-volume
VOLUME_HTTP_PORT ?= 8082
VOLUME_HTTPS_PORT ?= 8445
VOLUME_MAILPIT_HTTP_PORT ?= 8027
VOLUME_MAILPIT_SMTP_PORT ?= 1027
VOLUME_PUBLIC_BASE_URL ?= http://localhost:$(VOLUME_HTTP_PORT)
VOLUME_WEB_ORIGINS ?= http://localhost:$(VOLUME_HTTP_PORT),https://localhost:$(VOLUME_HTTPS_PORT),http://127.0.0.1:$(VOLUME_HTTP_PORT),https://127.0.0.1:$(VOLUME_HTTPS_PORT)
VOLUME_ENV = TFEM_WEB_HTTP_PORT=$(VOLUME_HTTP_PORT) TFEM_WEB_HTTPS_PORT=$(VOLUME_HTTPS_PORT) TFEM_MAILPIT_HTTP_PORT=$(VOLUME_MAILPIT_HTTP_PORT) TFEM_MAILPIT_SMTP_PORT=$(VOLUME_MAILPIT_SMTP_PORT) TFEM_PUBLIC_BASE_URL=$(VOLUME_PUBLIC_BASE_URL) TFEM_WEB_ORIGINS=$(VOLUME_WEB_ORIGINS)
COMPOSE_VOLUME := $(VOLUME_ENV) docker compose -p $(VOLUME_PROJECT) -f deploy/compose.yaml -f deploy/compose.volume.yaml --profile dev
VOLUME_SEED ?= 20261217
VOLUME_SCALE ?= 1
VOLUME_ANCHOR ?=
VOLUME_ARGS = --seed $(VOLUME_SEED) --scale $(VOLUME_SCALE) $(if $(VOLUME_ANCHOR),--anchor $(VOLUME_ANCHOR),)
FIXTURE_LEVEL ?= 2
FIXTURE_SCENARIO ?=
FIXTURE_ANCHOR ?=
FIXTURE_TARGET = $(if $(FIXTURE_SCENARIO),--scenario $(FIXTURE_SCENARIO),--level $(FIXTURE_LEVEL))
FIXTURE_ARGS = $(FIXTURE_TARGET) $(if $(FIXTURE_ANCHOR),--anchor $(FIXTURE_ANCHOR),)
RUFF_TARGETS := backend worker tests tools/openapi tools/e2e
ARCHITECTURE_FORMAT ?= html
ARCHITECTURE_OUTPUT_DIR ?= build
COVERAGE := --cov=backend --cov=worker --cov-report=term-missing --cov-fail-under=80
SCHEMA_CHECK_DB ?= /tmp/tfemngr-schema-check.db

.PHONY: help install migrate seed bootstrap backend-run worker-run maintenance lint format typecheck test test-load schema-check \
	openapi api-check check frontend-install frontend-dev frontend-build frontend-build-only frontend-lint \
	frontend-typecheck frontend-test frontend-audit visual visual-install docker-build up down logs backup backup-verify e2e-smoke \
	delivery-smoke security-scan pdf architecture architecture-html architecture-pdf \
	dev-accounts dev-reset dev-reset-data fixture fixture-status fixture-verify human-verify-fixtures \
	human-verify-up human-verify-continue \
	human-verify-accounts human-verify-fixture human-verify-logs human-verify-down \
	human-verify-reset volume-up volume-down volume-fixture volume-verify volume-status \
	volume-accounts volume-baseline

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
		'  maintenance         Prune expired sessions and account tokens' \
		'  lint                Run Python and frontend lint' \
		'  format              Format Python code' \
		'  typecheck           Run Python and frontend type checks' \
		'  test                Run Python tests with coverage' \
		'  test-load           Run the peak-call committee load benchmark' \
		'  schema-check        Verify migrations match the SQLAlchemy metadata' \
		'  openapi             Regenerate the OpenAPI document and typed SPA client' \
		'  api-check           Verify generated API artifacts are current' \
		'  check               Run all local checks' \
		'  frontend-install    Install frontend dependencies from the lockfile' \
		'  frontend-audit      Audit frontend dependencies' \
		'  frontend-dev        Run the Vite development server' \
		'  frontend-build      Build the production SPA' \
		'  visual              Run the Playwright visual checks' \
		'  visual-install      Install the Playwright Chromium browser' \
		'  docker-build        Build the Compose images' \
		'  up                  Start the development Compose stack, including Mailpit' \
		'  down                Stop the Compose stack' \
		'  logs                Follow Compose logs' \
		'  backup              Create a verified backup in the running stack' \
		'  backup-verify       Verify BACKUP=/backups/... in the running stack' \
		'  e2e-smoke           Run the foundation E2E smoke against the running stack' \
		'  delivery-smoke      Run TLS, container, metrics, backup, and restore checks' \
		'  dev-accounts        List local accounts with known synthetic passwords' \
		'  fixture             Apply P2.9 fixture levels or a scenario (FIXTURE_LEVEL=0..2, FIXTURE_SCENARIO=<name>)' \
		'  fixture-status      Show fixture status and catalogue checks' \
		'  fixture-verify      Verify the fixture data catalogue' \
		'  human-verify-fixtures  Apply P2.9 fixture levels inside the HV stack' \
		'  human-verify-up     Recreate the isolated HV stack from empty volumes and load fixture' \
		'  human-verify-continue  Start the existing HV stack without resetting data' \
		'  human-verify-accounts  Print human-verification accounts and MFA secrets' \
		'  human-verify-fixture   Re-run the human-verification fixture' \
		'  human-verify-logs   Follow human-verification API and worker logs' \
		'  human-verify-down   Stop the human-verification stack' \
		'  human-verify-reset  Remove only human-verification volumes and recreate' \
		'  volume-up           Recreate the isolated realistic-volume stack and load its fixture' \
		'  volume-fixture      Apply the volume fixture profile (VOLUME_SEED=..., VOLUME_SCALE=1..4)' \
		'  volume-verify       Verify the volume fixture invariants and counts' \
		'  volume-status       Show the volume manifest summary' \
		'  volume-accounts     Print the volume walk personas and MFA secrets' \
		'  volume-baseline     Record the diagnostic API and browser baseline in build/volume/' \
		'  volume-down         Stop the volume stack, keeping its volumes' \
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

maintenance:
	$(VENV)/bin/python -m backend.cli.maintenance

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
	$(PYTEST) $(COVERAGE)

test-load:
	$(PYTEST) -o addopts="" -m load

schema-check:
	rm -f $(SCHEMA_CHECK_DB)
	TFEM_DATABASE_URL=sqlite:///$(SCHEMA_CHECK_DB) $(ALEMBIC) -c alembic.ini upgrade head
	TFEM_DATABASE_URL=sqlite:///$(SCHEMA_CHECK_DB) $(ALEMBIC) -c alembic.ini check

openapi:
	$(VENV)/bin/python tools/openapi/build.py
	npm --prefix frontend run api:generate

api-check:
	$(VENV)/bin/python tools/openapi/build.py --check
	npm --prefix frontend run api:check

check: lint typecheck test schema-check api-check frontend-test frontend-audit frontend-build-only

frontend-install:
	npm --prefix frontend ci

frontend-dev:
	npm --prefix frontend run dev

frontend-build:
	npm --prefix frontend run build

frontend-build-only:
	npm --prefix frontend run build:only

frontend-lint:
	npm --prefix frontend run lint

frontend-typecheck:
	npm --prefix frontend run typecheck

frontend-test:
	npm --prefix frontend run test

frontend-audit:
	npm --prefix frontend audit --audit-level=high

visual:
	npm --prefix frontend run visual

visual-install:
	cd frontend && npx playwright install chromium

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

fixture:
	$(VENV)/bin/python -m backend.cli.fixtures apply $(FIXTURE_ARGS)

fixture-status:
	$(VENV)/bin/python -m backend.cli.fixtures status

fixture-verify:
	$(VENV)/bin/python -m backend.cli.fixtures verify

human-verify-fixtures:
	$(COMPOSE_HV) exec -T api python -m backend.cli.fixtures apply $(FIXTURE_ARGS)

human-verify-up:
	$(COMPOSE_HV) down -v
	$(COMPOSE_HV) up -d --build
	@printf 'Waiting for the human-verification API'
	@for i in $$(seq 1 90); do \
		if $(COMPOSE_HV) exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2).read()" >/dev/null 2>&1; then \
			echo " ready."; \
			break; \
		fi; \
		if [ $$i -eq 90 ]; then \
			echo " failed."; \
			echo "The human-verification API did not become ready." >&2; \
			exit 1; \
		fi; \
		printf '.'; \
		sleep 2; \
	done
	$(COMPOSE_HV) exec -T api python -m backend.cli.human_verification fixture
	@printf '\nHuman verification stack ready.\n  Application: %s\n  Mailpit: http://localhost:%s\n\n' "$(HV_PUBLIC_BASE_URL)" "$(HV_MAILPIT_HTTP_PORT)"

human-verify-continue:
	$(COMPOSE_HV) up -d

human-verify-accounts:
	$(COMPOSE_HV) exec -T api python -m backend.cli.human_verification accounts

human-verify-fixture:
	$(COMPOSE_HV) exec -T api python -m backend.cli.human_verification fixture

human-verify-logs:
	$(COMPOSE_HV) logs -f api worker

human-verify-down:
	$(COMPOSE_HV) down

human-verify-reset:
	$(MAKE) human-verify-up

volume-fixture:
	$(COMPOSE_VOLUME) exec -T api python -m backend.cli.volume apply $(VOLUME_ARGS)

volume-verify:
	$(COMPOSE_VOLUME) exec -T api python -m backend.cli.volume verify

volume-status:
	$(COMPOSE_VOLUME) exec -T api python -m backend.cli.volume status

volume-accounts:
	$(COMPOSE_VOLUME) exec -T api python -m backend.cli.volume accounts

volume-up:
	$(COMPOSE_VOLUME) down -v
	$(COMPOSE_VOLUME) up -d --build
	@printf 'Waiting for the volume API'
	@for i in $$(seq 1 90); do \
		if $(COMPOSE_VOLUME) exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2).read()" >/dev/null 2>&1; then \
			echo " ready."; \
			break; \
		fi; \
		if [ $$i -eq 90 ]; then \
			echo " failed."; \
			echo "The volume API did not become ready." >&2; \
			exit 1; \
		fi; \
		printf '.'; \
		sleep 2; \
	done
	$(MAKE) volume-fixture
	$(MAKE) volume-verify
	@printf '\nRealistic volume stack ready.\n  Application: %s\n  Mailpit: http://localhost:%s\n  Fixture seed: %s  Scale: %s\n\n' "$(VOLUME_PUBLIC_BASE_URL)" "$(VOLUME_MAILPIT_HTTP_PORT)" "$(VOLUME_SEED)" "$(VOLUME_SCALE)"

volume-baseline:
	@mkdir -p build/volume
	$(COMPOSE_VOLUME) exec -T api python -m backend.cli.volume status --json > build/volume/manifest.json
	@db_size=$$($(COMPOSE_VOLUME) exec -T api python -c "import os; print(os.path.getsize('/data/tfemngr.db'))"); \
		$(VENV)/bin/python -m backend.cli.volume_baseline --base-url $(VOLUME_PUBLIC_BASE_URL) --manifest build/volume/manifest.json --database-size $$db_size > build/volume/api-baseline.json
	node tools/volume/baseline_ui.mjs --base-url $(VOLUME_PUBLIC_BASE_URL) --manifest build/volume/manifest.json --output build/volume/ui-baseline.json

volume-down:
	$(COMPOSE_VOLUME) down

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
