# Reality Check Audit — Engine Autonomy vs. Game Interface Promise

> Historical status note: this document is a pre-implementation or pre-close snapshot. Do not treat statements like “ABSENT”, “GAP”, or “does not exist” as current repository truth without checking `tracking/items/EVO-MASTER.md`, the current item tracker, and the code.


**Date:** 2026-05-02  
**Branch:** feature/init-0042-universal-onboarding  
**Scope:** Read-only inspection of real source code and tracking state. No new features implemented.

---

## Purpose

The "jeu = interface par-dessus une machine autonome" framing implies the machine
already works autonomously before the game layer is laid on top of it. This audit
answers: **is that machine actually autonomous?** It compares the tracking promise
(EVO-0025 through EVO-0027, phase 6) against what the code really does.

---

## 1. What the product promise implies

The game framing (EVO-0050–EVO-0065, phase 10) positions the Godot UI as a
**fiction layer over a real engine**. The screens show real queues, real campaign
progress, real crafting outputs. For this to be true:

- The engine must **discover** companies and openings automatically → partly real
- The engine must **generate** CVs and letters automatically → real
- The engine must **send** applications autonomously → **NOT real**
- The engine must **follow up** autonomously → **NOT real**
- The engine must **detect responses** from companies → **NOT real**
- The user should only validate (or override) decisions already made → **NOT real**

The game's Campaigns screen (QG → Campagnes) implies relances, sent tracking, and
response detection are running in the background. None of those modules exist.

---

## 2. What actually exists (confirmed by code inspection)

### Discovery pipeline — REAL
- `src/app/sources/discovery.py` + `harvest.py` + `expand_registry.py`
- LLM-augmented candidate evaluation (INIT-0061 done)
- `source_candidates` table with LLM score, reasoning, geography, job domain
- CLI: `sources discover-candidates`, `sources promote-candidates`
- Pipeline step: `_run_step_seed_discovery`, `_run_step_source_expansion`, `_run_step_candidate_promotion`

### Opening crawl — REAL
- Crawl4AI-based crawling, parser registry, opening extraction
- Pipeline step: `_run_step_crawl_openings`
- Produces `job_openings` table rows with status, description, relevance score

### Qualification — REAL (but with a schema gap)
- `src/app/qualification/qualifier.py` — geo/salary/contract filter
- `src/app/qualification/profile.py` — `UserProfileRecord` singleton
- **GAP**: `user_profile` has no identity fields (no first_name, last_name, email, phone, linkedin, address)
  These fields exist only in user_data JSON files outside the DB
- Pipeline step: `_run_step_qualification`

### CV generation and PDF — REAL
- `src/app/cv_generation.py` — ATS-scored deterministic generation
- `src/app/cv_pdf.py` — FPDF2 PDF rendering
- Templates: modern/classic/minimal, languages: fr/en/es
- Pipeline step: `_run_step_cv_generation`

### Letter and email generation — REAL, BUT FILES ONLY
- `src/app/llm/motivation_writer.py` — Ollama-based letter + email body generation
- Output: Markdown files in `data/letters/`
- Language detection (FR/EN) works
- Pipeline step: `_run_step_motivation_letters`
- **GAP**: Letter body is NOT persisted in `applications` table
  - `cover_letter_body_not_persisted` is the explicit mapper.py reason for marking this field manual
  - EVO-MASTER gap `INIT-0067` documents this explicitly
  - The `applications` table has `message_version` (a path/reference) but NOT a full text body

### Company intelligence — REAL
- `src/app/company_analyst.py` — rule-based scoring + LLM via Ollama
- Pipeline step: `_run_step_company_evidence_harvest`, `_run_step_company_intelligence`

### Interview simulation — REAL
- `src/app/interview_simulation.py` — full simulation with personas, feedback
- `interview_sessions` and `simulation_responses` tables populated

### Learning feedback — SCHEMA READY, PIPELINE NOT WIRED
- `learning_feedback` table exists with outcome, cv_version, message_version, score
- No pipeline step populates it automatically (no real feedback loop yet)

### Autopilot daemon — REAL, STOPS AT GENERATION
- `src/app/workers/continuous.py` — 11-step cycle with file-based lock/stop
- Steps: seed_discovery → source_expansion → candidate_promotion → crawl_openings →
  qualification → cv_generation → company_evidence_harvest → company_intelligence →
  motivation_letters → master_tracker_refresh → sheets_sync
- `CycleBudget` has budget params for discovery, crawl, CV, letters, companies
- **HARD STOP**: no `auto_apply` step, no `followup` step, no `notify_user` step
- The `workflow.py` API `WorkflowControlPayload` confirms: `max_motivation_letters` is the last real budget param

