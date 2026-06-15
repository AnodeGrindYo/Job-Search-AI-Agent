# INIT-0161 - Local UI/UX correction campaign (agent-led, anti-cockpit)

## Metadata

- Status: IN-PROGRESS
- Phase: frontend UX correction (audit-driven)
- Branch: feature/fastjob-frontend
- Depends on: INIT-0149 (demo/UI surface), INIT-0154 (generic profile-required), INIT-0155/INIT-0158 (user/admin/operator separation)
- Commits: f1aca321, 9a533849, 8bdbc65d, 36261bb2, 68f34528, e11b3109, 85993b88, 5731f8e2 (backend H/I/K/M), 25d8ea77 (frontend H..R), 4216e8ec (S microcopy), cedabc0a (T trust journal), ef5828b6 (U preflight regression fix), 8654a4f5 (V reference CV display), 679a3fdc (W GitHub detection), d1a17074 (X skill quality), 2001e706 (Y reference PDF), 7f2c9858 (Z formation research), efc1bccd (AA chat-home detections), db68b278 (AB detection-gating), e1a764ad (AC github auto-analysis), fbce251d (AD formation auto-research), 834c5dca (AE clean-slate reset), 6fc1e84c (AF cv-conversion failure causes)
- Related docs:
  - `docs/evolution/29_local_ui_ux_user_journey_audit.md`
  - `docs/evolution/30_local_ui_ux_correction_checklist.md`

## Context

A real-user UX audit (doc 29) found the local UI contradicts the product
promise: the default experience looks like a beta/operator cockpit, exposes
another user's personal data and massive counters before the workspace is
confirmed, breaks the core `CV -> profile -> offers` path (CV import "no text",
extraction HTTP 500 on Ollama 404, scans producing nothing), and repeatedly
hands manual prospecting work back to the user (add source URLs, copy HTML,
read operator tables). Doc 30 turns the audit into a prioritized checklist with
per-item Definition of Done.

FastJob is an AI prospecting/application agent. Every correction is judged
against one question: does it take work OFF the user, or hand work BACK?

## Scope

Implement the doc 30 checklist in bounded, committed, validated slices,
following its recommended order:

1. Role/navigation separation: simple-by-default, advanced/operator/admin
   surfaces opt-in only.
2. Robust CV import (drag-and-drop, typed errors, recoverable draft, no raw 500).
3. Local-model preflight + degraded extraction.
4. Home oriented around "Importer mon CV".
5. Gentle onboarding / minimal profile.
6. "Confier ma recherche a FastJob" mission (no manual source setup).
7. Persistent, observable mission runs.
8. Auto-pilote with plan, blocking states, prepared applications, journal.
9. Simple vs advanced navigation.
10. Microcopy + encoding cleanup.
11. Workspace-ownership gate (block foreign personal data until confirmed).

## Out of scope

- The dev<->feature backend reconciliation (separate task).
- Changing EVO-MASTER execution authority for the `dev` track.
- New live-send shortcuts; all live actions keep existing consent/audit gates.

## Acceptance criteria

Global exit criterion (doc 30): a non-technical user with an imperfect real CV
can open the app without seeing data that is not theirs, provide their CV
without a technical dead-end, get an editable minimal profile, state what they
want/refuse, delegate prospecting in simulation, let the agent search/sort/
prepare, understand the result even when no offer is found, and stay certain
nothing is sent without explicit consent.

## Verification notes

- Use `unittest`, never pytest.
- Frontend slices: the relevant check is the UI bundle build
  (`npm run build` = tsc --noEmit + vite build) on current state.
- Backend slices: run the narrow impacted suite, then `python dev.py validate`
  before claiming the slice DONE.
- Run `python scripts/validate_tracking_governance.py` after tracker edits.

## Slice log

- INIT-0161-A (DONE, commit f1aca321): role/navigation separation. Added a
  simple/advanced view-mode store (`ViewModeContext`), tiered `navConfig`
  (core vs advanced, admin gated), `ViewModeToggle` in SideNav + MobileMenu.
  Default = simple agent-led nav (Mon agent / Mon dossier); advanced reveals
  Suivi + Donnees & outils; Console admin is advanced + admin-only. UI build
  green.
