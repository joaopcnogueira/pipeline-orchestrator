# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Template for orchestrating Python pipelines via HTTP. Two-machine architecture: API (orchestrator) on Machine A, worker (pipeline executor) on Machine B. Dependencies managed with uv. Primary language is Portuguese (Brazilian).

## Commands

```bash
# Install dependencies
uv sync

# Machine B: run the worker
uv run uvicorn worker:app --host 0.0.0.0 --port 8001

# Machine A: configure .env with WORKER_URL, then run the API
cp .env.example .env  # edit .env with Machine B's IP
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000

# Run pipeline directly (without API/worker)
uv run python pipeline.py
```

No test framework or linter is configured.

## Architecture

- **`pipeline.py`** — The user's pipeline logic. Contains a single `run()` function that returns a result string. This is the main file to modify for each project.
- **`worker.py`** — Minimal FastAPI app for Machine B. Exposes `POST /execute` (runs `pipeline.run()`) and `GET /health`.
- **`app/main.py`** — API orchestrator for Machine A. Calls the worker via HTTP (`httpx`). Worker URL configured via `WORKER_URL` in `.env` (loaded with `python-dotenv`). `GET /health` checks both SQLite and worker reachability.
- **`app/jobs.py`** — SQLite job store (`jobs.db` at project root). Tracks job lifecycle: `pending → running → completed/failed`. Uses `threading.Lock` for write serialization.

The flow: HTTP request → `create_job()` → spawn thread → `httpx.post(WORKER_URL/execute)` → `update_job()` with result or error.

## Adapting for a New Project

Only modify `pipeline.py`: replace the body of `run()` with custom logic. The function must return a string describing the result. The API layer (`app/`) and `worker.py` should not need changes.
