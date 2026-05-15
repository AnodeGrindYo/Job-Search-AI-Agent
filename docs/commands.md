# Command Reference

This document is the exhaustive command reference for the current repository
state. It covers repository workflow commands, the installed
`fastjobcrawler` CLI, helper scripts, UI scripts, and CI validation commands.

Rules:

- Run commands from the repository root unless a command explicitly says
  otherwise.
- Use the repository `.venv`.
- Use `python dev.py validate` before claiming a change is ready.
- Tests must use `unittest` or repository-native wrappers only. Do not use
  `pytest`.
- In command tables, `*` marks a required option.
- Google Sheets commands treat Sheets as a projection layer only. SQLite
  remains the source of truth.

## Environment Setup

| Command | Purpose |
| --- | --- |
| `python -m venv .venv` | Create the repository-local virtual environment. |
| `.\.venv\Scripts\Activate.ps1` | Activate the virtual environment in Windows PowerShell when execution policy allows it. |
| `.\.venv\Scripts\python.exe dev.py install` | Windows-safe install path when PowerShell activation is blocked. |
| `.\.venv\Scripts\activate.bat` | Activate the virtual environment from `cmd.exe`. |
| `source .venv/bin/activate` | Activate the virtual environment on macOS/Linux shells. |

## Repository Workflow Commands

These commands are implemented by [dev.py](/c:/PERSO/FASTJOBCRAWLER/dev.py).
They are the canonical local workflow.

| Command | Options | Purpose |
| --- | --- | --- |
| `python dev.py install` | none | Install the package in editable mode and, when `ui/package.json` exists, install the repo-local UI toolchain under `.tmp/nodeenv`. |
| `python dev.py bootstrap` | `--root-dir` | Create the runtime directory and SQLite database. |
| `python dev.py serve` | `--root-dir`, `--host`, `--port` | Build the UI bundle, bootstrap runtime state, and start the local desktop host UI/API. |
| `python dev.py test` | none | Run the full Python `unittest` suite. |
| `python dev.py validate` | none | Run tracking governance validation, full tests, UI build, and bootstrap smoke check. |

## Installed CLI

After `python dev.py install`, the package exposes `fastjobcrawler`.
All commands accept the root-level option `--root-dir` before the command group:

```powershell
fastjobcrawler --root-dir . config show
```

The same CLI can also be invoked as a Python module with
`python -m app.cli` or `python -m app.cli.main`; prefer the installed
`fastjobcrawler` entrypoint for normal use.

### Server

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler serve` | `--host`, `--port` | Start the FastAPI server for the local web API. |

### Configuration And Database

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler config show` | none | Print resolved configuration. |
| `fastjobcrawler db init` | none | Create the local SQLite database if needed. |

