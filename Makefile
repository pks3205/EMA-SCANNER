.PHONY: dev backend frontend test lint icons

ROOT := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))

icons:
	python3 scripts/make_icons.py

backend:
	cd $(ROOT)backend && PYTHONPATH=. python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000

frontend:
	cd $(ROOT)frontend && npm run dev

test:
	cd $(ROOT)backend && PYTHONPATH=. python3 -m pytest -q
	cd $(ROOT)frontend && npm test

lint:
	cd $(ROOT)backend && python3 -m ruff check app tests || true
	cd $(ROOT)frontend && npm run typecheck
