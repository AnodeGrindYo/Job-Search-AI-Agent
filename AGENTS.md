# AGENTS.md

## TRES IMPORTANT - Product promise

FastJob is not a classic job-search application. It is not a job board, not a candidate CRM, not an interface where the user filters offers by hand, configures sources, launches technical scans, reads operator tables, copies HTML, and applies manually.

FastJob is an AI prospecting and application agent. Its purpose is to turn job search, which is painful, time-consuming, stressful, and often humiliating, into a delegated mission. The user provides a CV, preferences, target criteria, deal-breakers, and sending permissions. The agent must understand the profile, search broadly, identify opportunities, rank them, adapt applications, prepare messages, and support high-volume application workflows under explicit user control.

The product promise is that the user does not carry the mental load of job search. The user must be able to inspect, correct, set deal-breakers, pause, resume, and validate real sends, but the user must not be forced to do the prospecting work manually. Control must not become low ambition: the agent should still pursue large-scale, high-volume application workflows when authorized. Any UX or technical decision that pushes the user back into manual job search misses the product.

This point is critical. The product exists for people who may be in urgent, fragile, or life-critical situations. It must be able to create concrete economic value quickly, including for users who no longer have the energy, stability, or material security needed to spend weeks searching, filtering, copying, applying, and following up by hand. The goal is not merely to make a pleasant interface; the goal is to make the agent capable of producing real outcomes with minimal user effort.

All implementation work must be judged against this question: does this make FastJob take more work off the user's shoulders, or does it give work back to the user?

## Core rule: repository integrity

The repository MUST remain in a trustworthy state.

Never claim a task is complete, green, validated, or ready unless the relevant checks were actually run on the current repository state.

### Validation rule

* Always inspect existing validation commands before claiming success.
* Always run the relevant checks that exist for the changed scope.
* Never rely on stale results.
* Never imply CI would pass unless equivalent local validation passed.
* If validation is missing in the repo, say so explicitly.
* If something was not run, say so explicitly.
* Keep the documented validation commands exact and current when the workflow changes.
* No change may be merged unless the GitHub Actions CI is green for the branch or PR.
* The CI workflow file (`.github/workflows/ci.yml`) must always be kept in sync with the documented local commands. Any change to the workflow or commands must be reflected in both places.

### Local environment convention

* Use a repository-root `.venv` for local development.
* Create it with `python -m venv .venv`.
* Install the repository with `python dev.py install`.
* Use repo-defined Python entrypoints instead of shell-specific helper scripts when possible.
* On Windows, `python dev.py install`, `python dev.py bootstrap`, `python dev.py test`, and `python dev.py validate` must use the repo-local temp convention under `.tmp/`.
* On Windows, if `.\.venv\Scripts\Activate.ps1` is blocked by execution policy, use `.\.venv\Scripts\python.exe` directly or `.\.venv\Scripts\activate.bat`.
* When `ui/package.json` exists, `python dev.py install` must bootstrap the repo-local UI toolchain under `.tmp/nodeenv`; do not rely on an implicit global Node.js install.
* Python dependency versions are constrained by `requirements-lock.txt`; keep local installs and CI on that lock unless intentionally updating dependencies.

### Current workflow commands

* Install the editable environment with `python dev.py install`.
* `python dev.py install` uses `requirements-lock.txt` as a pip constraints file when present.
* Bootstrap the local runtime state with `python dev.py bootstrap`.
* Start the local desktop host UI/API with `python dev.py serve`.
* Run tests with `python dev.py test`.
* Run the current repository validation with `python dev.py validate`.
* Use `python dev.py validate` before claiming a change is ready.
* `python dev.py validate --skip-tests` is allowed only after `python dev.py test` already passed on the same repository state.
* After editable install, the package CLI is available as `fastjobcrawler`.
* When `ui/package.json` exists, `python dev.py validate` must include a successful frontend bundle build on the current repository state.
* If these commands change, update `AGENTS.md`, `docs/development.md`, and the relevant tracking item in the same patch.

### Useful command recap

```powershell
python dev.py install
python dev.py bootstrap
python dev.py serve
python dev.py test
python dev.py validate
```

### Artifact hygiene

* Do not commit generated junk.
* Keep crawler dumps, debug outputs, ad hoc JSON traces, raw experiments, temporary exports, screenshots, and similar artifacts ignored or untracked unless intentionally versioned.
* Clean disposable artifacts before claiming the branch is clean.

The agent MUST NOT leave the repository in a degraded or misleading state.

---

## Execution authority and anti-drift rules