### Form analysis — REAL (analysis only, NOT submission)
- `src/app/form_filler/analyzer.py` → HTML parse, field extraction
- `src/app/form_filler/mapper.py` → field → profile data mapping
- `src/app/form_filler/plan.py` → advisory fill plan, non-submitting
- `POST /api/v1/forms/analyze` and `POST /api/v1/forms/fill-plan` exist
- **GAP**: form_filler explicitly marks as `manual` all identity fields
  (first_name, last_name, email, phone, address, linkedin) because they aren't in user_profile
- **GAP**: `cover_letter_body_not_persisted` is an explicit manual reason in mapper.py
- No actual form submission capability anywhere in the codebase

### Master tracker + Google Sheets sync — REAL
- 60+ column projection, `reporting/master_tracker.py`
- Sheets sync optional, tolerant (skipped on credential absence)

### Frontend (React) — REAL
- Full React frontend EVO-0014 through EVO-0023 done
- Onboarding, profile, sources, companies, openings, applications, CV builder,
  interview simulation, company research, dashboard, workflow control

---

## 3. What does NOT exist (confirmed by code inspection)

### EVO-0026 — Automated application sending — ABSENT
Files expected per EVO-0026 scope: none of these exist:
- `src/app/applier/` — directory does not exist
- `src/app/applier/letter_engine.py` — does not exist
- `src/app/applier/portfolio.py` — does not exist
- `src/app/applier/adapters/email.py` — does not exist
- `src/app/applier/adapters/webform.py` — does not exist
- `src/app/applier/adapters/api.py` — does not exist
- `src/app/applier/dispatcher.py` — does not exist
- `src/app/applier/queue.py` — does not exist
- `src/app/applier/tracker.py` — does not exist

Grep for `smtplib`, `smtp`, `sendmail`, `email.*send`, `send.*email` in `src/app/**/*.py`
→ **zero matches**. The closest match is `sender_email` used as a string variable
in `email_screenshot.py` to format display-only HTML (not SMTP sending).

Grep for form submission: no `def submit_form`, `def execute_fill`, `def actually_send`
anywhere in codebase.

### EVO-0027 — Follow-up + response detection — ABSENT
Files expected per EVO-0027 scope: none of these exist:
- `src/app/followup/` — directory does not exist
- `src/app/followup/scheduler.py` — does not exist
- `src/app/followup/generator.py` — does not exist
- `src/app/followup/response_detector.py` — does not exist
- `src/app/followup/escalator.py` — does not exist

Grep for `imap`, `inbox`, `response_detect`, `scan.*email`, `detect.*response`
→ **zero matches**.

The WebSocket event `FOLLOWUP_SENT = "followup.sent"` exists as a type definition
but nothing in the codebase ever emits it.

### API gaps confirmed
- `POST /api/v1/applications/:id/followup` — does not exist (INIT-0067 confirmed)
- `POST /api/v1/workflow/pause` — implemented after this audit by INIT-0066 follow-up (graceful stop request)
- `POST /api/v1/workflow/resume` — implemented after this audit by INIT-0066 follow-up (worker restart)
- No `/profile/geography`, `/profile/skills`, etc. sub-routes (INIT-0071 confirmed)

### Identity data gap confirmed
The `user_profile` DB table has 12 columns: id, onsite_zones, remote_level, min_salary,
max_salary, salary_currency, skills_required, skills_nice_to_have, blacklisted_companies,
blacklisted_sectors, blacklisted_keywords, portfolio_url.

**No**: first_name, last_name, email, phone, address, linkedin, github, city, country.

These exist only in `user_data/` JSON files. This means even if form submission were
implemented, it could not auto-fill a basic application form without a schema migration.

---

## 4. Answers to the 8 audit questions

**Q1. Can the engine actually send a job application without human action?**  
No. The pipeline stops at letter file generation. No sending capability exists.
EVO-0026 is entirely unimplemented.

**Q2. Can the engine follow up on sent applications automatically?**  
No. The `followup/` module does not exist. `next_followup_at` is stored as a DB
field but nothing reads or acts on it. No scheduler, no relance generator.

**Q3. Can the engine detect email/platform responses from companies?**  
No. No inbox scanning, no IMAP, no platform polling. No response detection of any kind.

**Q4. Does the form filler actually submit forms?**  
No. `src/app/form_filler/plan.py` is explicitly named `non-submitting`. It produces
an advisory plan. Execution of that plan would require a separate executor that does not exist.
The mapper explicitly marks identity fields as manual because they aren't in user_profile.

**Q5. Is the user_profile complete enough for automated candidature?**  
No. The qualification profile has no identity fields (name, email, phone, address).
The CV profile has headline/summary/experiences/skills but that data feeds PDF generation,
not form filling. A form submission adapter would need a schema migration before it could
auto-fill even basic personal info.

**Q6. Is the letter body persisted and editable in the applications table?**  
No. Letters are written to markdown files. `mapper.py` line 82 explicitly uses reason
`cover_letter_body_not_persisted` to mark this as a manual step. EVO-MASTER gap INIT-0067
documents this. The `applications` table has `message_version` (a path/version reference) but no
full text body.

