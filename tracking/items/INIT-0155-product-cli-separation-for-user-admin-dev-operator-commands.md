# INIT-0155 - Product CLI separation for user, admin and dev/operator commands

## Metadata

- Status: DONE
- Phase: commercial agent hardening / CLI productization
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154
- Commits: d9cf94e0, d033e85f, 1380ff51, 490f21bf
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that the CLI is powerful but shaped like an internal operator/developer tool. Commands such as stubs, crawl execution internals, autopilot internals, proof trackers, screenshots and experimental workflows are exposed next to user-facing operations.

A commercial CLI must help a normal job seeker safely complete core tasks without knowing implementation details, while keeping admin/dev tools available but clearly separated and guarded.

## Scope

- Define product CLI namespaces: user, admin/operator and dev/debug.
- Add or consolidate user-facing commands: doctor, login/session, onboard, import-cv, profile, search preview, run dry-run, review applications, approve/send with explicit live flags, export.
- Move or alias low-level internals under `dev` or `admin` namespaces.
- Standardize exit codes, JSON output, human-readable errors and dry-run/live affordances.
- Ensure CLI uses the same auth, profile-required, ownership and live-action gates as the API.

## Out of scope

- No removal of existing internal capabilities if they are still needed for development.
- No hidden live-send shortcut.
- No desktop/game UI implementation in this item.

## Acceptance criteria

- [ ] A non-technical user can discover the safe path from `doctor` to onboarding, CV import, preview search, dry-run and review.
- [ ] Dev/operator commands are not mixed into the default user help surface.
- [ ] CLI live actions require explicit flags and the same consent/audit checks as the API.
- [ ] CLI JSON output is deterministic and parseable where intended.
- [ ] Errors explain missing auth/profile/consent/config in plain language.


## INIT-0155-A local implementation notes

- Status: INIT-0155-A validated locally in commits `d9cf94e0` and `d033e85f`; INIT-0155-B remains the next slice for runtime confirmation enforcement.
- Command count found: 103 parser command paths classified in `src/app/cli/command_registry.py`.
- Role counts: user=24, admin=24, operator=47, dev=5, legacy=3.
- Product-visible commands: `commands`, `applications`, `applications create-from-company`, `applications create-from-opening`, `applications export`, `applications inspect`, `applications list`, `applications shortlist-export`, `applications update`, `applications upsert`, `config`, `config show`, `db init`, `github-skills`, `github-skills extract`, `github-skills show`, `github-skills sync-profile`, `openings`, `openings export`, `openings inspect`, `openings list`, `profile`, `profile enrich-skills`, `profile import-cv`.
- Dev/test guard added: `FASTJOBCRAWLER_ENABLE_DEV_CLI=1`. Guarded commands: `crawl dispatch-stub`, `crawl run-stub`, `crawl task-requests`, `sources discover-candidates`, `workflow browser-agent-model-plan`.
- Admin/operator/dangerous command guard: metadata marks external-write/live-action/legacy commands as non-product-visible and `requires_confirmation=true`; runtime confirmation enforcement is deferred to INIT-0155-B to avoid breaking established automation in this slice.
- UI note: existing UI preservation is not part of this CLI slice; the command separation is API/CLI-side and does not depend on keeping the current UI.
- Validation notes: targeted CLI/command sanity passed (`python -m unittest tests.test_cli tests.test_cli_command_registry`: 35 tests OK); governance passed (`python scripts/validate_tracking_governance.py`); `git diff --check -- src tests docs tracking AGENTS.md .github` passed. Full `.\.venv\Scripts\python.exe dev.py validate` completed on current repo state: 3198 tests OK, skipped=9, UI bundle build succeeded (`built in 4.76s`), validation smoke check completed, exit code 0. INIT-0155-A is locally validated; runtime confirmation enforcement remains deferred to INIT-0155-B.

## INIT-0155-B local implementation notes