### Applications

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler applications upsert` | `--opening-id`, `--company-id`, `--status`, `--application-date`, `--channel`, `--notes` | Create or update an application record tied to an opening or company. |
| `fastjobcrawler applications list` | `--status`, `--company-id`, `--opening-id`, `--limit` | List applications as JSON with optional filters. |
| `fastjobcrawler applications inspect` | `*--application-id` | Inspect one application as JSON. |
| `fastjobcrawler applications update` | `*--application-id`, `--status`, `--application-date`, `--channel`, `--notes` | Partially update one application. |
| `fastjobcrawler applications export` | `*--format`, `*--output`, `--status`, `--company-id`, `--opening-id`, `--limit` | Export applications to CSV or JSON. |
| `fastjobcrawler applications export-sheets` | `*--spreadsheet-id`, `--worksheet-name`, `--status`, `--company-id`, `--opening-id`, `--limit` | Export applications to a Google Sheets worksheet. |
| `fastjobcrawler applications sync-sheet` | `*--spreadsheet-id`, `--worksheet-name`, `--status`, `--company-id`, `--opening-id`, `--limit` | Full-refresh applications into a Google Sheets worksheet. |
| `fastjobcrawler applications create-from-opening` | `*--opening-id`, `*--status`, `--notes`, `--channel`, `--application-date` | Create an idempotent application from an existing opening. |
| `fastjobcrawler applications create-from-company` | `*--company-id`, `*--status`, `--notes`, `--channel`, `--application-date` | Create an idempotent spontaneous application from an existing company. |
| `fastjobcrawler applications mark-status-and-sync` | `*--application-id`, `*--status`, `*--spreadsheet-id`, `--worksheet-name`, `--notes`, `--channel` | Update application status and sync to Sheets. |
| `fastjobcrawler applications shortlist-export` | `*--format`, `*--output`, `--status`, `--company-id`, `--opening-id`, `--channel`, `--limit`, `--include-notes` | Export an actionable shortlist to CSV or JSON. |

### Companies

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler companies list` | `--canonical-name`, `--limit` | List companies. |
| `fastjobcrawler companies inspect` | `*--company-id` | Inspect one company. |
| `fastjobcrawler companies update` | `*--company-id`, `--name`, `--canonical-name`, `--domain`, `--siret-or-identifier`, `--company-type`, `--sector`, `--size-band`, `--headquarters-city`, `--has-toulouse-presence`, `--toulouse-relevance-score`, `--careers-url`, `--ats-type`, `--spontaneous-application-possible`, `--spontaneous-application-url`, `--spontaneous-application-email`, `--best-positioning-angle`, `--secondary-positioning-angle`, `--fit-score`, `--priority-score`, `--last-investigated-at`, `--next-refresh-at`, `--notes`, `--inclusion-reason`, `--created-at`, `--updated-at` | Partially update one company. |
| `fastjobcrawler companies upsert` | `*--name`, `*--canonical-name`, `--domain`, `--headquarters-city`, `--has-toulouse-presence`, `--careers-url`, `--notes`, `--company-type`, `--sector`, `--size-band` | Create or update a company by canonical name. |
| `fastjobcrawler companies import-csv` | `*--csv-file`, `--name-column`, `--city-column`, `--type-column`, `--url-column`, `--default-city`, `--default-type`, `--skip-sources` | Import companies from CSV and optionally create source records. |
| `fastjobcrawler companies sync-from-openings` | none | Synchronize company records from persisted openings. |
| `fastjobcrawler companies build-intelligence` | `--company-id`, `--canonical-name`, `--only-missing`, `--limit` | Build company intelligence snapshots. |
| `fastjobcrawler companies harvest-intelligence` | `--company-id`, `--canonical-name`, `--only-missing`, `--limit`, `--max-pages-per-company`, `--include-opening-urls`, `--include-source-urls`, `--dry-run` | Harvest evidence pages for company intelligence. |
| `fastjobcrawler companies sync-sheet` | `*--spreadsheet-id`, `--worksheet-name`, `--company-type`, `--has-toulouse-presence`, `--limit` | Sync companies to a Google Sheets worksheet. |
| `fastjobcrawler companies shortlist-export` | `*--format`, `*--output`, `--canonical-name`, `--company-type`, `--sector`, `--headquarters-city`, `--has-toulouse-presence`, `--min-fit-score`, `--min-priority-score`, `--only-without-application`, `--only-with-openings`, `--limit`, `--include-notes` | Export an actionable company shortlist. |