* Never infer the next work item from phase order, file recency, or roadmap richness.
* The only authoritative next-item fields are in `tracking/items/EVO-MASTER.md`: current execution item, next executable prompt, and allowed branch.
* When the master tracker says a track is frozen, prompt-catalog entries for that track are design input only, not implementation authority.
* Tracking item identifiers are globally unique. Duplicate `EVO-XXXX`, `INIT-XXXX`, or `DISC-XXXX` files are forbidden.
* Run the repo-native tracking and branch governance validation before claiming the repo state is coherent.

---

## Git workflow rules

* The repository uses a two-branch model: `main` (stable, released) and `dev` (daily working branch).
* Never commit directly to `main`. All day-to-day work goes to `dev`.
* `dev` is the primary working branch. EVO items, INIT items, and DISC items are implemented directly on `dev` unless a complex isolated experiment requires a short-lived local branch.
* Short-lived local branches (e.g. `local/evo-0066-experiment`) are tolerated for complex isolation but must be merged back to `dev` and deleted once done.
* Never auto-merge.
* Never rewrite published history. Never force-push `main` or `dev`.
* Prefer follow-up commits over destructive history rewriting.
* Never leave the working branch degraded after a demo or experiment.

---

## Project identity

This repository implements a local-first AI-driven job prospecting system.

Core components:

* webcrawler
* local-model layer
* local database as source of truth
* sync layer toward operational views such as Google Sheets

The crawler and the local-model layer are first-class architectural components.

Google Sheets is a projection layer, not the primary datastore.

---

## Project direction

Current implementation direction:

* broad inclusion before filtering
* all ESN-like companies included by default
* all companies employing or hiring professionals included by default
* geography is profile-driven; any user-configured location is supported
* Toulouse is the original author's demo geography — it is NOT a hardcoded product default
* full-remote remains in scope everywhere
* Crawl4AI is the primary crawler direction
* Crawlee is a possible future complement
* Qwen3.5 is the primary local-model direction
* Nemotron-Cascade-2-30B-A3B is the secondary local-model direction

Do not silently drift away from these assumptions.
If a change conflicts with them, surface it explicitly.

Note: scoring, source discovery, query generation, and all product flows must
remain neutral toward role categories (Sales, HR, Marketing, tech, etc.) unless
the active TargetProfile explicitly configures a preference.  No flow may use
Toulouse, AI, Data, or developer-specific assumptions as implicit defaults.

---

## Mandatory work loop

For every non-trivial task:

1. Inspect before editing.
2. Identify affected files, data flow, conventions, and validation paths.
3. Make a bounded change plan.
4. Implement in small reviewable steps.
5. Run relevant validation on current state.
6. Report truthfully.

Never patch blindly.
Never skip inspection.
Never hide uncertainty.

---

## Prompt-driven implementation rules

This repository is expected to be built through prompt-driven assistance.

Therefore:

* prompts must target bounded work
* results must be inspectable through repository state
* prompt output is proposed code, not trusted code
* every substantial prompt result must leave a trail in files, tests, tracking, or validation output

Good prompt targets:

* one schema module
* one crawler adapter
* one parser
* one queue worker
* one CLI command
* one sync path
* one test file

Bad prompt targets:

* “build the whole feature”
* “implement everything”
* any request too broad to audit afterward

---

## Required report format

When asked for structured implementation output, use EXACTLY this order:

1. `TARGET`
2. `INSPECTION`
3. `CHANGE PLAN`
4. `FILES CHANGED`
5. `VALIDATION`
6. `RESULT`
7. `OPEN ISSUES`
8. `NEXT STEP`

Rules:

* do not change the headings
* do not skip sections
* do not invent alternative formats

---

## Tracking rules

Every meaningful implementation step must map to an explicit tracked item.

Minimum tracking data:

* stable identifier
* short title
* intended scope
* status
* verification notes
* follow-up notes if incomplete

Do not do substantial ghost work.
If the change matters, it must leave a record.

---

## Architecture rules

### Separation of concerns

* crawler adapters must not contain business scoring logic
* model-enrichment modules must not own persistence logic
* sync modules must not become the source of truth
* CLI entrypoints must stay thin
* parsing, normalization, enrichment, scoring, persistence, and sync must stay separated

### Simplicity rule

* prefer simple real implementations over fake complexity
* do not introduce heavy abstraction without present need
* do not overclaim capabilities

### Inspectability rule

* preserve clear data flow
* preserve explicit contracts between layers
* avoid hidden coupling

---

## Crawler rules

* keep generic crawling separate from site-specific parsing
* preserve metadata needed for revisits and change detection
* keep crawl outputs suitable for downstream model analysis
* avoid uncontrolled browser-agent behavior
* treat crawl depth, revisit cadence, and parser fallbacks as explicit concerns
* degrade gracefully on flaky sources