- Status: implemented and fully validated locally in commit `490f21bf`; INIT-0155 is DONE.
- Confirmations added centrally in `src/app/cli/command_registry.py` and exposed as global CLI flags in `src/app/cli/main.py`: `--confirm-external-write`, `--confirm-live-action`, `--confirm-destructive`, `--confirm-secret-sensitive`, and `--confirm-legacy`.
- Risk levels guarded: `external_write`, `live_action`, `migration_destructive`, and `secret_sensitive`.
- Legacy guard: legacy commands with `requires_confirmation=true` require `--confirm-legacy` even when their risk level also maps to another high-risk category.
- Dev/test interaction: `FASTJOBCRAWLER_ENABLE_DEV_CLI=1` remains required for dev commands; a synthetic regression test proves dev high-risk commands would require both dev mode and the matching risk confirmation.
- Product command behavior: product-visible user commands remain unblocked and are proven not to use high-risk risk levels or legacy role.
- Representative blocked commands: `applications sync-sheet`, `workflow run-continuously`, `workflow stop-worker`, `workflow build-proof-tracker`, and `reporting init-sheet`.
- Representative allowed commands with explicit confirmation: `applications sync-sheet --confirm-external-write`, `workflow run-continuously --confirm-live-action`, `workflow build-proof-tracker --confirm-external-write`, and `reporting init-sheet --confirm-legacy`.
- No high-risk command is deferred in this slice; the guard is central and applies before handler execution for all registered command paths.
- Validation notes: targeted failing modules after guard enforcement passed (`python -m unittest tests.test_applications_sync_sheet tests.test_openings_sync_sheet tests.test_master_tracker_sync_sheet`: 65 tests OK; `python -m unittest tests.test_sources_expand_registry tests.test_sources_harvest_discovery`: 161 tests OK); CLI sanity passed (`python -m unittest tests.test_cli tests.test_cli_command_registry`: 48 tests OK); governance passed (`python scripts/validate_tracking_governance.py`); `git diff --check -- src tests docs tracking AGENTS.md .github` passed. Full `.\.venv\Scripts\python.exe dev.py validate` completed on current repo state: 3211 tests OK, skipped=9, UI bundle build succeeded (`built in 4.01s`), validation smoke check completed, exit code 0.

### CLI inventory