- INIT-0161-B (DONE, commit 9a533849): backend CV import never dead-ends.
  `cv_importer.extract_profile_fields_basic` (model-free name/email/phone/
  skills) + `describe_extraction_error` (typed codes: LOCAL_MODEL_UNAVAILABLE/
  OFFLINE/TIMEOUT/ERROR, CV_EXTRACTION_FAILED). Routes `import-cv` and
  `import-cv-file` now catch model failures and return a typed 503 (echoing
  cv_text + a degraded_preview) instead of a raw 500, and accept `degraded`
  to persist a minimal profile without the model. Tests:
  `tests/test_cv_import_degraded.py` (12, green); no regression in
  test_profile_cv_importer / test_server_profile / test_profile_enrichment_api
  (31 green).
- INIT-0161-C (DONE, commit 9a533849): frontend CV import. Drag-and-drop
  dropzone as the primary path, paste demoted to a secondary disclosure,
  plain-French typed-error messages (no raw "Erreur HTTP 500"), and a
  "Continuer sans IA" button on local-model failure that runs the degraded
  import while preserving the user's text. UI build green.
- INIT-0161-D (DONE, commit 8bdbc65d): dashboard no longer contradicts the
  onboarding state (audit P0 #3 / #12). When onboarding is incomplete the
  dashboard shows a calm starter ("Bienvenue sur FastJob" + Importer mon CV /
  Répondre à quelques questions) instead of seeded counters and a running
  cockpit; the "Bonjour Local Dev User" greeting is replaced by the real
  profile name (or a neutral title). UI build green.
- INIT-0161-E (DONE, commit 36261bb2): home leads with "Importer mon CV"
  (audit P1 #5/#6/#9, checklist #9). Shorter, reassuring opening (consent
  stated); greeting uses profile_display_name not "Local Dev User"; pre-profile
  suggestions/hint no longer push the auto-pilote. CvPage now leads with the
  Import tab and honours `?tab=`; home + CV intent link to /cv?tab=import. UI
  build green.
- INIT-0161-F (DONE, commit 68f34528): gentle onboarding / minimal profile
  starter. Onboarding now leads with "Importer mon CV", offers a low-effort
  fallback for users without a CV, and lets users return later instead of
  facing a mandatory school-like 5-step form. The wizard is still available,
  but its copy is shorter, less stressful, and framed as optional context for
  the agent. UI build green.
- INIT-0161-G (DONE, commit e11b3109): mission-first autopilot entry. The
  primary pilot tab is now framed as "Mission agent"; the main action is
  "Confier ma recherche a FastJob", which runs collect -> qualify -> prepare
  in simulation by default. Separate technical commands remain available only
  inside an advanced details panel. UI copy now frames the surface as agent
  delegation and prepared applications, not a scanner/operator cockpit. UI
  build green.
- INIT-0161-H (DONE locally, commit pending): workspace ownership gate. Before
  rendering the authenticated shell, the UI probes profile/CV/applications/
  dashboard data and blocks the sidebar, dashboard, profile, counters and
  candidate/application pages until the user confirms "C'est mon profil".
  The gate offers "Importer un autre CV" as a non-destructive path and states
  honestly that full reset is not available from this screen yet. Updated doc
  30 checklist section 6 for the verified items only. UI build green.
- INIT-0161-I (DONE locally, commit pending): local-model preflight in CV
  import review. The UI consumes `/settings` Ollama status, checks reachability
  and configured primary model availability before enabling the AI extraction
  action, and exposes the degraded "Continuer sans IA" path immediately when
  the model is not ready. Updated doc 30 checklist section 2 for verified
  preflight/degraded-import items. UI build green.
- INIT-0161-J (DONE locally, commit pending): recoverable CV import draft.
  `CvImportPanel` now persists pasted/converted CV text, overwrite choice and
  import phase in localStorage until reset or successful import. A reload or
  failed IA extraction restores the review text and shows a draft-restored
  notice, so pasted CV text is not lost before the model call. Updated doc 30
  checklist items for secondary paste path, zero-text handling already covered
  by typed import errors, editable PDF preview, and CV text preservation. UI
  build green.
- INIT-0161-K (DONE locally, commit pending): non-admin local user and guarded
  admin routes. The local-dev fallback user is no longer admin by default,
  direct UI access to `/admin`, `/discovery`, and `/exports` now redirects
  non-admin users to the home page, and the existing API `require_admin`
  boundary remains covered by tests. Updated doc 30 checklist section 7 for
  verified items only. Tests green:
  `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_admin_console -v`.
  UI build green.
- INIT-0161-L (DONE locally, commit pending): chat composer CV attachment and
  mobile ergonomics. `ChatConversation` now auto-resizes the textarea, uses a
  stable icon-only send button, exposes an optional file attachment control,
  and the home assistant converts an attached CV into the recoverable import
  draft before opening `/cv?tab=import`. Updated doc 30 checklist sections 9
  and 10 for verified chat attachment/composer items. UI build green.
- INIT-0161-M (DONE locally, commit pending): workspace gate reset/demo choices.
  Added `POST /workspace/reset`, backed by the existing GDPR soft-delete
  primitive, so the gate can offer `Réinitialiser` without hard-deleting the
  account. The gate now also offers `Ouvrir en démo` and keeps `C'est mon
  profil` / `Importer un autre CV`. Updated doc 30 checklist section 6 for the
  verified choice set. Tests green:
  `.\.venv\Scripts\python.exe -m unittest tests.test_server_workspace tests.test_gdpr_and_launch_gates -v`;
  follow-up clean test:
  `.\.venv\Scripts\python.exe -m unittest tests.test_server_workspace -v`.
  UI build green.
- INIT-0161-N (DONE locally, commit pending): send consent and simulation copy.
  `SendCard` now presents email preflight as a simulation, disables real send
  until simulation is ready and clean, blocks visible placeholders before send,
  and keeps the real-send confirmation barrier. Application status `sent` is
  displayed as `Envoyée réelle`; remaining visible `dry-run` checkbox labels in
  batch letters and advanced engine settings now say simulation/no send.
  Updated doc 30 checklist section 8 for verified UI/consent items. UI build
  green.
- INIT-0161-O (DONE locally, commit pending): sources and ATS advanced facades.
  `SourcesPage` is now `Stratégie de recherche`, shows source-family coverage
  and moves technical source filters/statuses into details; the primary action
  sends the user back to the agent mission instead of source setup. ATS form
  analysis now presents URL first and keeps HTML paste inside an advanced
  manual fallback with clear non-technical steps. Updated doc 30 checklist
  sections 13 and 14 for verified UI items. UI build green.
- INIT-0161-P (DONE locally, commit pending): onboarding simple-choice entry.
  The onboarding starter now asks `Avez-vous déjà un CV ?`, keeps import as the
  primary route, adds a LinkedIn/profile path, adds `Je ne sais pas par où
  commencer`, preserves `FastJob fera avec`, and keeps the wizard as optional
  micro-questions with skip/resume controls. Updated doc 30 checklist section 3
  for verified items only. UI build green.
- INIT-0161-Q (DONE locally, commit pending): observable agent work wording.
  Replaced remaining user-visible `scan` copy in source/search surfaces with
  search/mission language, added an automatic next-step card when no candidate
  opportunities are ready, and relied on the existing persisted run history/live
  activity panels for visible mission states and reload-safe results. Updated
  doc 30 checklist sections 4 and 5 for verified items only. UI build green.
- INIT-0161-R (DONE locally, commit pending): home assistant next action.
  Rebuilt `ChatHomePage` around a short CV-first first screen, removed the
  generic greeting, put `Importer mon CV` first, kept CV attachment support, and
  only suggests agent delegation after profile readiness. Added explicit routing
  for `confier ma recherche`. Updated doc 30 checklist section 9. UI build
  green.
- INIT-0161-H..R COMMITTED: the previously "commit pending" slices H through R
  were validated on current state (UI `npm run build` green; 81 backend tests
  green across test_auth_session/test_cv_documents/test_cv_import_degraded/
  test_profile_enrichment_api/test_server_cv_generation/test_server_workspace/
  test_server_auth) and committed as 5731f8e2 (backend H/I/K/M) and 25d8ea77
  (frontend H..R). Campaign reference docs 29/30 committed alongside.
- INIT-0161-S (DONE, commit 4216e8ec): microcopy + encoding pass (checklist
  section 12). WorkflowStatusPill engine wording softened to "FastJob travaille
  / en veille"; 34 user-facing prose em-dashes replaced with simple hyphens
  across 27 files (empty-value "—" sentinels left intact); confirmed no mojibake
  in ui/src (UTF-8). UI build green.
- INIT-0161-T (DONE, commit cedabc0a): trust journal of real sends (checklist
  section 8, lines 180/191). New TrustJournalCard mounted atop the Candidatures
  page is the definitive ledger of what FastJob really sent — simulations and
  drafts excluded. Shared isRealSend/isIncompleteSend/hasPlaceholder helpers in
  applicationStatus; an application with a leftover placeholder is shown as
  "Incomplète" / "Envoyée (incomplète)", never as a clean send. SendCard reuses
  the shared placeholder check. UI build green.
- INIT-0161-U (DONE, commit ef5828b6): preflight regression fix. The slice-I CV
  import preflight matched the configured model against Ollama tags with a strict
  equality, so a tag-less config value `qwen3.5` never matched the installed
  `qwen3.5:latest` and the AI analysis button was hard-disabled even with Ollama
  running — blocking the core CV -> profile path. Fix: tag-tolerant model
  matching, and "model not detected" (when Ollama is reachable) is now a soft
  warning that still lets the user run the analysis (only an unreachable Ollama
  hard-blocks); degraded path stays available. Verified live via the Vite preview
  against the user's running Ollama: the "Analyser et enrichir mon profil" button
  is enabled and the calm info banner shows (no "Continuer sans IA" fallback,
  i.e. model detected). UI build green; no console errors.
- Doc 30 checklist: ticked the 21 items delivered by committed slices
  (section 1 dropzone/draft/MarkItDown-removal; section 8 journal/incomplete;
  section 11 nav/dashboard; section 12 microcopy/encoding) and recorded an
  explicit Statut note that the remaining items depend on the backend
  prospecting path (out of scope) or live manual recette.
- INIT-0161-V (DONE, commit 8654a4f5): reference CV view no longer a wall of
  garbage. CvBuilderForm treated "—" sentinels as content and rendered every
  extracted skill (hundreds, incl. sentences). Now sentinels are dropped,
  empty records skipped, skills capped at 36 chips (+N), records at 8, chips
  ellipsis-clamped, descriptions line-clamped. Verified live: 0 em-dash metas,
  "+133 autres" skills, clean experiences.
- INIT-0161-W (DONE, commit 679a3fdc): proactive GitHub detection. GitHub
  mining existed but was buried; GithubDetectionBanner reads the username from
  the CV (project links/summary), hides once analysed, deep-links via
  ProfilePage ?tab=github. Verified live: "@AnodeGrindYo" detected.
- INIT-0161-X (DONE, commit d1a17074): skill-extraction quality. cv_importer
  emitted full sentences as skills; _sanitize_skills now drops sentence-like /
  over-long entries at the central assembly point (basic + model + record
  paths), keeps .NET/C++/Node.js, dedupes and caps. tests/test_cv_importer_skills.
- INIT-0161-Y (DONE, commit 2001e706): reference CV PDF. build_reference_cv_document
  maps the profile onto the render content schema; renderer skips the ATS section
  for opening_id 0; GET /cv/reference/pdf renders it; "Télécharger en PDF" button.
  tests/test_cv_reference_pdf (builder + endpoint 200/%PDF). NOTE: needs a
  `dev.py serve` restart to expose the new route on a running server.
- INIT-0161-Z (DONE, commit 7f2c9858): surface formation/diploma research. The
  POST /profile/research-diplomas capability existed but was never offered;
  FormationResearchBanner detects declared formations and runs the consent-gated
  (confirm=true) web+LLM curriculum lookup, reporting diplomas/skills processed.
- INIT-0161-AA (DONE, commit efc1bccd): chat-home detections. Once the profile
  loads, ChatHomePage injects GitHub + formation detections as contextual agent
  widgets in the conversation (load-order-safe via the `pending` gate). Verified
  live on "/": both banners render. detectFormations exported for reuse.
- Recurring finding: the user's "missing" capabilities (GitHub mining, formation
  research) already existed in the backend — the real gap was a passive agent
  that never surfaced them. W/Z/AA close that for these two; the same pattern
  (detect applicable capability -> offer it in the chat) is the template for
  future ones.