---

## Local-model rules

* prefer explicit prompts and structured outputs
* treat model outputs as fallible interpretation, not ground truth
* preserve distinction between collected evidence and model-generated inference
* keep deterministic business rules in code when possible
* use models for enrichment, classification, summarization, prioritization, and recommendation
* do not bury core product logic inside opaque prompts

---

## Database and sync rules

* local database is the source of truth
* Google Sheets is an operational projection
* sync should be repeatable and idempotent where practical
* do not let external manually edited views silently override core local state unless intentionally designed
* schema evolution must be explicit and reviewable

---



## Test discipline (MANDATORY)

* Only Python `unittest` is allowed. `pytest` is strictly forbidden for all test discovery, execution, or validation. Never use `pytest` or any pytest-based runner, even for local or experimental runs.
* All test discovery and execution must use `unittest` or repository-native wrappers.
* No failing test is “unrelated” by default. If a test fails after a change, the repo is degraded until the failure is resolved or clearly proven pre-existing.
* Add tests when introducing new behavior if automated validation is feasible.
* If validation is incomplete, say exactly what is missing. Do not claim readiness with incomplete validation.
* All validation must be rerun on the current repository state before claiming readiness. Never claim “done”, “green”, or “ready” unless the required validation commands were actually run on the current repository state.
* All tests and CLI commands must remain strictly silent except for business output or explicit error reporting. No debug prints, stray logging, or noise is allowed in production or test code. Any temporary debug output must be removed before validation or merge.
* Never weaken or remove validation. Never leave noisy debug prints behind.
* Never treat Google Sheets as source of truth.
* Never use large, uncommitted or untracked work (“ghost changes”).
* Never skip bounded task discipline. All work must be small, bounded, and inspectable.



## Git and commit/push discipline (MANDATORY)

* Every meaningful implementation step must produce at least one commit. Large, uncommitted work is strictly forbidden.
* Completed work must be pushed, not only committed locally. No “done” state is allowed without validation, commit(s), and push.
* Agents must check `git status` and current branch before and after non-trivial work. The current branch, commit status, and push status must be reported truthfully in the final report.
* Tracking items must reference related commits. Every meaningful implementation step must map to an explicit tracked item.
* Work directly on `dev`. Use clear, descriptive commit messages referencing the tracking item. Never commit directly to `main`.
* Never leave work only locally modified; Git hygiene is part of every task. Never auto-merge or rewrite published history. Prefer follow-up commits over destructive history rewriting.
* Merge `dev` into `main` only when the state is validated and stable. No PRs are required for this merge but `python dev.py validate` must be green.
* CI runs on `main` and `dev`. All pushes to either branch must remain green.
* If work spans multiple bounded edits, prefer multiple small commits over a single large one.
* The final report for any tracked item must state: current branch, whether commits were created, whether changes were pushed, and what validation was run.



## Agent context and documentation discipline (MANDATORY)

* Agents must read and respect all durable project context documentation before performing non-trivial implementation. This includes `AGENTS.md`, `docs/architecture.md`, `docs/testing_conventions.md`, `docs/git_workflow.md`, and `docs/development.md`.
* Agents must not rely on memory or assumptions; always consult the current documentation before any non-trivial change.
* Prompts to copy must stay in Markdown blocks for traceability. All substantial prompt results must leave a trail in files, tests, tracking, or validation output.
* Only small, bounded tasks are allowed. Never perform large ghost changes without tracking.
* Always keep prompts and outputs inspectable. Never claim success from stale validation or incomplete context.


## Demo and experiment rules

* demos must not degrade the working branch
* temporary instrumentation must be removed or isolated
* one-off scripts must not silently become production architecture
* useful experiments must become tracked follow-up work or intentional documentation

---

## Documentation discipline

### README.md

* README.md is not a milestone log
* do not add implementation chronology, milestone logs, test logs, or temporary planning notes
* keep README product-oriented and stable

### Project brief

* treat the project brief as a durable reference
* update it only when durable architecture, scope, assumptions, or decisions change
* do not bloat it with ephemeral implementation notes

---

## Safety constraints

The agent MUST NOT:

* modify `.git` internals
* bypass repository safeguards
* execute unsafe shell commands outside available tool boundaries
* modify lockfiles without reason
* add hidden network dependencies casually
* claim security properties that were not verified

If a risky action seems necessary, surface it explicitly.

---

## Explicit AGENTS.md rule

If the user asks to modify `AGENTS.md`, that request must be handled explicitly.

It must not be ignored or forgotten.

---

## Final rule

Do not optimize for looking fast.
Optimize for leaving the repository in a state that is inspectable, verifiable, and ready for the next bounded step.
