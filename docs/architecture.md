# Architecture

## Local-First Principle
- The system is designed as a local-first AI-driven job prospecting platform.
- The local SQLite database is the single source of truth.
- Google Sheets is a projection layer for operational views, never the primary datastore.

## Core Components
- **Webcrawler**: Fetches job data from multiple sources, with Crawl4AI as the primary crawler direction.
- **Local Model Layer**: Handles enrichment, normalization, scoring, and classification using deterministic code and local models (Qwen3.5 primary, Nemotron-Cascade-2-30B-A3B secondary).
- **Persistence Layer**: All evidence and model outputs are stored in the local SQLite database.
- **Sync Layer**: Projects local data to external operational views (e.g., Google Sheets) in a repeatable, idempotent way.

## Separation of Concerns
- Crawler adapters must not contain business scoring logic.
- Model enrichment modules must not own persistence logic.
- Sync modules must not become the source of truth.
- CLI entrypoints must stay thin.
- Parsing, normalization, enrichment, scoring, persistence, and sync must stay separated.

## Simplicity and Inspectability
- Prefer simple, real implementations over unnecessary abstraction.
- Preserve clear data flow and explicit contracts between layers.
- Avoid hidden coupling.

## Current Direction
- Broad inclusion before filtering.
- All ESN-like companies and all companies employing or hiring professionals are included by default.
- Geography is profile-driven; any user-configured location is supported.
- Toulouse is only the original author's historical demo geography, not a product default.
- No role family, including developer, AI, data or tech, is privileged unless the active TargetProfile explicitly asks for it.
- Full-remote remains in scope everywhere.
- Crawl4AI is the primary crawler direction.

## CLI and Workflow
- All core operations are exposed via CLI commands and validated with repository-native scripts:
  - `python dev.py install`
  - `python dev.py bootstrap`
  - `python dev.py serve`
  - `python dev.py test`
  - `python dev.py validate`
  - `python .\launch_tests.py`
- All validation must be rerun on the current repository state before claiming readiness.

## Task Boundedness
- All prompt-driven and implementation work must be small, bounded, and inspectable.
