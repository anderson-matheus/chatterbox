# ChatterBox developer shortcuts. Run `make help` to list targets.
.DEFAULT_GOAL := help
.PHONY: help up down logs build test test-backend test-frontend \
        lint fmt typecheck install-hooks

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

up: ## Start the full stack with hot reload (docker compose up --build)
	docker compose up --build

down: ## Stop and remove containers
	docker compose down

logs: ## Tail logs from all services
	docker compose logs -f

build: ## Build all images
	docker compose build

test: test-backend test-frontend ## Run all tests (hermetic, in containers)

test-backend: ## Run backend tests (pytest)
	docker compose run --rm backend pytest -q

test-frontend: ## Run frontend tests (vitest)
	docker compose run --rm frontend npm test

lint: ## Lint backend (ruff) and frontend (eslint)
	docker compose run --rm backend ruff check .
	docker compose run --rm frontend npm run lint

typecheck: ## Type-check backend (mypy) and frontend (tsc)
	docker compose run --rm backend mypy .
	docker compose run --rm frontend npm run typecheck

fmt: ## Auto-format backend (ruff) and frontend (prettier)
	docker compose run --rm backend ruff format .
	docker compose run --rm frontend npm run format

install-hooks: ## Install the git pre-commit hooks
	pre-commit install