### Openings

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler openings list` | `--company`, `--source-id`, `--source-name`, `--normalized-title`, `--remote-type`, `--location`, `--min-score`, `--status`, `--limit`, `--order` | List job openings. |
| `fastjobcrawler openings inspect` | `*--opening-id` | Inspect one job opening. |
| `fastjobcrawler openings export` | `*--format`, `*--output`, `--company`, `--source-name`, `--remote-type`, `--min-score`, `--limit` | Export openings to CSV or JSON. |
| `fastjobcrawler openings export-sheets` | `*--spreadsheet-id`, `--worksheet-name`, `--company`, `--source-name`, `--remote-type`, `--min-score`, `--limit` | Export openings to a Google Sheets worksheet. |
| `fastjobcrawler openings sync-sheet` | `*--spreadsheet-id`, `--worksheet-name`, `--company`, `--source-name`, `--remote-type`, `--min-score`, `--limit` | Full-refresh openings into a Google Sheets worksheet. |

### Sources

Shared source selection options are `--source-id`, `--source-name`,
`--source-type`, `--root-url`, `--status`, `--access-mode`,
`--crawl-priority`, and `--target-scope`.

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler sources seed` | none | Register curated local source definitions. |
| `fastjobcrawler sources list` | `--source-type`, `--status`, `--access-mode`, `--brief`, `--sites` | List registered sources. |
| `fastjobcrawler sources select` | shared source selection options | Dry-run crawl target selection. |
| `fastjobcrawler sources prepare-run` | shared source selection options, `--generated-at` | Prepare a metadata-only crawl-run payload. |
| `fastjobcrawler sources inspect` | `--source-id`, `--source-name`, `--source-type`, `--root-url` | Inspect one registered source and resolved crawl planning metadata. |
| `fastjobcrawler sources readiness` | `--source-type`, `--status`, `--access-mode`, `--summary-only` | Show parser support and platform readiness signals. |
| `fastjobcrawler sources planning-override set` | `*--source-id`, `*--payload` | Set a per-source crawl planning override. |
| `fastjobcrawler sources planning-override clear` | `*--source-id` | Clear a per-source crawl planning override. |
| `fastjobcrawler sources discover-candidates` | none | Discover source candidates from built-in discovery seeds. |
| `fastjobcrawler sources list-candidates` | `--source-type-candidate`, `--promotable-only`, `--domain`, `--min-confidence`, `--review-status`, `--discovery-session-id`, `--limit` | List discovered source candidates. |
| `fastjobcrawler sources inspect-candidate` | `*--candidate-id` | Inspect one source candidate. |
| `fastjobcrawler sources promote-candidate` | `*--candidate-id` | Promote one candidate to the source registry. |
| `fastjobcrawler sources promote-candidates` | `--promotable-only`, `--min-confidence`, `--min-llm-score`, `--source-type-candidate`, `--limit`, `--dry-run` | Bulk-promote source candidates. |
| `fastjobcrawler sources catalog-summary` | none | Print source registry health summary. |
| `fastjobcrawler sources discover-active` | `--limit-queries`, `--min-relevance`, `--delay`, `--dry-run`, `--verbose`/`-v` | Run active web discovery with query generation and classification. |
| `fastjobcrawler sources harvest-discovery` | `--seed-url`, `--source-id`, `--source-name`, `--limit-sources`, `--limit-pages`, `--limit-links-per-page`, `--min-confidence`, `--include-external-domains`, `--no-external-domains`, `--dry-run` | Harvest links from source and seed URLs into source candidates. |
| `fastjobcrawler sources expand-registry` | shared source selection options, `--limit-sources`, `--limit-pages-per-source`, `--limit-links-per-page`, `--min-confidence`, `--include-external-domains`, `--no-external-domains`, `--dry-run`, `--only-job-board`, `--only-company-careers`, `--only-aggregator`, `--skip-existing-root-urls` | Expand the source registry through discovered links. |