- INIT-0161-AB (DONE, commit db68b278): detections only for a real onboarded
  profile. Bug: W/Z/AA fired on stale/dev data left in the workspace, so a fresh
  user who had not entered a CV saw a GitHub/formations that were not theirs at
  first connection. Gate the chat-home detections AND both banners on
  onboarding_complete. Verified live: onboarding incomplete -> no banner renders.
- INIT-0161-AC (DONE, commit e1a764ad): agent auto-analyses GitHub (no click).
  Per the promise, the agent does the work. /github/extract is a background job
  (token-optional, public repos), so GithubDetectionBanner now starts it itself
  when there is a real profile + detected GitHub + no prior job, polls progress,
  and reports done/failure (falls back to an "add access" prompt only when GitHub
  refuses private/rate-limited). UI build green; end-to-end completion needs a
  real profile + GitHub reachability (not exercisable in this env).
- INIT-0161-AD (DONE, commit fbce251d): agent auto-researches formations. The
  sync POST /profile/research-diplomas blocked for minutes; added a background-job
  version mirroring github_skills — POST /profile/research-diplomas/start (202 +
  job_id, consent-gated) + GET /profile/research-diplomas/status. The
  FormationResearchBanner now auto-fires on a real onboarded profile with declared
  formations, polls, and reports completion — no button (matches the GitHub
  auto-analysis pattern). Sync endpoint kept for back-compat. Tests:
  tests/test_server_diploma_research (consent gate, empty status, background job
  runs to succeeded with 0 processed when no education entries — network-free).
  Both GitHub (AC) and formations (AD) now run automatically per the profile;
  the only remaining manual input is a GitHub token for private/rate-limited
  repos. Job stores are in-memory (per server lifetime), so an enrichment may
  re-run once after a server restart (idempotent, read-only) — acceptable.