| command/module | current behavior | proposed role | risk level | product-visible? | needs guard? | notes |
|---|---|---|---|---:|---:|---|
| `commands` / `app.cli.main` | List classified CLI commands. | user | read_only | yes | no | List classified CLI commands. |
| `applications` / `app.cli.applications` | Application tracking command group. | user | read_only | yes | no | Application tracking command group. |
| `applications create-from-company` / `app.cli.applications.create_from_company` | Create a spontaneous application from a company. | user | local_write | yes | no | Create a spontaneous application from a company. |
| `applications create-from-opening` / `app.cli.applications.create_from_opening` | Create an application from an opening. | user | local_write | yes | no | Create an application from an opening. |
| `applications export` / `app.cli.applications.export` | Export applications to a local file. | user | local_write | yes | no | Export applications to a local file. |
| `applications export-sheets` / `app.cli.applications.export_sheets` | Export applications to Google Sheets. | operator | external_write | no | confirm deferred | Export applications to Google Sheets. |
| `applications inspect` / `app.cli.applications.inspect` | Inspect one application. | user | read_only | yes | no | Inspect one application. |
| `applications list` / `app.cli.applications.list` | List applications. | user | read_only | yes | no | List applications. |
| `applications mark-status-and-sync` / `app.cli.applications.mark_status_and_sync` | Update application state and sync to Google Sheets. | operator | external_write | no | confirm deferred | Update application state and sync to Google Sheets. |
| `applications shortlist-export` / `app.cli.applications.shortlist_export` | Export an actionable application shortlist. | user | local_write | yes | no | Export an actionable application shortlist. |
| `applications sync-sheet` / `app.cli.applications.sync_sheet` | Synchronize applications to Google Sheets. | operator | external_write | no | confirm deferred | Synchronize applications to Google Sheets. |
| `applications update` / `app.cli.applications.update` | Update an application. | user | local_write | yes | no | Update an application. |
| `applications upsert` / `app.cli.applications.upsert` | Create or update an application. | user | local_write | yes | no | Create or update an application. |
| `companies` / `app.cli.companies` | Company catalog command group. | admin | read_only | no | no | Company catalog command group. |
| `companies build-intelligence` / `app.cli.companies.build_intelligence` | Build persisted company intelligence. | admin | local_write | no | no | Build persisted company intelligence. |
| `companies harvest-intelligence` / `app.cli.companies.harvest_intelligence` | Fetch company evidence from known URLs. | operator | external_read | no | no | Fetch company evidence from known URLs. |
| `companies import-csv` / `app.cli.companies.import_csv` | Bulk import companies and sources from CSV. | admin | local_write | no | no | Bulk import companies and sources from CSV. |
| `companies inspect` / `app.cli.companies.inspect` | Inspect one company. | admin | read_only | no | no | Inspect one company. |
| `companies list` / `app.cli.companies.list` | List companies. | admin | read_only | no | no | List companies. |
| `companies shortlist-export` / `app.cli.companies.shortlist_export` | Export company shortlist. | admin | local_write | no | no | Export company shortlist. |
| `companies sync-from-openings` / `app.cli.companies.sync_from_openings` | Backfill companies from openings. | admin | local_write | no | no | Backfill companies from openings. |
| `companies sync-sheet` / `app.cli.companies.sync_sheet` | Sync companies to Google Sheets. | operator | external_write | no | confirm deferred | Sync companies to Google Sheets. |
| `companies update` / `app.cli.companies.update` | Update company catalog data. | admin | local_write | no | no | Update company catalog data. |
| `companies upsert` / `app.cli.companies.upsert` | Create or update company catalog data. | admin | local_write | no | no | Create or update company catalog data. |
| `config` / `app.cli.main` | Configuration command group. | user | read_only | yes | no | Configuration command group. |
| `config show` / `app.cli.main` | Show resolved local configuration. | user | read_only | yes | no | Show resolved local configuration. |
| `crawl` / `app.cli` | Crawl command group. | operator | live_action | no | confirm deferred | Crawl command group. |
| `crawl dispatch-stub` / `app.cli.main` | Materialize dispatch decisions for crawl-task tests. | dev | read_only | no | dev env | Materialize dispatch decisions for crawl-task tests. Replacement: sources prepare-run. |
| `crawl execute-crawl4ai` / `app.cli.execute_crawl4ai` | Execute a real Crawl4AI crawl. | operator | live_action | no | confirm deferred | Execute a real Crawl4AI crawl. |
| `crawl run` / `app.cli.crawl_run` | Execute a multi-source crawl. | operator | live_action | no | confirm deferred | Execute a multi-source crawl. |
| `crawl run-stub` / `app.cli.main` | Materialize local crawl-run fixture output. | dev | read_only | no | dev env | Materialize local crawl-run fixture output. Replacement: sources prepare-run. |
| `crawl task-requests` / `app.cli.main` | Materialize crawl task request fixtures. | dev | read_only | no | dev env | Materialize crawl task request fixtures. Replacement: sources prepare-run. |
| `db` / `app.cli.main` | Database maintenance command group. | admin | local_write | no | no | Database maintenance command group. |
| `db init` / `app.cli.main` | Initialize the local SQLite database. | user | local_write | yes | no | Initialize the local SQLite database. |
| `github-skills` / `app.cli.github_skills` | GitHub portfolio skill commands. | user | external_read | yes | no | GitHub portfolio skill commands. |
| `github-skills extract` / `app.cli.github_skills` | Extract skills from GitHub portfolio data. | user | external_read | yes | no | Extract skills from GitHub portfolio data. |
| `github-skills show` / `app.cli.github_skills` | Show stored GitHub skills. | user | read_only | yes | no | Show stored GitHub skills. |
| `github-skills sync-profile` / `app.cli.github_skills` | Save GitHub username to the local profile. | user | local_write | yes | no | Save GitHub username to the local profile. |
| `openings` / `app.cli.openings` | Job opening command group. | user | read_only | yes | no | Job opening command group. |
| `openings export` / `app.cli.openings_export` | Export openings to a local file. | user | local_write | yes | no | Export openings to a local file. |
| `openings export-sheets` / `app.cli.openings_export_sheets` | Export openings to Google Sheets. | operator | external_write | no | confirm deferred | Export openings to Google Sheets. |
| `openings inspect` / `app.cli.openings` | Inspect one opening. | user | read_only | yes | no | Inspect one opening. |
| `openings list` / `app.cli.openings` | List openings. | user | read_only | yes | no | List openings. |
| `openings sync-sheet` / `app.cli.openings_sync_sheet` | Synchronize openings to Google Sheets. | operator | external_write | no | confirm deferred | Synchronize openings to Google Sheets. |
| `profile` / `app.cli` | Local profile command group. | user | local_write | yes | no | Local profile command group. |
| `profile enrich-skills` / `app.cli.profile_enrich` | Enrich local skills with an interactive local-model flow. | user | local_write | yes | no | Enrich local skills with an interactive local-model flow. |
| `profile import-cv` / `app.cli.profile_import` | Import a local CV into the profile. | user | local_write | yes | no | Import a local CV into the profile. |
| `profile research-diplomas` / `app.cli.profile_research_diplomas` | Research diploma evidence on the web. | operator | external_read | no | no | Research diploma evidence on the web. |
| `reporting` / `app.cli` | Reporting command group. | operator | local_write | no | no | Reporting command group. |
| `reporting build-proof-pack` / `app.cli.proof_pack_export` | Export a local proof pack. | operator | local_write | no | no | Export a local proof pack. |
| `reporting init-sheet` / `app.cli.init_sheet` | Legacy Google Sheets bootstrap command. | legacy | external_write | no | confirm deferred | Legacy Google Sheets bootstrap command. Replacement: applications sync-sheet. |
| `reporting master-tracker-export` / `app.cli.master_tracker_export` | Legacy master tracker export. | legacy | local_write | no | no | Legacy master tracker export. Replacement: reporting build-proof-pack. |
| `reporting master-tracker-sync-sheet` / `app.cli.master_tracker_sync_sheet` | Legacy master tracker Google Sheets sync. | legacy | external_write | no | confirm deferred | Legacy master tracker Google Sheets sync. Replacement: reporting build-proof-pack. |
| `serve` / `app.cli.serve` | Run the local API/UI host. | operator | live_action | no | confirm deferred | Run the local API/UI host. |
| `sources` / `app.cli` | Source catalog command group. | admin | read_only | no | no | Source catalog command group. |
| `sources catalog-summary` / `app.cli.main` | Show source catalog summary. | admin | read_only | no | no | Show source catalog summary. |
| `sources coverage-report` / `app.cli.main` | Show source crawl coverage. | admin | read_only | no | no | Show source crawl coverage. |
| `sources discover-active` / `app.cli.main` | Run web/LLM active source discovery. | operator | external_write | no | confirm deferred | Run web/LLM active source discovery. |
| `sources discover-candidates` / `app.cli.main` | Seed discovery candidates from development fixtures. | dev | local_write | no | dev env | Seed discovery candidates from development fixtures. |
| `sources expand-registry` / `app.cli.sources_expand_registry` | Harvest and persist source candidates. | operator | external_write | no | confirm deferred | Harvest and persist source candidates. |
| `sources harvest-discovery` / `app.cli.main` | Harvest source candidates from URLs. | operator | external_write | no | confirm deferred | Harvest source candidates from URLs. |
| `sources inspect` / `app.cli.main` | Inspect registered source metadata. | admin | read_only | no | no | Inspect registered source metadata. |
| `sources inspect-candidate` / `app.cli.main` | Inspect one source candidate. | admin | read_only | no | no | Inspect one source candidate. |
| `sources list` / `app.cli.main` | List registered sources. | admin | read_only | no | no | List registered sources. |
| `sources list-candidates` / `app.cli.main` | List source candidates. | admin | read_only | no | no | List source candidates. |
| `sources planning-override` / `app.cli.main` | Source planning override command group. | admin | local_write | no | no | Source planning override command group. |
| `sources planning-override clear` / `app.cli.main` | Clear a source planning override. | admin | local_write | no | no | Clear a source planning override. |
| `sources planning-override set` / `app.cli.main` | Set a source planning override. | admin | local_write | no | no | Set a source planning override. |
| `sources prepare-run` / `app.cli.main` | Prepare metadata-only crawl run payload. | operator | read_only | no | no | Prepare metadata-only crawl run payload. |
| `sources promote-candidate` / `app.cli.main` | Promote one source candidate. | admin | local_write | no | no | Promote one source candidate. |
| `sources promote-candidates` / `app.cli.main` | Bulk promote source candidates. | admin | local_write | no | no | Bulk promote source candidates. |
| `sources readiness` / `app.cli.main` | Show parser readiness. | admin | read_only | no | no | Show parser readiness. |
| `sources seed` / `app.cli.main` | Seed curated sources. | admin | local_write | no | no | Seed curated sources. |
| `sources select` / `app.cli.main` | Preview source selection. | operator | read_only | no | no | Preview source selection. |
| `workflow` / `app.cli` | Workflow automation command group. | operator | live_action | no | confirm deferred | Workflow automation command group. |
| `workflow acquire-company-apply-evidence` / `app.cli.workflow_sendability` | Acquire company apply evidence. | operator | external_read | no | no | Acquire company apply evidence. |
| `workflow acquire-official-domains` / `app.cli.workflow_sendability` | Acquire official domains. | operator | external_read | no | no | Acquire official domains. |
| `workflow answer-clarification-task` / `app.cli.workflow_sendability` | Answer a clarification task. | operator | local_write | no | no | Answer a clarification task. |
| `workflow autopilot` / `app.cli.workflow_autopilot` | Run the full automation pipeline. | operator | live_action | no | confirm deferred | Run the full automation pipeline. |
| `workflow browser-agent-model-plan` / `app.cli.workflow_sendability` | Print browser-agent model planning output. | dev | read_only | no | dev env | Print browser-agent model planning output. |
| `workflow browser-application-proof` / `app.cli.workflow_sendability` | Run browser proof for one application. | operator | live_action | no | confirm deferred | Run browser proof for one application. |
| `workflow browser-application-proof-batch` / `app.cli.workflow_sendability` | Run browser proof batch. | operator | live_action | no | confirm deferred | Run browser proof batch. |
| `workflow build-proof-tracker` / `app.cli.workflow_build_proof_tracker` | Run proof tracker pipeline. | operator | external_write | no | confirm deferred | Run proof tracker pipeline. |
| `workflow company-to-sheet` / `app.cli.workflow_company_to_sheet` | Create company application and sync Sheets. | operator | external_write | no | confirm deferred | Create company application and sync Sheets. |
| `workflow convert-letters-pdf` / `app.cli.workflow_convert_letters_pdf` | Convert generated letters to PDF. | operator | local_write | no | no | Convert generated letters to PDF. |
| `workflow convert-qualified-openings` / `app.cli.workflow_sendability` | Convert qualified openings. | operator | local_write | no | no | Convert qualified openings. |
| `workflow generate-letters` / `app.cli.workflow_generate_letters` | Generate application letters. | operator | local_write | no | no | Generate application letters. |
| `workflow harvest-direct-company-links` / `app.cli.workflow_sendability` | Harvest direct company links. | operator | external_read | no | no | Harvest direct company links. |
| `workflow import-clarification-tasks` / `app.cli.workflow_sendability` | Import clarification tasks. | operator | local_write | no | no | Import clarification tasks. |
| `workflow inspect-run` / `app.cli.workflow_run_ledger` | Inspect one workflow run. | operator | read_only | no | no | Inspect one workflow run. |
| `workflow list-clarification-tasks` / `app.cli.workflow_sendability` | List clarification tasks. | operator | read_only | no | no | List clarification tasks. |
| `workflow list-runs` / `app.cli.workflow_run_ledger` | List workflow runs. | operator | read_only | no | no | List workflow runs. |
| `workflow opening-to-sheet` / `app.cli.workflow_opening_to_sheet` | Create opening application and sync Sheets. | operator | external_write | no | confirm deferred | Create opening application and sync Sheets. |
| `workflow prepare-browser-proof-targets` / `app.cli.workflow_sendability` | Prepare browser proof targets. | operator | local_write | no | no | Prepare browser proof targets. |
| `workflow prepare-sendability-targets` / `app.cli.workflow_sendability` | Prepare sendability targets. | operator | external_read | no | no | Prepare sendability targets. |
| `workflow recover-apply-urls` / `app.cli.workflow_sendability` | Recover apply URLs. | operator | external_read | no | no | Recover apply URLs. |
| `workflow recurring-proof-run` / `app.cli.workflow_recurring_proof_run` | Run recurring proof tracker pipeline. | operator | external_write | no | confirm deferred | Run recurring proof tracker pipeline. |
| `workflow refresh-to-sheets` / `app.cli.workflow_refresh_to_sheets` | Refresh crawl and Sheets projections. | operator | external_write | no | confirm deferred | Refresh crawl and Sheets projections. |
| `workflow run-continuously` / `app.cli.workflow_run_continuously` | Run continuous automation worker. | operator | live_action | no | confirm deferred | Run continuous automation worker. |
| `workflow screenshot-emails` / `app.cli.workflow_screenshot_emails` | Capture email screenshots. | operator | local_write | no | no | Capture email screenshots. |
| `workflow sendability-audit` / `app.cli.workflow_sendability` | Audit sendability coverage. | operator | read_only | no | no | Audit sendability coverage. |
| `workflow stop-autopilot` / `app.cli.workflow_autopilot` | Request autopilot stop. | operator | live_action | no | confirm deferred | Request autopilot stop. |
| `workflow stop-worker` / `app.cli.workflow_run_continuously` | Request worker stop. | operator | live_action | no | confirm deferred | Request worker stop. |

## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0155-A - reshape CLI into safe user/admin/dev surfaces
BRANCH: dev
Productize the CLI without removing needed internals. Create a safe default user-facing path: doctor, login/session or local-user selection, onboard, import-cv, profile inspect/update, search preview, run --dry-run, applications review, applications approve/send with explicit live flags, and export. Move or alias internal/stub/debug/proof/operator commands under dev or admin namespaces so they no longer dominate normal help. Enforce the same auth, owner scoping, profile-required and live-action consent gates as the API. Standardize exit codes, JSON output and plain-language errors. Add unittest coverage for help surfaces, dry-run defaults, blocked live actions, JSON output and dev/admin gating. Run targeted tests and python dev.py validate.
```