### Crawl

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler crawl execute-crawl4ai` | shared source selection options, `--generated-at` | Execute a real Crawl4AI-backed crawl and persist openings. |
| `fastjobcrawler crawl run` | shared source selection options | Execute a multi-source crawl and persist openings. |
| `fastjobcrawler crawl run-stub` | shared source selection options, `--generated-at` | Materialize a local-only crawl runner stub. |
| `fastjobcrawler crawl task-requests` | shared source selection options, `--generated-at` | Derive deterministic per-source crawl task requests. |
| `fastjobcrawler crawl dispatch-stub` | shared source selection options, `--generated-at` | Produce metadata-only per-task dispatch decisions. |

### Workflow

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler workflow refresh-to-sheets` | `*--spreadsheet-id`, `--openings-worksheet`, `--applications-worksheet`, shared source selection options, `--company`, `--remote-type`, `--min-score`, `--limit` | Refresh crawl/opening/application projections into Sheets. |
| `fastjobcrawler workflow company-to-sheet` | `*--company-id`, `*--spreadsheet-id`, `*--status`, `--applications-worksheet`, `--openings-worksheet`, `--notes`, `--channel`, `--application-date`, `--sync-openings` | Create an application from a company and sync Sheets. |
| `fastjobcrawler workflow opening-to-sheet` | `*--opening-id`, `*--spreadsheet-id`, `*--status`, `--applications-worksheet`, `--openings-worksheet`, `--notes`, `--channel`, `--application-date`, `--sync-openings` | Create an application from an opening and sync Sheets. |
| `fastjobcrawler workflow build-proof-tracker` | `*--spreadsheet-id`, `--worksheet-name`, `--source-limit`, `--candidate-limit`, `--company-limit`, `--page-limit`, `--links-per-page-limit`, `--min-confidence`, `--only-missing-company-intelligence`, `--only-missing-company-evidence`, `--dry-run`, `--include-external-domains`, `--no-external-domains` | Run a bounded proof pipeline and sync the master tracker. |
| `fastjobcrawler workflow recurring-proof-run` | `*--spreadsheet-id`, `--worksheet-name`, `--iterations`, `--interval-seconds`, `--source-limit`, `--candidate-limit`, `--company-limit`, `--page-limit`, `--links-per-page-limit`, `--min-confidence`, `--only-missing-company-intelligence`, `--only-missing-company-evidence`, `--dry-run`, `--continue-on-error`, `--include-external-domains`, `--no-external-domains` | Run repeated proof pipeline iterations. |
| `fastjobcrawler workflow list-runs` | `--workflow-name`, `--status`, `--limit` | List workflow run ledger entries. |
| `fastjobcrawler workflow inspect-run` | `*--run-id` | Inspect one workflow run. |
| `fastjobcrawler workflow run-continuously` | `--once`, `--max-cycles`, `--sleep-seconds`, `--continue-on-error`, `--dry-run`, `--spreadsheet-id`, `--worksheet-name`, `--max-sources-expand`, `--max-candidate-promotions`, `--max-sources-crawl`, `--max-cv-generations`, `--max-companies-harvest`, `--max-companies-intelligence`, `--page-limit`, `--links-per-page-limit`, `--min-confidence`, `--max-motivation-letters`, `--max-auto-applications` | Run the continuous worker. |
| `fastjobcrawler workflow stop-worker` | none | Request graceful stop for the continuous worker. |
| `fastjobcrawler workflow autopilot` | `--once`, `--max-cycles`, `--sleep-seconds`, `--continue-on-error`, `--dry-run`, `--spreadsheet-id`, `--worksheet-name`, `--max-sources-expand`, `--max-candidate-promotions`, `--max-sources-crawl`, `--max-cv-generations`, `--max-companies-harvest`, `--max-companies-intelligence`, `--page-limit`, `--links-per-page-limit`, `--min-confidence`, `--max-motivation-letters`, `--max-auto-applications`, `--verbose`/`-v` | Run the autopilot pipeline. |
| `fastjobcrawler workflow generate-letters` | `--limit`, `--dry-run`, `--model` | Generate and persist motivation letters. |
| `fastjobcrawler workflow convert-letters-pdf` | none | Convert persisted letters to PDFs. |
| `fastjobcrawler workflow stop-autopilot` | none | Request graceful stop for autopilot. |
| `fastjobcrawler workflow screenshot-emails` | `*--csv`, `--output-dir`, `--sender-name`, `--sender-email`, `--sender-title`, `--sender-city`, `--cv-filename`, `--limit` | Render email screenshots from a credible-export CSV. |

