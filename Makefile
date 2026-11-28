.PHONY: setup dev demo test test-e2e lint typecheck build clean inspect-sources process-bixi-2024 db-up db-migrate-up db-down engines-test screenshots

export CGO_ENABLED ?= 0

ifneq ($(wildcard .env),)
include .env
export
endif

setup:
	@go version
	@node --version
	@python3 --version
	@pnpm --version
	pnpm install --frozen-lockfile
	pnpm --filter @veloatlas/web exec playwright install chromium
	uv sync --locked

dev demo:
	python3 scripts/dev.py

test:
	go test ./...
	uv run --locked python -m unittest discover -s pipelines/acquisition -p 'test_*.py'
	uv run --locked python -m unittest discover -s pipelines/infrastructure -p 'test_*.py'
	pnpm --filter @veloatlas/web typecheck
	cargo test --locked --manifest-path engines/trip-processor/Cargo.toml
	cargo test --locked --manifest-path engines/network-analyzer/Cargo.toml

test-e2e:
	pnpm --filter @veloatlas/web test:e2e

lint:
	@test -z "$$(gofmt -l services/api/*.go cmd/migrate/*.go database/migrations/*.go)" || (gofmt -l services/api/*.go cmd/migrate/*.go database/migrations/*.go; exit 1)
	go vet ./...
	cargo fmt --all --check --manifest-path engines/trip-processor/Cargo.toml
	cargo fmt --all --check --manifest-path engines/network-analyzer/Cargo.toml
	pnpm --filter @veloatlas/web lint

typecheck:
	go vet ./...
	pnpm --filter @veloatlas/web typecheck

build:
	mkdir -p dist
	go build -o dist/veloatlas ./services/api
	pnpm --filter @veloatlas/web build
	cargo build --locked --release --manifest-path engines/trip-processor/Cargo.toml
	cargo build --locked --release --manifest-path engines/network-analyzer/Cargo.toml

clean:
	rm -rf dist apps/web/.next engines/trip-processor/target engines/network-analyzer/target

inspect-sources:
	python3 pipelines/acquisition/inspect_sources.py --help

process-bixi-2024:
	uv run --locked python pipelines/trips/process_bixi_2024.py data/raw/bixi/bixi_trips_2024.zip

engines-test:
	cargo test --locked --manifest-path engines/trip-processor/Cargo.toml
	cargo test --locked --manifest-path engines/network-analyzer/Cargo.toml

db-up:
	docker compose up -d database

db-migrate-up:
	go run ./cmd/migrate

db-down:
	docker compose down

screenshots:
	node scripts/capture_showcase.js
	node scripts/render_terminal_screenshot.js