**Q7. Does the autopilot cycle cover the full application lifecycle?**  
No. The 11-step cycle covers discovery through letter generation. It stops there. The
"apply, follow-up, detect response, escalate to user" lifecycle half does not exist.

**Q8. Does the game framing (EVO-0050 to EVO-0065) have the autonomous machine it needs as a backend?**  
No. The game's Campaigns screen implies sent applications, live relance counters, and
response detection. None of that data is generated. A Godot game built now would display
empty or fake data for the campaign half of the product.

---

## 5. Engine completeness estimate

| Capability zone | Status | Notes |
|---|---|---|
| Source discovery | **DONE** | INIT-0061 complete, LLM-augmented |
| Opening crawl | **DONE** | Parser registry, Crawl4AI |
| Qualification | **DONE** | Geo/salary/contract/keyword filters |
| CV generation + PDF | **DONE** | ATS scoring, templates, multilingual |
| Letter + email generation | **DONE (files)** | Markdown output, not sent |
| Company intelligence | **DONE** | Rule-based + LLM |
| Interview simulation | **DONE** | Personas, scoring, feedback |
| Form analysis + fill plan | **DONE (plan only)** | Non-submitting |
| Application sending | **ABSENT** | EVO-0026 not started |
| Follow-up scheduling | **ABSENT** | EVO-0027 not started |
| Response detection | **ABSENT** | EVO-0027 not started |
| Identity data in DB | **ABSENT** | Needed by EVO-0026 |
| Letter body in applications | **ABSENT** | INIT-0067 gap |

Rough estimate: the engine covers **~60% of the pipeline** for the "autonomous machine"
promise. The first half (accumulation → generation) is solid. The second half
(sending → follow-up → detection → escalation) is entirely absent.

---

## 6. Gap vs. product promise — honest verdict

The product says: "the game is a fiction layer over a machine that is really doing the work."

The machine is really doing: discovery, qualification, CV generation, letter generation.

The machine is NOT doing: sending, following up, detecting responses, closing the loop.

The game framing is **premature by at least EVO-0025 completion + EVO-0026 + EVO-0027**.
A player who opens the Campaigns screen would see no real data. A player who sees the
"relance" count would see zero. A player who expects the system to have sent their CV
would find it has only written a file.

This is not a critique of the architecture. The architecture is sound. It is a critique
of sequencing: the game was started before the engine was autonomous.

---

## 7. Recommended resumption order

The following must be completed before a real Campaigns screen can display live data:

1. **INIT-0067-bis** — Persist full letter body in `applications` table (prerequisite for EVO-0025 and EVO-0026)
2. **Identity schema migration** — Add first_name, last_name, email, phone to `user_profile` table (prerequisite for EVO-0026 form filling)
3. **EVO-0025** — Custom candidature generation (letter engine, portfolio — bounded, mostly done via writer.py, needs persistence wire-up)
4. **EVO-0026** — Automated application sending (email adapter + webform executor using form_filler plan + dispatcher)
5. **INIT-0066 DONE** — API pause/resume for autopilot (graceful pause + restart)
6. **EVO-0027** — Follow-up scheduler + response detection
7. **Then**: EVO-0050 (Godot scaffold) with real data to display

EVO-0062 (agent_base / room simulation) remains correctly de-prioritized.

---

## 8. Current game chain status

All EVO-0050 through EVO-0065 items are PLANNED with no branches and no commits.
The `game/` directory does not exist.

The phase 10 contracts (INIT-0083 through INIT-0086-A) are valuable design work —
they locked topology, screen ownership, navigation, and asset naming. This work
should be preserved. It will be valid when the engine is ready.

**The contracts are ahead of the engine. That is the core sequencing problem.**

---

## 9. What is NOT a problem

- The architecture is sound. Python backend, SQLite, local Ollama, React frontend —
  this is a coherent and workable stack.
- The existing pipeline is real and running. It does accumulate openings, qualify them,
  generate real CVs and letters. This is non-trivial completed work.
- The game contracts are precise and will remain valid. No rework needed.
- The form_filler analysis is a genuine foundation for EVO-0026 form submission.
  The plan output is already structured for an executor to consume.
- EVO-0029 live crawl probe: 401 unique local openings confirmed as real.

---

## 10. Tracking actions justified by this audit

The following minimal EVO-MASTER patches are justified:

1. **Add explicit engine readiness gap** to "Gaps techniques" section, calling out:
   - EVO-0026 (sending) must precede Campaigns screen in Godot
   - Identity schema gap must precede EVO-0026
   - INIT-0067 letter body persistence must precede EVO-0025 completion claim

2. **Add recommended execution note** clarifying that EVO-0025/0026/0027 should be
   completed before Godot EVO-0050+ displays real campaign data.

3. **No status changes** to existing items — they are correctly marked PLANNED.
   No fake "done" claims. No new items beyond what's stated above.

---

*Audit produced by: code inspection (no stale assumptions). All claims grounded in actual
file reads and grep searches on the current repository state.*