### Reporting

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler reporting master-tracker-export` | `*--format`, `*--output`, `--company-id`, `--canonical-name`, `--status`, `--row-type`, `--only-actionable`, `--only-needs-review`, `--limit` | Export the master tracker projection. |
| `fastjobcrawler reporting master-tracker-sync-sheet` | `*--spreadsheet-id`, `--worksheet-name`, `--company-id`, `--canonical-name`, `--status`, `--row-type`, `--only-actionable`, `--only-needs-review`, `--limit` | Sync the master tracker projection to Sheets. |
| `fastjobcrawler reporting build-proof-pack` | `*--output-dir`, `--company-id`, `--canonical-name`, `--status`, `--row-type`, `--only-actionable`, `--only-needs-review`, `--limit`, `--include-json`, `--no-json`, `--include-csv`, `--no-csv` | Generate proof pack exports. |
| `fastjobcrawler reporting init-sheet` | `--spreadsheet-id`, `--title`, `--worksheet-name` | Initialize or prepare Google Sheets worksheets. |

### GitHub Skills

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler github-skills extract` | `--username`, `--max-repos` | Extract GitHub skills for a user. |
| `fastjobcrawler github-skills show` | `--format` | Show persisted GitHub skills. |
| `fastjobcrawler github-skills sync-profile` | `--username` | Sync GitHub skills into the local profile. |

### Profile

| Command | Options | Purpose |
| --- | --- | --- |
| `fastjobcrawler profile import-cv` | `--force`, `--model` | Import CV data into the local profile. |
| `fastjobcrawler profile enrich-skills` | `--max-questions`, `--model` | Run interactive skill enrichment. |
| `fastjobcrawler profile research-diplomas` | `--model` | Research declared diplomas and formations. |

## Script Commands

| Command | Options | Purpose |
| --- | --- | --- |
| `python launch_tests.py` | none | Run `python dev.py install`, `bootstrap`, `test`, then `validate`. |
| `python scripts/validate_tracking_governance.py` | none | Validate tracking item IDs, execution authority, branch collisions, and forbidden branches. This is included in `python dev.py validate`. |
| `python scripts/setup_google_sheets.py` | environment-driven | Create the standard Google spreadsheet with `master_tracker`, `openings`, `applications`, and `companies` worksheets. |
| `python scripts/inspect_cv_import_fixtures.py` | `--fixture-dir`, `--file`, `--chars`, `--full`, `--json`, `--import-smoke`, `--real-llm`, `--real-import`, `--model`, `--ollama-base-url`, `--timeout`, `--list-models` | Inspect French CV PDF fixtures through the MarkItDown-backed CV import path. |
| `.\scripts\run_autopilot.ps1` | `-SpreadsheetId`, `-Once`, `-SleepSeconds`, `-MaxCycles`, `-DryRun`, `-ContinueOnError`, `-MaxSourcesExpand`, `-MaxCandidatePromotions`, `-MaxSourcesCrawl`, `-MaxCompaniesHarvest`, `-MaxCompaniesIntelligence`, `-MaxMotivationLetters`, `-PageLimit`, `-LinksPerPageLimit`, `-MinConfidence` | Windows PowerShell launcher for the autopilot. |
| `.\scripts\_update_evo_master.ps1` | none | Historical one-off EVO-MASTER repair helper. Do not use for normal workflow. |
| `.\scripts\_update_evo_master_init0100.ps1` | none | Historical one-off INIT-0100 EVO-MASTER repair helper. Do not use for normal workflow. |
| `.\scripts\_fix_evo_master.ps1` | none | Historical one-off EVO-MASTER repair helper. Do not use for normal workflow. |

## UI Commands

The repository-native path is `python dev.py install`, `python dev.py serve`,
and `python dev.py validate`. Direct UI commands are available under `ui/`
when the repo-local Node toolchain has been installed.

| Command | Working directory | Purpose |
| --- | --- | --- |
| `npm run dev` | `ui/` | Start the Vite development server. |
| `npm run build` | `ui/` | Run TypeScript checks and build the UI bundle. This is included in `python dev.py validate` when `ui/package.json` exists. |
| `npm run preview` | `ui/` | Preview the built Vite bundle. |

## CI Commands

The GitHub Actions workflow in [.github/workflows/ci.yml](/c:/PERSO/FASTJOBCRAWLER/.github/workflows/ci.yml)
runs these commands in order:

```bash
python dev.py install
python dev.py bootstrap
python dev.py test
python dev.py validate
```

The local documented workflow must stay in sync with the CI workflow.

## Direct Test Command

Use repository-native wrappers first. The direct `unittest` fallback is:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Do not run `pytest`.