- INIT-0161-AE (DONE, commit 834c5dca): real clean-slate workspace reset
  (checklist section 6 / the tester's stale-data pain). /workspace/reset only
  soft-deleted user_id-scoped rows, so global content (job_openings, companies,
  user_skills, github/diploma findings) survived and onboarding stayed complete.
  New reset_workspace_content clears every content table child-first + restarts
  onboarding while KEEPING the user logged in (no anonymize/revoke); source
  catalogue + usage ledger + account preserved. "Reinitialiser mon espace" card
  added in Controle & limites. GDPR delete_user_data left intact. Tests rewritten
  (content cleared, onboarding reset, user stays active). Does NOT yet implement
  demo/dev/user data LABELLING (checklist 163/171) - that needs a backend dataset
  flag and is separate. NOTE: needs a `dev.py serve` restart to take effect.

- INIT-0161-AF (DONE, commit 6fc1e84c): CV file-conversion failure causes
  (checklist section 1 line 64). The import-cv-file path had two generic
  messages and leaked the raw exception. classify_cv_conversion_failure now
  returns a plain-French cause + alternatives without leaking internals: image
  file / scanned PDF with no text layer / missing reader component / generic
  unreadable. Frontend FR_BY_CODE maps the new codes. tests/test_cv_conversion_failure.
