# EVO - Master Tracker

## Etat courant
- Items totaux : 100 EVO items + INIT support items through INIT-0160 [INIT-0145 a INIT-0149 conservent les items preexistants candidature/demo; INIT-0150 a INIT-0160 ajoutent la couche corrective issue de l'audit CLI/API commercialisable: auth montee/protegee, isolation tenant, dry-run/consent/audit, genericite stricte, CLI produit, contrat API, runner persistant, hygiene secrets, matrice regression, readiness gate]
- Phase active : ULTRA-PRIORITE / commercial AI agent CLI/API hardening: securite API, isolation multi-user, dry-run/consent, genericite stricte et contrat produit
- Dernier item complete : INIT-0154-G DONE — physically separated the legacy tech/Toulouse demo profile (`demo_tech_toulouse_profile`) out of `tests/fixtures/dev_profiles/dev_test_profiles.json` into its own explicit-opt-in fixture file `legacy_demo_profiles.json`, reachable only through a new dedicated loader `get_explicit_legacy_demo_profile(profile_id)`; the horizontal dev/test dataset now contains exactly 8 non-tech profession profiles and physically cannot surface the legacy profile via `load_dev_test_profiles`/`get_dev_test_profile`/`list_dev_test_profile_ids`. See bullet below for full detail. A small bounded follow-up to INIT-0154-F that strengthens its existing "explicit opt-in only" guarantee from "marked + listed last in the same dataset" to "physically absent from the dataset, reachable only via a dedicated loader". Etat precedent : INIT-0154-F DONE — FastJobCrawler-native application-materials skill-pack engine (src/app/application_materials/: evidence_store, job_analysis, matching, claim_audit, skill_packs, resume_planner, cover_letter_planner, ab_evaluation), an A/B baseline-vs-skill-pack evaluation interface (generate_application_materials/compare_application_materials_runs), and a 9-profile diverse dev/test fixture dataset (tests/fixtures/dev_profiles/) — all built directly on the closed INIT-0154 (A-E) profile-required/genericity foundation, with zero hidden Toulouse/AI/Data/DevOps defaults proven by dedicated tests. See bullet below for full detail. Inserted as a bounded EXTRA slice BEFORE existing INIT-0155 because the engine and its multi-profession fixtures are commercially load-bearing for any future application-generation product surface and reuse the just-closed profile-genericity guarantees while they are fresh; INIT-0155 itself is UNCHANGED (still "Product CLI separation for user/admin/dev/operator commands") and remains the next executable item. Etat precedent : INIT-0154 DONE through -E (all five slices A/B/C/D/E committed/local; profile-required gate, TargetProfile threading, active-discovery genericity gap closed, LLMSourceClassification schema neutralized).
- Item en cours (autorité d'exécution) : INIT-0155 - Product CLI separation for user/admin/dev/operator commands (INIT-0155-A validated locally: commits `d9cf94e0` and `d033e85f`, full `.\.venv\Scripts\python.exe dev.py validate` exit 0 with 3198 tests OK, skipped=9, UI build OK, smoke OK; no push per user policy; INIT-0155-B remains next for runtime confirmation enforcement)
- INIT-0154-G DONE (2026-06-07) — explicit user request: move `demo_tech_toulouse_profile` physically out of `dev_test_profiles.json` into a separate `tests/fixtures/dev_profiles/legacy_demo_profiles.json`, expose it ONLY through `get_explicit_legacy_demo_profile("demo_tech_toulouse_profile")`, never include it in `load_dev_test_profiles()` by default. Implementation: removed the legacy entry verbatim from `dev_test_profiles.json` (now exactly 8 horizontal non-tech profiles, in the same declaration order as before minus the legacy one); created `legacy_demo_profiles.json` with its own `{"_warning"/"_note"/"profiles"}` shape carrying the moved entry unchanged (`_explicit_opt_in_only: true`, same fake `@example.test`/`TestOnly!DemoTech123` credentials, same evidence/job-offer fixtures); added `get_explicit_legacy_demo_profile(profile_id)` + `UnknownLegacyDemoProfileError(KeyError)` to `tests/fixtures/dev_profiles/__init__.py` (own `_LEGACY_FIXTURE_PATH`/lazy `_LEGACY_CACHE`/deep-copy-return, mirroring the existing loader's conventions) while leaving `load_dev_test_profiles`/`get_dev_test_profile`/`list_dev_test_profile_ids` untouched — they now simply can't reach the legacy profile because it is no longer present in their source JSON (`get_dev_test_profile("demo_tech_toulouse_profile")` now raises `UnknownDevTestProfileError`, a STRONGER guarantee than the previous "marked + listed last" approach). Updated `dev_test_credentials.md` to split its index into the 8-profile horizontal table plus a dedicated "Legacy / explicit-opt-in fixture (separate file)" section. Rewrote the legacy-profile test guarantees: in `tests/test_application_materials_dev_profiles.py`, `LegacyTechProfileIsExplicitOptInTests` became `LegacyDemoProfileIsPhysicallySeparatedTests` (proves physical absence from the main dataset/loaders via `assertNotIn`+`UnknownDevTestProfileError`, proves `get_explicit_legacy_demo_profile` is the sole reachable path with independent-copy/unknown-id/marking checks using the new `UnknownLegacyDemoProfileError`, and proves the `_HIDDEN_DEFAULT_TERMS` vocabulary sweep now applies unconditionally — no special-case branch — to every profile in the horizontal dataset while the explicitly-loaded legacy profile still carries its expected tech/Toulouse vocabulary on purpose); `test_dataset_is_non_empty` now asserts exactly 8; `test_legacy_tech_profile_present` became `test_legacy_tech_profile_is_absent_from_main_dataset`. In `tests/test_application_materials_engine.py`, `test_legacy_tech_profile_works_only_as_explicit_fixture` now loads via `get_explicit_legacy_demo_profile` and additionally proves absence from `load_dev_test_profiles()`+`UnknownDevTestProfileError` from `get_dev_test_profile`; `test_dataset_loader_keeps_legacy_profile_separated` became `test_dataset_loader_excludes_legacy_profile_entirely`, asserting the OPPOSITE of its old guarantee (legacy id NOT present in `load_dev_test_profiles()` at all, vs. previously "present and last"). All 53 targeted tests OK (`test_application_materials_dev_profiles` + `test_application_materials_engine`); JSON-parse check on both fixture files OK; governance script green. Full `dev.py validate` run on current repo state — see commit/validation status in the INIT-0154-G tracking section for the final exit code and test count. No production (`src/app`) code touched — purely a `tests/fixtures/` data-and-loader refactor plus matching test rewrites, exactly as scoped.
- INIT-0154-F DONE (2026-06-07) — built a FastJobCrawler-native application-materials skill-pack engine and A/B evaluation system, plus a horizontal 9-profile dev/test fixture dataset, as a bounded extra slice inserted before existing INIT-0155 (which remains unchanged: Product CLI separation for user/admin/dev/operator commands — NOT renamed/overwritten/repurposed). Inspired by four audited external Claude/job-application skills (Varun resume-tailoring — evidence-to-requirement matching/confidence/gap-detection; Zeyad job-application-assistant — workflow structure/ATS/gap-narrative/company-strategy; Jezweb resume-cover-letter — CAR bullets/anti-generic writing/special cases; Saif claude-job-applications — export/PDF inspiration only), reimplemented natively with NO external skill-runtime dependency and NO copied code — only the listed *ideas* were reused, each rebuilt from scratch as deterministic, in-memory, provider-neutral Python. New module `src/app/application_materials/` (evidence_store.py, job_analysis.py, matching.py, claim_audit.py, skill_packs.py, resume_planner.py, cover_letter_planner.py, ab_evaluation.py): job_analysis extracts requirements/ATS-keywords from job-offer text via local regex (no LLM); matching classifies each requirement against the candidate's evidence as DIRECT/TRANSFERABLE/ADJACENT/WEAK/GAP with deterministic per-level confidence (0.95/0.7/0.5/0.3/0.0) using an explicit, profession-neutral transferable-skill-family map (service-client, caisse, teamwork, organisation, communication/care, safety/hygiene, manual-labor, admin families — none privileging tech/Toulouse); claim_audit classifies every proposed resume/letter sentence as SUPPORTED/INFERRED/WEAK_INFERENCE/UNSUPPORTED against the evidence, and `split_allowed_and_blocked` guarantees UNSUPPORTED claims never reach final documents; five internal skill packs registered (baseline = minimal verbatim-evidence planning, all advanced flags off; varun_matching = evidence-matching + gap-narrative, TRANSFERABLE-or-better bullets; zeyad_workflow = adds ATS-keyword planning + company strategy; jezweb_writer = CAR bullets + anti-generic rules + career-change/employment-gap/under-/over-qualification special cases, deliberately use_evidence_matching=False as a pure-writing-quality pack; combined_v1 = all flags on, the A/B "main candidate" pack). Both planners gate every sentence through the claim audit and structurally diverge baseline-vs-matched (fixed a real bug mid-implementation where the cover-letter body was mode-blind and echoed job-requirement text in BOTH modes, which would have made the A/B comparison structurally meaningless — now baseline never references job-requirement text, only the candidate's own evidence). Top-level `generate_application_materials(candidate_profile, job_offer, evidence_items, mode="baseline"|"skill_pack", skill_pack_id=None|<pack_id>, llm_fn=None)` returns `{mode, skill_pack_id, resume_plan, cover_letter_plan, claim_audit, quality_scores, blocked_claims, warnings, tone_note}`; `llm_fn` (provider-neutral `Callable[[str], str] | None`) is invoked at most once for a clearly-labeled non-claim "tone_note" that never enters bullets/paragraphs/claim-audit — `None` (the default) yields a fully deterministic, network-free run, and every test uses either that default or a counting mock, never a real provider. `compare_application_materials_runs(baseline_result, skill_result)` returns per-metric baseline/skill_pack/delta dicts (requirement_coverage, gap_count, ats_keyword_coverage, evidence_coverage, generic_phrase_count, resume_bullet_count, cover_letter_paragraph_count, claims_supported/inferred/weak_inference/unsupported, blocked_claim_count). New dev/test fixture dataset `tests/fixtures/dev_profiles/` (dev_test_profiles.json + dev_test_credentials.md + loader `__init__.py`): 9 horizontal profession profiles in declaration order — restaurant_service_lyon, administrative_assistant_nantes, healthcare_support_bordeaux, construction_worker_rennes, education_support_grenoble, student_job_paris, career_change_retail_to_admin, international_remote_support, and `demo_tech_toulouse_profile` listed LAST and marked `_explicit_opt_in_only: true` (never returned by any "give me a profile" helper — `get_dev_test_profile` raises `UnknownDevTestProfileError` for unknown ids; there is no generic/default lookup path that could silently land on it). Every credential uses an RFC-2606 reserved domain (`@example.test`) and an obvious fake password (`TestOnly!<Theme>123` — TestOnly!Restaurant123/Admin123/Healthcare123/Construction123/Education123/Student123/Reconversion123/RemoteIntl123/DemoTech123); `dev_test_credentials.md` is prominently marked DEV/TEST ONLY, FAKE PASSWORDS, NEVER USE IN PRODUCTION, SAFE TO COMMIT BECAUSE THEY ARE TEST FIXTURES ONLY; the loader (`load_dev_test_profiles`/`get_dev_test_profile`/`list_dev_test_profile_ids`) lives under `tests/fixtures/` (never importable from `src/app` production code paths) and returns deep copies so test mutation never leaks via the module-level cache. Two new test files: `tests/test_application_materials_dev_profiles.py` (20 tests: credentials file existence/marking/domain hygiene, dataset shape/profession-coverage/naming guardrails, legacy-fixture explicit-opt-in-only proof including a vocabulary sweep showing ONLY the legacy profile carries tech/Toulouse terms) and `tests/test_application_materials_engine.py` (31 tests: skill-pack registry shape, claim-audit SUPPORTED/UNSUPPORTED/blocking, TRANSFERABLE-classification + GAP-detection — including the structural proof that GAP only fires on a fully-empty evidence pool while any evidence at all downgrades to WEAK, baseline/combined_v1 generation smoke + structural-shape tests, all 9 dev profiles generating cleanly end-to-end via `load_dev_test_profiles`/`get_dev_test_profile`, a controlled-fixture A/B test proving `ats_keyword_coverage` is *structurally guaranteed* higher under `combined_v1` than `baseline` — only matching-enabled packs ever echo job-side-only vocabulary back, baseline structurally cannot — a no-hidden-defaults sweep across every non-legacy profile/mode pairing, and provider-independence tests proving deterministic output with `llm_fn=None` and that a counting mock `llm_fn` is invoked at most once with its output never leaking into claims). Total 51 new tests, all pure-function/in-memory/mocked-LLM — zero real network or LLM calls anywhere. Explicitly out of scope per the brief: full DOCX/PDF/LaTeX export (deferred), no external skill-runtime import, no copied external-repo code. Local commit `366d894` (NOT pushed); `tests.test_profile_required`+`test_server_workflow`+`test_scorer` (116 tests), full `*application*`/`*profile*` discovery (261+108 tests), governance check, and `git diff --check` all green on current repo state.
- INIT-0154-F-VALIDATION-AND-PROFILE-AUDIT DONE (2026-06-07) — bounded follow-up audit closing the two gaps the original INIT-0154-F report flagged: (1) full `dev.py validate` had not yet been run against the changeset, and (2) the dev/test profile dataset's *actual content* (not just its tests) needed an explicit read-through to rule out "developer profiles disguised as generic fixtures". Read `tests/fixtures/dev_profiles/dev_test_profiles.json` end-to-end and produced a profile_id/target_role/profession_category/location/tech-flag/classification table for all 9 profiles: all 8 non-demo profiles (restaurant_service_lyon, administrative_assistant_nantes, healthcare_support_bordeaux, construction_worker_rennes, education_support_grenoble, student_job_paris, career_change_retail_to_admin, international_remote_support) classified **NON_TECH_OK** — none reference programming languages, frameworks, AI/ML/LLM, DevOps tooling, or Toulouse anywhere (display name, headline, summary, skills, roles, locations, evidence, sample job offer); `demo_tech_toulouse_profile` classified **EXPLICIT_TECH_DEMO_OK** (last in declaration order, `_explicit_opt_in_only: true`, raises `UnknownDevTestProfileError` if not referenced by exact id — no default-lookup path can reach it). Credentials re-verified safe: `@example.test` domains only, `TestOnly!<Theme>123` fake passwords, file prominently marked DEV/TEST ONLY/FAKE PASSWORDS/NEVER USE IN PRODUCTION/SAFE TO COMMIT, no real personal data or tokens. **No tech bias found in any non-demo profile — no fix, no rewrite, no test changes were needed** (matches the FIX POLICY's "do not rewrite the engine unless the audit proves the profiles are wrong"). Then ran, sequentially, the full validation chain on the current repo state: targeted suites (`test_application_materials_dev_profiles`+`test_application_materials_engine` = 51 tests OK; `*application*.py` discovery = 261 tests OK; `*profile*.py` discovery = 108 tests OK; governance script green; `git diff --check` clean) **and, for the first time against this changeset, the full `.\.venv\Scripts\python.exe dev.py validate`: 3182 tests, OK (skipped=9), UI build succeeded (`✓ built in 3.20s`), validation smoke check completed, exit code 0**. No files needed changing (audit-only, no fix triggered), so no new commit was created — `366d894` remains the INIT-0154-F commit, still local/not pushed. **INIT-0154-F is now formally and fully closed**, including the full-validation gate the original report had explicitly flagged as outstanding. Recorded in detail in the "Follow-up audit: profile dataset content verification" subsection of `tracking/items/INIT-0154-profile-required-...md`. INIT-0155 remains unchanged and is the next executable item.
- INIT-0154-E DONE (2026-06-07) — neutralized the LLMSourceClassification persisted schema/vocabulary itself, closing the residual genericity gap explicitly deferred at the end of INIT-0154-D ("changing job_domain/geography/has_developer_jobs touches db/schema.sql + persistence + a dozen tests = real architecture rewrite"). Replaced the structured-output enum vocabulary end-to-end: job_domain (tech|ai_ml|general|niche_other, tech-as-default) -> resource_focus (multi_profession|profession_specific|sector_specific|general_job_board|niche_other|unknown); geography (with privileged "toulouse") -> geographic_scope (global|remote|country|region|city|unknown) + geographic_focus (free-text place name, e.g. "Toulouse"/"Lyon"/"France" — an ordinary value, not a privileged category); has_developer_jobs (bool, developer-as-generic-usefulness-signal) -> has_relevant_job_listings (profession-neutral). Rewrote _CLASSIFICATION_PROMPT and LLMSourceClassification dataclass in llm_classifier.py (defaults changed from "other"/"general" to "unknown"); propagated renames through active_discovery.py (DiscoveryCandidate), harvest.py (HarvestCandidate + _process_links), source_candidates.py persistence (SOURCE_CANDIDATE_COLUMNS/SELECT/from_row/create/upsert — public surface now exposes ONLY the new neutral columns), cli/main.py and admin_sources.py display wiring. Backward compatibility: added 3 new columns to schema.sql, kept llm_geography/llm_job_domain physically present but marked `-- deprecated (INIT-0154-E)`, bumped SCHEMA_VERSION 32->33, added _migrate_source_candidate_classification_vocabulary (backfills new columns from old via _GEOGRAPHY_TO_SCOPE_FOCUS/_JOB_DOMAIN_TO_RESOURCE_FOCUS mapping dicts, idempotent, NULL-safe — old NULL data stays NULL rather than defaulting to a privileged value). New/rewritten tests: test_llm_source_classifier.py rewritten (30 tests incl. new test_restaurant/healthcare/construction/administrative_*_classifies_cleanly, test_toulouse_source_is_ordinary_city_not_privileged_category, test_developer_source_is_ordinary_profession_specific_data, test_prompt_requests_profession_neutral_structured_fields, test_structured_output_no_longer_requires_old_privileged_fields); test_active_discovery.py (23 tests), test_harvest_llm_integration.py (13 tests) updated to new field names; test_llm_promotion_logic.py/test_promote_candidates_limit.py/test_sources_promotion_quality.py inline schema fixtures extended with the 3 new columns (52 tests combined); new migration test test_bootstrap_migrates_legacy_source_candidate_classification_vocabulary in test_db_bootstrap_regression_migration.py proves a pre-INIT-0154-E DB (llm_geography="toulouse"/llm_job_domain="tech" etc.) migrates to ("city","Toulouse","profession_specific") — i.e. Toulouse/tech become ordinary values, not silently-defaulted privileged ones — and that NULL legacy data stays NULL; idempotency re-run verified (10 tests OK). All pure-function/mocked-LLM/in-memory-or-temp-file-SQLite — zero real network/DuckDuckGo/LLM calls. local commit pending — see report for hash; full dev.py validate run before commit.
- INIT-0154-D DONE (2026-06-07) — closed the active-discovery profile-genericity gap flagged as the open issue at the end of INIT-0154-C, WITHOUT rewiring run_active_discovery into the worker (explicitly descoped — see "do not rewrite the worker pipeline" / "do not wire DuckDuckGo/LLM active discovery into the continuous worker" in the corrective brief; the prior "design a per-user active-discovery entry point" framing for -D was superseded by a narrower audit-and-close brief). Audited every active-discovery surface (admin route /admin/sources/discover-active = consent-gated global-catalog admin route, left untouched and correctly classified as not requiring a per-user TargetProfile; CLI `sources discover-active` = the de-facto product-facing single-operator entry point, where the hidden defaults actually lived; run_active_discovery/query_generator orchestration = clean, neutral LLM prompts already). Found and removed TWO distinct hidden-default layers: (1) profile_query_builder.py — GENERIC_DISCOVERY_QUERIES dev-biased fallback ("remote dev jobs aggregator"/"digital nomad jobs"/etc, silently used whenever the local profile had zero signal) deleted outright, builder now returns [] and the CLI blocks with exit code 2 + clear message ("there is no generic fallback") instead; titles=profile.job_titles or ("software developer","developer") invented-occupation fallback replaced with profile.job_titles or profile.sectors (never invents a hardcoded occupation); FIVE separate hardcoded "developer"/"developpeur"/"tech" substrings stripped from otherwise profile-driven query templates, the worst being an unconditional `if is_france: append("job board developpeur France"); append("recrutement tech Occitanie")` that silently injected Toulouse-region developer queries into EVERY France-located profile's discovery run regardless of the user's actual occupation/sector (e.g. a Lyon restaurant server would also search Toulouse-area dev jobs); (2) llm_classifier.py — _CLASSIFICATION_PROMPT told the LLM the goal was "developer/AI jobs in Toulouse/France/remote" and to score relevance as "very relevant for dev/AI job search", meaning even perfectly profile-driven non-tech query results would have their candidates scored against a hardcoded developer/Toulouse yardstick and silently suppressed by min_relevance — reworded to a neutral "ANY profession, sector, or location" framing while deliberately leaving the persisted structured-output schema/enum (job_domain/geography/has_developer_jobs) untouched (changing those touches db/schema.sql + persistence + a dozen tests = real architecture rewrite, noted as a deferred non-blocking residual gap in the tracking item). 11 rewritten/added tests in test_profile_query_builder.py (restaurant/service, administrative-assistant, healthcare-vs-restaurant-same-city, explicit-tech-Toulouse-demo-allowed-only-when-named, missing-profile-returns-empty, country-only-does-not-invent-titles, plus a shared _assert_no_hidden_defaults helper) + 1 new test in test_llm_source_classifier.py (prompt-neutrality assertion via mocked generate()); all pure-function/mocked-LLM, zero real network/Ollama calls. local commit pending — see report for hash; targeted+sweep+full dev.py validate results in the INIT-0154-D tracking section.
- INIT-0154-C DONE (2026-06-07) — threaded the active TargetProfile through scoring, source discovery, workflow reports and exports; new scoring_args_from_profile/summarize_target_profile helpers in target_profile.py (compat-default explicitly degrades to (None, None) — branches on is_compat_default, NOT truthiness, since COMPATIBILITY_DEFAULT carries real hardcoded python-developer/data-engineer/Toulouse/fr/remote_ok vocabulary that must never leak as if it were a real preference); run_crawl_sources gained target_roles/target_locations params forwarded to score_job_opening; continuous.py gained _resolve_cycle_user_id/_resolve_active_target_profile profile-context-adapter helpers (reusing existing non-HTTP target_profile_guard.load_active_target_profile_for_user — no new HTTP-unsafe loader, no app.server/app.workers circular import); _run_step_crawl_openings now profile-driven; adjacent bug found+fixed: _run_step_qualification was hardcoded to user_id=1 for all users, now threads the authenticated user's real user_id; workflow.py _serialize_run_detail adds safe target_profile_summary metadata (roles/locations/countries/remote_policy/is_compat_default only — never display_name/CV/contact data) to GET /workflow/runs/{id} and /runs/latest; 14 new tests (4 TestProfileDrivenWorkerContext incl. two-complete-profiles-differ-materially + missing-profile-degrades-to-generic-not-tech-toulouse; 2 extended detail-payload assertions in test_server_workflow.py; 6 direct TestScoringArgsFromProfile/TestSummarizeTargetProfile unit tests in test_profile_required.py; 2 more in autopilot for qualification user_id threading); 207+ targeted tests OK; all 4 INIT-0154 acceptance criteria now satisfied. Deliberately did NOT wire run_active_discovery (real DuckDuckGo/LLM calls, admin/CLI-only today) into the worker — would mean rewriting worker control flow and/or live calls in tests; proposed as properly-scoped INIT-0154-D follow-up. local commit pending.
- INIT-0154-B DONE (2026-06-07) — wired require_complete_profile gate into product routes via new src/app/server/services/target_profile_guard.py (require_active_target_profile_for_user → 422 TARGET_PROFILE_REQUIRED); gate called first in POST /api/v1/workflow/start, /step, /resume (the 3 entry points to personalized search/scoring/source-discovery/application-generation); deliberately NOT gated: onboarding progress/step, profile read/update, catalog browsing (companies, workflow runs/status) — those must stay reachable without a profile and don't score/recommend; admin/global catalog routes untouched; multi-profile regression matrix (restaurant/admin/construction/healthcare/legacy-Toulouse-tech) proves gate is completeness-only, content-agnostic; new TargetProfileGateScopeTests (7 tests) proves onboarding/profile/catalog stay reachable without a profile; _seed_target_profile added to test_server_workflow_owner_scope setUp; fixed 4 pre-existing Windows teardown PermissionError/OSError tests via _use_fake_worker_runner (controller._worker_runner patch, same pattern as WorkflowStartConsentGateTests); 68 targeted tests OK in 51.5s; dev.py validate green: 3104 tests OK (skipped=9) in 1884.6s + UI build OK (850 modules) + smoke OK, exit 0; local commit pending. Genericity gap remains for scoring/source-discovery/report-metadata wiring — proposed as INIT-0154-C.
- INIT-0154-A DONE (2026-06-06) — ProfileRequiredError + require_complete_profile gate; scorer profile-driven (target_locations/target_roles, no hardcoded Toulouse rejection); company_analyst prompt profile-driven; followup generator profile-driven; import_csv default_city=None + has_toulouse_presence=False; config DEFAULT_PRIMARY_GEOGRAPHIES=(); cli main --default-city default=None; 20 new profile_required tests; test_scorer rewritten with multi-profile matrix (9 non-tech/non-Toulouse); test_config/test_company_analyst updated; 197+ targeted tests OK; local commit 5245380.
- INIT-0153-A DONE (2026-06-04) — audit slice complete; 29 live-action surfaces classified; WorkflowControlPayload.dry_run default fixed to True; test_workflow_step_default_dry_run_is_true added; 24 workflow tests OK; governance pass; local commit 06000cc.
- INIT-0153-B DONE (2026-06-04) — automation_permission consent gate enforced; new service live_action_safety.py; game/commands/scan, /qualify, /build-drafts and /workflow/start blocked when dry_run=False and automation_permission=False; 403 AUTOMATION_CONSENT_REQUIRED; 11 new game consent tests; 5 new workflow consent tests; 31+29 tests OK; governance pass; local commit pending.
- INIT-0153-C DONE (2026-06-04) — send_permission consent gate enforced on POST /applications/{id}/send; _read_consent_flag generic helper added; require_send_consent added to live_action_safety.py; explicit ownership check before consent gate to prevent cross-user leakage; 5 new consent tests; 16 send tests OK; local commit c007f81.
- INIT-0153-D DONE (2026-06-04) — central live_action_audit_log table added to schema.sql; SCHEMA_VERSION bumped 31→32; live_action_audit.py persistence module with record_live_action_attempt + list_live_action_audit_entries; 14 new tests (schema/bootstrap/insert/filter); 118 related tests OK; route integration deferred to INIT-0153-E; local commit 06ad49d.
- INIT-0153-E DONE (2026-06-04) — audit log wired into all 5 consent-gate call sites; require_automation_consent + require_send_consent extended with optional connection/action_type/target_type/target_id/metadata audit params; workflow/start gets Depends(get_db); blocked+allowed+dry-run rows recorded and committed at gate boundary; 7+3+5+3 new tests; 21+19+36+32 targeted tests OK; governance pass; local commit a72e6ac.
- INIT-0153-F DONE (2026-06-05) — consent gate + audit wired on POST /workflow/step and POST /workflow/resume; workflow/step gets runtime_config dep; workflow/resume gets connection + runtime_config deps; require_automation_consent called before controller; action_type=workflow_step|workflow_resume; target_id=step|resume; dry_run bypass preserved; blocked→403+audit row; allowed→audit row+proceed; 5+3+5+3 new tests; 48 workflow tests OK; governance pass; local commit 533b261.
- INIT-0153-F-VALIDATION-FIX DONE (2026-06-05) — pre-existing Google Sheets CLI subprocess test failures fixed; root cause: APPDATA override dropped user site-packages (bs4) from sys.path causing ImportError exit code 1 instead of 2; fix: set PYTHONUSERBASE before APPDATA override in 5 test setUp methods; 98 sheet tests OK; 3009 tests OK, 9 skipped, UI build OK, smoke OK; local commit f8d22f4.
- INIT-0153-G DONE (2026-06-05) — per-user daily email send quota enforced on POST /applications/{id}/send; count_allowed_email_sends_since added to live_action_audit.py; _read_email_send_quota + count_email_sends_for_quota + require_email_send_quota added to live_action_safety.py; quota field quotas.daily_email_send_quota in game preferences JSON, default 10/day; quota snapshot taken BEFORE require_send_consent to avoid counting current request's consent row; 5 new quota tests (under-quota/at-quota/dry-run/consent-before-quota/user-isolation); 24 send tests OK; dev.py validate exit 0; local commit 592c92f.
- INIT-0153-H DONE (2026-06-05) — continuous worker auto-apply consent gate enforced; check_automation_consent_flag + check_send_consent_flag (process-safe, no HTTPException) added to live_action_safety.py; _current_worker_config module variable added to continuous.py (same pattern as _current_reporter); _run_step_auto_apply gates live runs on automation_permission (blocks whole step + audit row) and send_permission (suppresses SMTP transport only, non-email channels unaffected + audit row); dry_run=True always allowed without consent; allowed live run records allowed audit row; function signature unchanged so existing mocks/tests unaffected; 14 new tests in test_continuous_worker_safety.py; 74+60+80 existing tests OK; dev.py validate exit 0; local commit 3054f60.
- INIT-0153-I DONE (2026-06-05) — final gate audit; 28 surfaces classified; blocking gap: game_command_resume had no require_automation_consent + dry_run=False default; fix: added require_automation_consent + connection + runtime_config deps (same pattern as scan/qualify/build-drafts); 3 new resume consent tests + 4 existing resume tests updated to dry_run=True; 39 game command tests OK; 171+58 targeted tests OK; governance pass; local commit 163cf85.
- INIT-0153-J DONE (2026-06-05) — closed remaining gaps: worker email quota (check_email_send_quota + quota gate in auto_apply), composite Sheets dry_run (dry_run=False added to 3 routes, skip application creation/Sheets write on dry_run=True); worker followup classified SAFE (DB-only); worker crawl classified DEFERRED (read-only); CLI classified OPERATOR-LOCAL; 4 new quota tests + 12 new dry_run tests; 216 targeted tests OK; local commit c8174d7.
- INIT-0153-J-VALIDATION-FIX DONE (2026-06-06) — fix(test): WebSocket resume test must use dry_run=True; test_resume_command_emits_game_state_changed was sending json={} (dry_run=False) which caused require_automation_consent to return 403 before _emit_sync, so ws.receive_json() blocked forever; one-line fix; 28 WebSocket tests OK in 21s; local commit ab6ef58.
- INIT-0153 DONE (2026-06-06) — CONFIRMED VALIDATED: dev.py validate exit 0; 3050 tests OK (skipped=9); UI build 850 modules OK; smoke check OK; all live-action gaps fixed or classified; pre-existing ResourceWarning noise (test_cli dispatch-stub, test_sources_coverage_report) noted as separate follow-up, not blocking.
- Dernier item complete : INIT-0153 DONE (2026-06-06) — full validate confirmed green: 3050 tests OK, UI build OK, smoke OK, exit 0; commits c8174d7 + ab6ef58 on dev.
- Item en cours (autorité d'exécution, historique) : INIT-0154 - Profile-required generic behavior with no hidden Toulouse/AI/Data fallback — CLOSED. All five slices (A/B/C/D/E) DONE, all 4 acceptance criteria satisfied, and the residual LLMSourceClassification schema-vocabulary genericity gap (deferred at the end of -D) closed by -E. See lines 6-8 above for the authoritative current-state summary; superseded by the active pointer at line 7 (current execution item: INIT-0155).
- Prochain prompt executable (PRIORITE) : INIT-0155 - Product CLI separation for user/admin/dev/operator commands (per priority sequence, line 69 below — INIT-0154 fully closed through -E, no further -F/-G slices proposed or required).
- Branche autorisée pour l'item en cours : dev
- Branche historique à ne plus réutiliser : feature/init-0042-universal-onboarding (toutes les anciennes branches feature/* fix/* ont été supprimées — modèle two-branch main+dev depuis 2025-07)
- Moteur autonome : EVO-0025, EVO-0026, EVO-0027 et INIT-0099 sont implémentés ; le seul gate restant pour dégel phase 10 est au moins un envoi réel tracé en DB locale.
- EVO-0050 a EVO-0065 : GEL IMPLEMENTATION — aucun code jeu/Godot tant que le gate "envoi réel tracé en DB" n'est pas levé explicitement ici.
- Tests : `.\.venv\Scripts\python.exe dev.py validate` vert (EVO-0079, validation repo complete); tests cibles EVO-0079 verts: `.\.venv\Scripts\python.exe -m unittest tests.test_crawl_run_pagination tests.test_workflow_autopilot tests.test_crawl_run tests.test_crawl_run_scoring tests.test_server_sources_candidates -v` (72 tests); test live GitHub public opt-in conserve (`FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS=1`) mais non relance pour EVO-0079; smoke API GitHub reel precedent conserve comme reference EVO-0072.
- Validation : INIT-0098 DONE 2026-05-02 — schema.sql, profile.py, bootstrap.py, test_qualification.py mis a jour; additive migration safe; SCHEMA_VERSION 17
- Validation INIT-0084-A (2026-05-02) : 09a topology+ownership contract created, committed d48c4e2
- Validation INIT-0084-B (2026-05-02) : 09b HTTP bridge contract created; covers 5-screen endpoint surface, 5 failure classes, per-screen fallback, 12 interdictions, stub contract, constraint guard mapping; grounded in actual backend routes
- 2026-05-02 INIT-0084-C (2026-05-02) : 09c honest launch path contract created; real backend port 8420 documented; real health probe path /api/v1/health documented; two 09b factual errors formally corrected; four startup states + three operating modes + Windows dev procedure all documented; honest acknowledgement that game/ not yet scaffolded
- 2026-05-02 INIT-0085-A screen inventory: `docs/evolution/10a_phase10_screen_inventory.md` produced; 13 screens catalogued (5 Tier 1 vertical slice, 5 Tier 2 deferred, 2 Tier 3 drill-down, 1 shell); EVO ownership and scene folder targets recorded per screen; agent_base lock rule stated; INIT-0092/INIT-0094 handoff boundaries stated; backend endpoint families cross-referenced to 09b; no interaction behavior or navigation transitions defined (correctly deferred)
- 2026-05-02 INIT-0085-B navigation graph and state map: `docs/evolution/10b_phase10_navigation_graph_and_state_map.md` produced; shell state machine (6 states + transitions) locked; 4 startup entry points mapped to 09c scenarios; fully-connected Tier 1 nav graph defined with contextual forward transitions; Tier 2/agent_base forbidden transitions listed; Tier 3 drill-down rules scoped to parent screen; 3-layer nav model (global/drill-down/overlay); 6 anti-slop constraints; reentry and restoration rules; handoff to INIT-0085-C and INIT-0094 explicit
- 2026-05-02 INIT-0085-C screen ownership close: `docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md` produced; layer ownership table (shell/screen/bridge/runtime/future) locked; per-screen ownership contract (role, inputs, outputs, layer boundary) for all 5 Tier 1 screens; minimal display state sets per screen (loading/empty/ready/recoverable_error/degraded); explicit out-of-scope lists; downstream handoff table to INIT-0091/0092/0094/0096 and EVO-0052 through 0058; 12 locked facts preventing downstream redefinition; 5 anti-slop boundaries stated; INIT-0085 closed

- 2026-05-02 INIT-0086-A asset families and naming: `docs/evolution/11a_phase10_asset_families_and_naming_contract.md` produced; 9 canonical asset families locked (ui, icons, rooms, props, characters, cards, overlays, fonts, animations); game/assets/ directory structure locked (aligned with 09a); filename conventions locked with per-family patterns, field definitions, 3-digit zero-padded versioning, and canonical examples; text-in-texture policy stated; 8 locked facts; Tier 1 / Tier 2 / agent_base scope constraints tied to INIT-0090 gate; downstream handoff to INIT-0086-B, INIT-0086-C, INIT-0093, EVO-0063 explicit
- 2026-05-03 INIT-0086-B asset slicing and import: `docs/evolution/11b_phase10_asset_slicing_and_import_contract.md` produced; per-family slicing rules locked for all 9 families; atlas grouping strategy locked; animation metadata format locked (_meta.md companion, 7 mandatory fields); canonical Tier 1 character states locked (idle/action/alert/depart); Godot import expectations locked (Nearest filter, lossless, no mipmaps for all pixel-art); 10 locked facts; 8 anti-drift rules; downstream handoff to INIT-0086-C, INIT-0093, INIT-0087, EVO-0063 explicit; product tests intentionally not run (doc-only slice)
- 2026-05-04 INIT-0086-C runtime handoff: `docs/evolution/11c_phase10_asset_runtime_handoff_contract.md` produced; name-based binding principle locked (no versioned path literals in scene scripts); AssetRegistry contract locked (held by app_runtime.gd, not a standalone autoload); manifest schema locked (asset_manifest.json, :: separator, # atlas fragments); typed AssetRegistry API surface locked (8 methods); per-family runtime binding requirements locked for all 9 families; placeholder/stub rules locked; 6 manifest validation pre-conditions locked; 10 locked facts; 6 anti-drift rules; downstream handoff to EVO-0063, EVO-0050, INIT-0087, INIT-0093 explicit; product tests intentionally not run (doc-only slice)
- 2026-05-03 EVO-0027-A followup API + email reception contract: `docs/evolution/14a_evo0027_followup_api_and_email_reception_contract.md` produced; POST /api/v1/applications/:id/followup contract locked (input, logic, response, error codes, MAX_FOLLOWUPS=2); cadence J+7/J+14/J+21 locked; schema additions locked (followup_count, last_followup_at, response_detected_at, response_channel + table application_followup_attempts, SCHEMA_VERSION 18); IMAP polling retained as minimal viable option; threading header matching (In-Reply-To/References) locked; no IMAP email deletion; IMAP absent = silent no-op; keyword escalation locked (no ML in EVO-0027); module structure src/app/followup/ locked (scheduler/generator/response_detector/escalator); 4 sub-items EVO-0027-A through D defined
- 2026-05-03 EVO-0027-B schema v20 + followup API + scheduler + tests: SCHEMA_VERSION=20; applications columns (followup_count, last_followup_at, response_detected_at, response_channel) added; application_followup_attempts table created; src/app/followup/__init__.py + scheduler.py (MAX_FOLLOWUPS=2, FOLLOWUP_INTERVALS_DAYS=[7,14], FollowupCandidate, list_applications_due_for_followup); POST /api/v1/applications/{id}/followup route (200/404/409); _mark_application_sent sets next_followup_at; persistence layer (followup_attempts.py); 11 scheduler tests + 8 API tests; python dev.py validate: 2095 tests OK + UI build OK + smoke OK; commit dbb89ab


## Autorité d'exécution et gel
- Les seuls champs qui autorisent le prochain travail sont les trois lignes d'autorité d'exécution en tête de ce fichier.
- PIVOT 2026-05-29 : la personnalisation codee en dur autour d'un seul profil utilisateur est un bloqueur commercial prioritaire. INIT-0112 reste important mais passe derriere INIT-0125 a INIT-0133 tant que le produit n'est pas profil-driven et beta-user-safe.
- INIT-0125 a INIT-0143 forment la chaine de readiness commerciale beta : genericisation, comptes, isolation, onboarding, observabilite, telemetry, bug reports, operations serveur, cloud/business model, securite/privacy, beta gates.
- PIVOT CORRECTIF 2026-06-01 : INIT-0150 a INIT-0160 forment la chaine corrective issue de l'audit CLI/API commercial agent. La premiere implementation autorisee est uniquement INIT-0151-A; ne pas lancer le durcissement commercial large, la CLI produit, le scoring, la source discovery, la generation CV, ou l'automatisation live avant autorisation explicite ici.
- INIT-0113 a INIT-0124 forment un backlog planifie de parite `demo/index.html` versus API, repris en backlog UI/UX operationnel; ils ne changent pas l item en cours, le prochain prompt prioritaire, ni la branche autorisee.
- Ne jamais déduire le prochain item du plus grand numéro de phase, d'un prompt riche du catalogue, ou d'un doc phase 10 récemment modifié.
- La chaîne `EVO-0050` à `EVO-0065` reste gelée pour l'implémentation. Les docs phase 10 sont du contexte de design uniquement tant que le présent fichier ne lève pas explicitement le gel.
- La voie RPG Maker MZ agentic command-center est une voie de prototype/interface bornee. Elle ne degele pas automatiquement la chaine `EVO-0050` à `EVO-0065` et ne supprime pas les contrats historiques Godot.
- `INIT-0102` à `INIT-0111` doivent respecter le cadrage agentique corrige. La reprise doit partir de la nouvelle version de `INIT-0103` avant toute implementation verticale.
- FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiee. Le gameplay represente une IA agentique industrielle de recherche d'emploi : campagnes, agents, lots, regles, seuils, exceptions, pipeline, observabilite, apprentissage et preuves.
- Le flux normal ne doit jamais exiger que le joueur valide les candidatures une par une. Toute boucle principale offre -> CV -> lettre -> validation -> envoi unitaire est hors scope et doit etre corrigee avant implementation.
- Aucun item RPG Maker MZ ne peut declencher d'action externe reelle sans passer par les consentements `/api/v1/game/consent` et les dry-runs/previews prevus.
- `feature/init-0042-universal-onboarding` est une branche historique de parking/intégration. Elle reste utile en lecture, mais elle est interdite pour tout nouveau travail.
- Les collisions d'identifiants de branches déjà présentes dans l'historique sont documentées dans `tracking/branch_governance.json`; elles ne doivent jamais servir de modèle pour de nouvelles branches.

## Note UI/UX demo.html/API parity
- 2026-05-27 UI/UX pass: `docs/evolution/21_demo_uiux_operational_backlog.md` ajoute le cadrage interface pour INIT-0113 a INIT-0124: etat avant action, batch-first, exception-driven, etiquettes honnetes, debug drawer, consent/preflight, preuve et drill-down. Principe corrige: pas de donnees inventees ni substituts navigateur en demo mode; afficher etats vides/erreur/manquant quand le backend ne fournit pas la donnee. Cette note est informative et ne modifie pas l'autorite d'execution.

## Note commercial beta / genericisation
- 2026-05-29 commercial beta pivot: le produit ne doit plus supposer qu'un utilisateur cherche un poste IA/Data/Software/DevOps a Toulouse/France. Toute logique de scoring, enrichissement, source discovery, reporting, demo UX ou automatisation doit derivere du `TargetProfile` actif, d'un source pack explicite, ou d'un profil de compatibilite/demo nomme.
- Les zips de tracker places a la racine doivent etre integres sans implementer de code produit dans la meme passe. Apres integration tracker, lancer `python scripts/validate_tracking_governance.py` si disponible et `git diff --check -- tracking docs`.
- Ordre prioritaire apres le patch correctif 2026-06-01 : INIT-0151 micro-slices -> INIT-0152 -> INIT-0153 -> INIT-0154 -> INIT-0155 -> INIT-0156 -> INIT-0157 -> INIT-0158 -> INIT-0159 -> INIT-0160. Les items demo.html/API parity INIT-0113 a INIT-0124 restent valides, mais leur implementation beta doit tenir compte de l'authentification, des workspaces, de la telemetry et des bug reports.

## Anomalies historiques à corriger sans dériver le produit
- doublons de trackers supprimés : `EVO-0006`, `EVO-0007`, `EVO-0028`
- collisions de branches historiques connues : `INIT-0026`, `INIT-0042`, `INIT-0072`
- documents historiques marqués explicitement comme snapshots pré-implémentation quand ils décrivent des gaps désormais fermés

## Documents de conception
- [00 Vision](../../../docs/evolution/00_vision.md)
- [01 Audit etat actuel](../../../docs/evolution/01_current_state_audit.md)
- [20 Demo HTML API gap backlog](../../../docs/evolution/20_demo_html_api_gap_backlog.md)
- [22 Commercial beta genericization masterplan](../../../docs/evolution/22_commercial_beta_genericization_masterplan.md)
- [23 Target profile and multi-user contract](../../../docs/evolution/23_target_profile_multi_user_contract.md)
- [24 Observability, bug and telemetry contract](../../../docs/evolution/24_observability_bug_telemetry_contract.md)
- [25 Commercialization, cloud and business model](../../../docs/evolution/25_commercialization_cloud_business_model.md)
- [27 CLI/API commercial agent corrective audit](../../../docs/evolution/27_cli_api_commercial_agent_corrective_audit.md)
- [28 Codex commercial hardening prompt packs](../../../docs/evolution/28_codex_commercial_hardening_prompt_packs.md)
- [02 Architecture cible](../../../docs/evolution/02_target_architecture.md)
- [03 Specification UI](../../../docs/evolution/03_ui_specification.md)
- [04 Couche API](../../../docs/evolution/04_api_layer.md)
- [05 Roadmap implementation](../../../docs/evolution/05_implementation_roadmap.md)
- [06 Protocole tracking](../../../docs/evolution/06_tracking_protocol.md)
- [07 Systeme d'execution](../../../docs/evolution/07_execution_system.md)
- [08 Catalogue de prompts](../../../docs/evolution/08_prompt_catalog.md)
- [09 Architecture Godot phase 10](../../../docs/evolution/09_phase10_godot_game_architecture.md)
- [14a EVO-0027-A Followup API + email reception contract](../../../docs/evolution/14a_evo0027_followup_api_and_email_reception_contract.md)
- [10 Spec ecrans et gameplay phase 10](../../../docs/evolution/10_phase10_screen_gameplay_spec.md)
- [11 Pipeline assets et import phase 10](../../../docs/evolution/11_phase10_asset_pipeline_and_import.md)
- [12 Validation visuelle/gameplay phase 10](../../../docs/evolution/12_phase10_visual_gameplay_validation.md)
- [13 Reality check audit moteur autonome](../../../docs/evolution/13_engine_reality_check_audit.md) — audit 2026-05-02, base du gel EVO-0050+
- [16 RPG Maker MZ UIUX skill map](../../../docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md)
- [17 RPG Maker MZ industrial agentic gameplay contract](../../../docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md)
- [18 RPG Maker MZ prompt catalog addendum](../../../docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md)
- [19 RPG Maker MZ product interface blueprint](../../../docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md)
- [20 RPG Maker MZ command-center floor plan](../../../docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md)
- [21 RPG Maker MZ agent and dialogue contract](../../../docs/evolution/21_phase10_rpg_maker_mz_agent_dialogue_contract.md)
- [22 RPG Maker MZ HUD overlay notification contract](../../../docs/evolution/22_phase10_rpg_maker_mz_hud_overlay_notification_contract.md)
- [Agentic command center gameplay spec](../../../docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md)
- [RPG Maker MZ agentic UIUX direction](../../../docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md)

## Continuite inter-chats
- Memoire de session : `memories/session/evo-progress.md`
- Reprise : lire `docs/evolution/07_execution_system.md`
- Prompts copiables : lire `docs/evolution/08_prompt_catalog.md`
- Gate evolution : utiliser toujours le Python de la repository `.venv` pour toute validation

## Notes d'ordre d'execution
- Executer `EVO-0024` avant la chaine candidature autonome.
- Executer `EVO-0030`, `EVO-0031`, `EVO-0032` avant `EVO-0025` et `EVO-0026`.
- Traiter `EVO-0022` comme responsive + dark mode, sans faire de la PWA une cible produit principale.
- Garder `EVO-0047` aligne sur un hote desktop Ollama par defaut ; ne pas elargir implicitement le scope iPhone vers une execution locale de modeles.
- Garder `EVO-0048` read-first tant que `EVO-0049` n'a pas ferme le pairing, l'auth, l'audit, et la securite des commandes distantes.
- `INIT-0079` a `INIT-0082` sont conserves comme historique du premier rebaseline phase 10, mais ils sont supersedes par `INIT-0083` a `INIT-0089` parce qu'ils etaient trop minces pour piloter un vrai jeu desktop.
- Apres cette integration corrective, executer `INIT-0084`, `INIT-0085`, `INIT-0086`, `INIT-0087`, `INIT-0088`, puis `INIT-0089` avant toute implementation Godot concrete.
- Avant de revendiquer un vrai jeu phase 10 et avant d'ouvrir une implementation large des scenes joueur, executer aussi `INIT-0092`, `INIT-0093`, `INIT-0094`, `INIT-0096`, `INIT-0091`, `INIT-0090`, `INIT-0095`, puis `INIT-0097` pour verrouiller lexique, DA, interactions, traduction backend->fiction, ressources, vertical slice, UX emotionnelle, et feedback sensoriel minimal.
- `EVO-0062` (agent base / room simulation) est volontairement de-priorise tant que le vertical slice honnete `QG -> Quetes -> Forge -> Campagnes -> Journal` n'est pas prouve.
- La chaine principale du produit jeu desktop est `EVO-0050` a `EVO-0065` : Godot 4 desktop game client, backend Python local source de verite, assets/import, validation visuelle/gameplay, puis packaging.
- Les anciens `EVO-0046` a `EVO-0049` deviennent des items de transition/autorite/pairing autour du desktop host et du compagnon mobile, pas la chaine complete du jeu final.
- 2026-05-03 INIT-0099 send endpoint: POST /api/v1/applications/{id}/send added; _build_smtp_transport_from_environment() helper; 200/404/409/422/502/503 status mapping; dry_run support; 11 tests in test_server_applications_send.py; python dev.py validate: 2184 tests OK + UI build OK + smoke OK; commit 857f0d0
- **GEL IMPLEMENTATION EVO-0050+ (re-priorisation 2026-05-02)** : EVO-0050 a EVO-0065 sont GEL IMPLEMENTATION. Aucun scaffold Godot, aucun code jeu, aucun asset import concret, aucune scene, aucun packaging tant que la chaine moteur autonome n'est pas fermee. L'ecran Campagnes presuppose envoi + relance + detection qui n'existent pas du tout dans le code. Ordre d'execution obligatoire avant de rouvrir EVO-0050 : (1) migration identite schema user_profile (first_name, last_name, email, phone, address), (2) INIT-0067 corps lettre persiste en DB, (3) EVO-0025 complet avec wire-up persistence, (4) INIT-0066 pause/resume API, (5) EVO-0026 envoi SMTP+webform, (6) EVO-0027 relance+detection. Condition de degel : EVO-0026 est DONE et au moins un envoi reel a ete trace en DB locale. Les contrats phase 10 (09a-11a, INIT-0083 a INIT-0097) sont valides et a conserver — applicables des que le moteur est autonome.
- **PHASE 12 GITHUB SKILLS (priorite 2026-05-12)** : EVO-0066 a EVO-0072 sont PRIORITAIRES avant toute reprise du moteur autonome ou de la chaine phase 10. Pas d'UI React (interface = jeu Godot). Ordre d'execution : EVO-0066 (DB) → EVO-0067 (extraction) → EVO-0068 (API) → EVO-0069 (CLI) → EVO-0070/EVO-0071 (optionnel) → EVO-0072 (LLM optionnel). Voir docs/github_skills_integration_report.md.
- **PHASE 13 ENRICHISSEMENT PROFIL (PLANNED)** : EVO-0073 a EVO-0075 couvrent trois vecteurs complementaires d'enrichissement du profil de competences. EVO-0073 (markitdown CV import) et EVO-0074 (dialogue LLM interactif) peuvent etre executes en parallele apres disponibilite du schema user_profile. EVO-0075 (recherche web diplomes/formations via Crawl4AI) peut demarrer apres EVO-0074 ou EVO-0073 pour disposer des formations declarees. Aucun de ces items ne modifie l'autorite d'execution courante (EVO-0066) ; ils sont planifies apres la cloture de la phase 12. Prerequis commun : schema user_profile (INIT-0098 DONE).
- **PHASE 14 CANDIDATURE INDUSTRIELLE MULTICANAL (ACTIVE)** : EVO-0076 a EVO-0079 transforment l'autopilot email-only en chaine de volume ordonnee et multicanal. EVO-0076 branche le webform ATS existant dans dispatcher/queue/autopilot. EVO-0077 ajoute les API directes comme canal distinct. EVO-0078 introduit une priorisation skills->offre avant entree en queue de candidature, sans filtre exclusif. Le score skills sert uniquement a classer/ordonner/prioriser les candidatures possibles ; il ne doit jamais reduire le nombre de candidatures generees, mises en queue, ou envoyees. EVO-0079 leve le goulot crawl mono-URL/source pour produire un volume d'offres compatible avec des centaines/milliers de candidatures par cycle.
- **PHASE 15 SCALING CANDIDATURE AUTONOME (ACTIVE)** : EVO-0080 a EVO-0085 couvrent les 5 gaps identifies entre l'etat courant (7 sources actives, 259 offres, 0 candidatures soumises) et la promesse produit (>=30 sources, >=500 offres, >=200 drafts, >=100 soumises). Ordre obligatoire : EVO-0081 (sources ATS) -> EVO-0082 (enrichissement entreprises) -> EVO-0083 (throughput generation) -> EVO-0084 (fiabilite autopilot Windows) -> EVO-0085 (run de preuve volume). Cibles mesurees dans EVO-0085 : 6 metriques simultanees sur runtime propre. EVO-0080 est DONE (diagnostic seul). EVO-0081 est l'item en cours.
- **PHASE 16 SOURCES AUTONOMES ORIENTEES PROFIL (ACTIVE)** : EVO-0086 a EVO-0089 implementent la couche de decouverte de sources entierement pilotee par le profil utilisateur, la couverture exhaustive de parseurs, les adaptateurs API ATS natifs (Greenhouse/Lever/Ashby) et la rotation intelligente des sources. Objectif : pour tout profil stocke en DB (target_roles, skills_required, skills_nice_to_have, onsite_zones, remote_level), toutes les sources pertinentes sont decouvertes et activees automatiquement sans liste hardcodee specifique a un utilisateur. Ordre suggere : EVO-0086 (profil -> requetes de decouverte) -> EVO-0087 (parseurs HTML prioritaires : RemoteOK, Remotive, Indeed.fr, WTTJ) -> EVO-0088 (adaptateurs JSON ATS : Greenhouse, Lever, Ashby) -> EVO-0089 (rotation last_checked_at IS NULL + yield_score + inactivation automatique + coverage-report). Ces items ne debloquent pas le gel EVO-0050+.
- **PHASE 17 GAME API FOUNDATION (ACTIVE)** : EVO-0090 a EVO-0100 preparent la couche API locale destinee a un futur client Godot top-down packagable. Objectif : exposer une surface game-facing stable au-dessus du moteur FastAPI existant, tout en garantissant que les fonctionnalites CLI significatives disposent d'une API locale/admin ou d'une exemption explicite. Ordre obligatoire : EVO-0090 (contrat bridge + inventaire), EVO-0096 (audit parite CLI -> API locale/admin), EVO-0091 (`GET /api/v1/game/state`), EVO-0092 (commandes game-facing sûres), EVO-0093 (projection WebSocket `game`), EVO-0094 (session/consentement local), EVO-0095 (harness contractuel simulant Godot). Gaps admin/local planifies apres la facade jeu : EVO-0097 (reporting/export), EVO-0098 (sources/crawl/discovery), EVO-0099 (company/profile enrichment), EVO-0100 (workflow composites/artifacts). Cette phase ne debloque pas le gel EVO-0050+ et ne cree aucun scaffold Godot.

## Gaps techniques a ne pas oublier
- **COMMERCIAL GENERICIZATION BLOCKER (2026-05-29)** : le code contient encore des hypotheses produit autour de Toulouse, France, AI/Data/Software/DevOps et d'un profil singleton. Ce n'est pas une dette cosmetique : cela bloque alpha/beta testers, comptes utilisateurs et commercialisation. Voir INIT-0125 a INIT-0130.
- **BETA MULTI-USER BLOCKER (2026-05-29)** : `user_profile` et `cv_profile` sont encore des singletons locaux; les flux beta doivent introduire comptes, sessions, workspace ownership, consent, isolation et migration safe avant partage serveur. Voir INIT-0131 a INIT-0134.
- **OBSERVABILITY/BUGFIX BLOCKER (2026-05-29)** : pour supporter des testers et des corrections Codex futures, demo.html/API/workflows doivent produire logs structures, correlation ids, telemetry consentie, bug reports et bundles diagnostics redactes. Voir INIT-0135 a INIT-0138.
- **CLOUD/COMMERCIALIZATION BLOCKER (2026-05-29)** : le passage cloud/rentabilite doit etre gate par architecture de deploiement, securite/privacy, couts unitaires, business model et preuves beta. Voir INIT-0139 a INIT-0143.
- `INIT-0070` : le depot persiste maintenant un `description_text` baseline, mais pas une architecture garantie de detail-fetch complet par offre. Si une future phase exige des descriptions exhaustives source-par-source, ouvrir un item dedie au fetch detail par annonce.
- `INIT-0066` : l'API workflow expose maintenant `POST /api/v1/workflow/pause` et `POST /api/v1/workflow/resume`. Le controle reste gracieux via `request_stop()` puis redemarrage du worker, pas une suspension instantanee au milieu d'une etape.
- `INIT-0067` : gap historique clos. `POST /api/v1/applications/{id}/followup` existe maintenant ; ne pas le redéclarer absent sans preuve de régression.
- `INIT-0067` : gap historique clos. `applications.cover_letter_body` existe ; ne pas revenir à l'ancien diagnostic sans preuve code.
- `INIT-0068` : `POST /api/v1/candidates/bulk-promote` n'applique pas encore les filtres `domain` et `promoted` cote backend. Ce point doit etre traite avant tout scope qui pretend qu'une promotion en lot respecte tous les filtres visibles de la page Sources.
- `INIT-0071` : le profil de prospection ne dispose toujours pas de sous-sections backend riches ni de sous-routes dediees (`/profile/geography`, `/profile/skills`, `/profile/process-preferences`, etc.). Ce point doit etre traite avant tout scope qui pretendra qu'un profil de prospection riche est persiste et edite section par section.
- `INIT-0072` : aucun contrat ne permet encore de pretendre qu'un iPhone execute Ollama localement ou qu'un mobile emet des commandes ecriture distantes de maniere securisee.
- `INIT-0079` a `INIT-0082` : premier rebaseline phase 10 deja integre, conserve comme historique mais supersede par le correctif `INIT-0083` a `INIT-0089`.
- `INIT-0084` : la topologie `game/`, les autoloads Godot, le bridge Python local, et le launcher honnete doivent etre verrouilles avant scaffold.
- `INIT-0085` : l'inventaire d'ecrans, la navigation, les states visibles et l'ownership scene doivent etre verrouilles avant implementation ecran.
- `INIT-0086` : les assets doivent suivre naming, slicing, atlas, animation metadata, import Godot, et pas de texte bake sauf exception.
- `INIT-0087` : la validation doit couvrir captures deterministes, golden images, resize matrix, replays, lisibilite et changements d'etat visibles.
- `INIT-0088` : art, dev, integration, validation et packaging doivent etre parallelises avec gates et placeholders honnetes.
- `INIT-0089` : les prompts executables doivent rester repo-native dans `08_prompt_catalog.md` et les items, pas dans un catalogue externe parallele.
- `INIT-0092` : le vocabulaire joueur, les noms officiels des ecrans, la microcopy, et les termes backend interdits cote UI ne sont pas encore verrouilles.
- `INIT-0093` : aucune art bible pixel-art de production ne fixe encore tile size, palette, camera, lisibilite, budget d'animation, et compatibilite inter-assets.
- `INIT-0094` : aucun contrat ecran-par-ecran ne fixe encore CTA, etats vides/loading/erreur/live, drill-down, et retour arriere.
- `INIT-0096` : la traduction systematique backend -> fiction jouable n'est pas encore fermee; sans cela, un agent peut inventer du faux gameplay decoratif.
- `INIT-0091` : les ressources coeur du jeu (couverture, pression, precision, rendement, elan, preparation, preuve, endurance) ne sont pas encore definies comme un systeme exploitable.
- `INIT-0090` : aucun vertical slice honnete n'est encore defini comme gate prioritaire demonstrant une vraie boucle joueur sur donnees reelles ou placeholders explicitement honnetes.
- `INIT-0095` : aucune validation cold-read non-gamer et aucune checklist UX emotionnelle de phase 10 ne sont pas encore instituees.
- `INIT-0097` : aucun contrat minimal de feedback audio/SFX n'est encore pose; le risque est un jeu muet ou, inversement, un surplus cosmetique non borne.
- `EVO-0029` : un probe live borne a crawle les 7 sources `seed` parser-backed et a produit 401 offres uniques locales, mais la preuve "3+ continents crawled" reste non revendiquee tant que la verification region/continent n'est pas implementee.
- **ENGINE READINESS GAP (audit 2026-05-02)** : la machine autopilot s'arrete a la generation (decouverte + qualification + CV + lettre). Elle ne sait pas envoyer, relancer, ni detecter une reponse. `EVO-0026` (envoi) et `EVO-0027` (relance + detection) sont 100% absents du code. L'ecran Campagnes du jeu Godot n'a aucune donnee reelle a afficher tant que ces items ne sont pas implémentes. Voir `docs/evolution/13_engine_reality_check_audit.md` pour la preuve code par code.
- **IDENTITE DB** : gap historique clos par INIT-0098. `user_profile` contient maintenant les champs d'identité nécessaires ; ne pas conserver l'ancien diagnostic comme état courant.
- **PERSISTENCE DE LETTRE** : gap historique clos par INIT-0067 puis EVO-0025. `applications.cover_letter_body` existe ; ce point ne doit plus apparaître comme un blocage actif.
- **PHASE 14 / CANAUX DE CANDIDATURE** : inspection 2026-05-15 confirme que `src/app/applier/dispatcher.py` ne supporte que `email` (`SUPPORTED_CHANNELS = (EMAIL_CHANNEL,)`) et marque `webform` + `api` comme deferred. `src/app/applier/queue.py` et `_run_step_auto_apply` dans `src/app/workers/continuous.py` appellent uniquement `run_email_auto_apply_queue`.
- **PHASE 14 / PRIORISATION** : inspection 2026-05-15 confirme que le scoring actuel trie surtout par titre/localisation (`src/app/scoring/scorer.py`) et que `src/app/crawlers/run_sources.py` appelle `score_job_opening(raw_title, raw_loc)` sans competences utilisateur. `query_openings_pending_letters()` trie par `relevance_score DESC`, mais il n'existe pas de priorisation explicite skills->offre avant entree en queue de candidature.
- **PHASE 14 / VOLUME CRAWL** : inspection 2026-05-15 confirme que `run_crawl_sources()` selectionne les sources eligibles puis fetch une seule `root_url` par source; la pagination reste metadata/planning (`pagination_expectation`) et non execution concrete. Les sources seed sont nombreuses, mais le crawler effectif reste borne par mono-URL/source et par les limites de cycle.

## Gel implementation phase 10 — En attente chaine moteur autonome

**Decision (re-priorisation 2026-05-02, audit moteur)** : toute implementation concrete de la chaine jeu EVO-0050 a EVO-0065 est explicitement gelee.

### Ce qui est gele
- `EVO-0050` scaffold Godot — aucun repertoire game/, aucun code GDScript
- `EVO-0051` a `EVO-0065` — idem, sans exception
- Toute implementation de scene, bridge Python-Godot, asset import concret, packaging
- En particulier `EVO-0057` Campaigns screen ne peut afficher de donnees reelles sans EVO-0026 + EVO-0027

### Prerequis ordonnés (tous bloquants)
1. **Migration schema identite** — ajouter `first_name`, `last_name`, `email`, `phone`, `address` a la table `user_profile` ; ces donnees existent uniquement dans `user_data/` JSON hors DB ; prerequis dur de EVO-0026 et de tout remplissage formulaire automatise
2. **INIT-0067 corps lettre** — persister le corps complet de lettre dans la table `applications` ; le dispatcher d'envoi a besoin du contenu reel, pas d'un chemin de fichier ; prerequis dur de EVO-0025 complet et de EVO-0026
3. **EVO-0025** DONE — generation candidature sur mesure complet (candidate_generation step, wire-up pipeline, 10 tests)
4. **INIT-0066 DONE** — API `POST /api/v1/workflow/pause` + `POST /api/v1/workflow/resume` ; controle gracieux du worker avant EVO-0026
5. **EVO-0026** — envoi automatise : SMTP adapter + webform executor + dispatcher + queue + tracker en DB
6. **EVO-0027** — relance automatique + detection reponse

### Condition de degel
L'implémentation concrète de EVO-0050 n'est dégelée que lorsqu'au moins un envoi de candidature réel a été tracé en base de données locale et que ce constat est revalidé explicitement dans ce fichier.

### Ce qui reste actif pendant le gel
- **PRIORITE ABSOLUE** : chaine moteur (migration schema identite ÔåÆ EVO-0025 ÔåÆ EVO-0026 ÔåÆ EVO-0027) — bloque tout le reste
- EVO-0042 onboarding universel (DONE)
- Tous les contrats phase 10 deja produits (09a, 09b, 09c, 10a, 10b, 10c, 11a) — valides, a conserver, NON a etendre
- Suite de contracting INIT-0086 a INIT-0097 — valide en ARRIERE-PLAN uniquement ; NON prioritaire ; aucun nouveau contrat phase 10 ne doit etre produit en session active tant que la chaine moteur n'est pas fermee

## Notes de validation
- 2026-05-29 tracker commercial beta patch prepared: INIT-0125 through INIT-0143 files added; docs/evolution/22 through 25 added; previous demo.html/API parity backlog INIT-0113 through INIT-0124 preserved from supplied patch; product code intentionally not modified. Required validation after applying: `python scripts/validate_tracking_governance.py` and `git diff --check -- tracking docs`.
- 2026-05-03 EVO-0027-D response detector + escalator close:
  - `src/app/followup/response_detector.py` added for passive IMAP polling with injectable IMAP factory: OK
  - IMAP settings loaded from `user_data/imap_settings.json`; missing/incomplete settings return no config: OK
  - In-Reply-To/References matching against `application_send_attempts.provider_message_id`: OK
  - matched responses set applications.status=`responded`, `response_detected_at`, and `response_channel=email`: OK
  - matched email is marked `\Seen`; no IMAP deletion is performed: OK
  - `src/app/followup/escalator.py` classifies interview/rejection/unknown with deterministic keywords and no stdout noise: OK
  - `tests/test_escalator.py` + `tests/test_response_detector.py`: 55 tests OK
  - `python dev.py validate`: 2173 tests OK + UI bundle build OK + smoke check OK
- 2026-05-04 INIT-0100 tracking and branch governance repair close:
  - `scripts/validate_tracking_governance.py` added (228 lines): UTF-8 check EVO-MASTER, ID collision detection, forbidden branch detection, execution authority fields presence: OK
  - `tests/test_tracking_governance.py` added: 8 tests, all passing: OK
  - `tracking/branch_governance.json` added: legacy branch collisions documented (INIT-0026, INIT-0042, INIT-0072): OK
  - `dev.py handle_validate` wired to call governance check as first step: OK
  - EVO-0006/EVO-0007/EVO-0028 alias duplicates removed; canonical full-named files preserved: OK
  - `.gitignore` extended with `*.zip` + `*.docx` to prevent future artifact commits: OK
  - artifact files (4 zip + GDD docx + GDD zip + GDD md) removed from git tracking: OK
  - EVO-MASTER.md UTF-8, unambiguous execution authority block, GEL EVO-0050+ explicit: OK
  - `python dev.py validate`: 2205 tests OK + UI bundle build OK + smoke check OK; commits 5b28726 + bcf87cf on fix/init-0100-tracking-and-branch-governance-repair

- 2026-05-03 EVO-0027-E wire followup_dispatch + response_detection into autopilot cycle:
  - `_STEP_NAMES` extended to 14 entries (followup_dispatch + response_detection before master_tracker_refresh): OK
  - `_CYCLE_STEP_NAMES` extended to 13 entries (excluding sheets_sync): OK
  - `CycleBudget.max_followup_dispatches: int | None = None` added: OK
  - `_run_step_followup_dispatch` + `_run_step_response_detection` implemented in continuous.py: OK
  - `tests/test_workflow_followup_steps.py` created: 13 tests OK
  - `tests/test_workflow_autopilot.py` + `tests/test_workflow_run_continuously.py` updated (14 patches, correct assertions): OK
  - `python dev.py validate`: 2197 tests OK + UI bundle build OK + smoke check OK
- 2026-05-03 phase 10 hardening patch bundle re-validation (tracking/docs only):
  - INIT-0090 through INIT-0097 file presence vs bundle: OK (all 8 files byte-identical to bundle)
  - INIT-0090 through INIT-0097 support table rows in EVO-MASTER.md: OK
  - execution note (INIT-0092 to INIT-0097 sequence): OK
  - EVO-0062 de-prioritization note present: OK
  - INIT-0090 through INIT-0097 gap entries in "Gaps techniques": OK
  - `git diff --check -- tracking/items`: OK (CRLF warnings only)
  - Product tests intentionally not run — tracking/docs-only patch
- 2026-05-03 EVO-0026-D dispatcher/channel close gate:
  - `src/app/applier/dispatcher.py` added as deterministic channel decision module: OK
  - dispatcher selects `email` when email preflight is ready: OK
  - dispatcher blocks with explicit issues when no supported channel is ready: OK
  - `webform` and `api` are explicitly deferred channels, not fake adapters: OK
  - bounded `auto_apply` queue now passes through dispatcher before selecting email sends: OK
  - EVO-0026 closed as email-only phase-6 implementation; no real SMTP send was launched and no webform/API/send endpoint was implemented in this slice: OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_dispatcher tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 16 tests OK
  - `.\.venv\Scripts\python.exe dev.py validate`: 2073 tests OK + UI bundle build OK
- 2026-05-03 EVO-0026-C queue/rate-limit + auto_apply:
  - `src/app/applier/queue.py` added as bounded email auto-apply queue: OK
  - ready queue requires draft status, persisted cover letter body, valid recipient preflight, and no prior successful email send: OK
  - dry-run does not send or mutate DB state: OK
  - missing SMTP transport skips explicitly without mutation: OK
  - `auto_apply` worker step added after `candidate_generation` and before `master_tracker_refresh`: OK
  - `--max-auto-applications` budget reaches workflow/autopilot step functions: OK
  - no real SMTP send, no dispatcher multi-canal, no webform/api adapter, no send endpoint in this slice: OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue -v`: 5 tests OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 14 tests OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot tests.test_workflow_run_continuously -v`: 74 tests OK
  - `.\.venv\Scripts\python.exe dev.py validate`: 2071 tests OK + UI bundle build OK
- 2026-05-03 EVO-0026-B email sender borne:
  - `application_send_attempts` added for DB send tracking: OK
  - `send_email_application()` uses injected transport and records sent/failed outcomes: OK
  - successful send updates `applications.status`, `applied_at`, and `contact_used`: OK
  - idempotence guard skips a second email send after a successful email attempt: OK
  - blocked preflight does not call transport or write a send attempt: OK
  - no queue, no rate-limit, no autopilot integration, no webform/api adapter in this slice: OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 9 tests OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger.TestSchemaBootstrap -v`: 12 tests OK
  - `.\.venv\Scripts\python.exe dev.py validate`: 2064 tests OK + UI bundle build OK
- 2026-05-03 EVO-0026-A email preflight:
  - `src/app/applier/adapters/email.py` added as read-only email-channel preflight contract: OK
  - ready draft requires draft application, persisted cover letter, sender email, and recipient email: OK
  - recipient selection order documented in code and tests: contact_used email, application target email, company spontaneous email: OK
  - no SMTP, no network send, no DB mutation, no autopilot integration in this slice: OK
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 5 tests OK
  - `.\.venv\Scripts\python.exe dev.py validate`: 2060 tests OK + UI bundle build OK
- 2026-05-02 INIT-0066 pause/resume API:
  - `POST /api/v1/workflow/pause` route added on existing workflow controller: OK
  - `POST /api/v1/workflow/resume` route added using existing worker restart path: OK
  - targeted `tests/test_server_workflow.py` coverage added for pause, resume, already-requested, missing-worker, and running-worker cases: OK
  - `python -m unittest tests.test_server_workflow -v`: 22 tests OK
  - `.\.venv\Scripts\python.exe dev.py validate`: 2055 tests OK + UI bundle build OK
- 2026-05-02 INIT-0084-A topology/ownership contract:
  - `docs/evolution/09a_phase10_topology_and_ownership_contract.md` present: OK
  - all 6 autoload responsibilities and invariants defined: OK
  - layer ownership map and boundary anti-patterns recorded: OK
  - vertical slice scope (QG/Quetes/Forge/Campagnes/Journal) explicit; agent_base locked out: OK
  - INIT-0090 through INIT-0097 constraints respected in contract: OK
  - EVO-MASTER prochain prompt updated to INIT-0084-B: OK
  - product tests intentionally not run for contract-only documentation slice
- 2026-05-02 phase 10 hardening tracking/docs validation:
  - expected tracking item file presence: OK
  - INIT-0090 through INIT-0097 heading and metadata coherence: OK
  - EVO-MASTER active item, next prompt, support item references, execution notes, technical gaps, and EVO-0062 de-prioritization: OK
  - `git diff --check -- tracking/items`: OK, CRLF warnings only
  - Product tests were intentionally not run because this patch only changes tracking items.
- 2026-05-02 corrective phase 10 tracking/docs validation:
  - expected file presence: OK
  - item structure headings: OK
  - stale phase 10 tracker references: OK
  - cross-reference coherence across roadmap, execution system, prompt catalog, master tracker, and session memory: OK
  - `git diff --check -- docs/evolution tracking/items memories/session`: OK, CRLF warnings only
  - Product tests were intentionally not run because this patch only changes tracking, docs, and session memory.
- 2026-05-02 INIT-0086-A asset families and naming (documentary validation):
  - `docs/evolution/11a_phase10_asset_families_and_naming_contract.md` present: OK
  - 9 canonical families declared and mapped to game/assets/ sub-directories: OK
  - game/assets/ topology consistent with 09a locked topology: OK
  - filename patterns cover all 9 families with field definitions and examples: OK
  - text-in-texture policy and 8 locked facts present: OK
  - Tier 2 deferral and agent_base lock stated and cross-referenced to INIT-0090 and EVO-MASTER: OK
  - downstream handoff notes to INIT-0086-B, INIT-0086-C, INIT-0093, EVO-0063 explicit: OK
  - EVO-MASTER next prompt updated to INIT-0086-B: OK
  - product tests intentionally not run for contract-only documentation slice
- Les faux echecs observes hors `.venv` n'expliquaient pas la CI.
- Un vrai echec Linux CI a ete diagnostique sur `tests/test_letter_pdf.py` via fallback `Helvetica`.
- Correctif applique, valide localement et confirme par GitHub Actions run `#97`.
- Validation de reference : `.\.venv\Scripts\python.exe dev.py validate`
- 2026-05-02 micro-passe coherence finale (tracking doc only) :
  - INIT-0098 cree : item atomique migration schema identite user_profile (schema.sql + profile.py + bootstrap) : OK
  - EVO-MASTER.md Item en cours : INIT-0098 par ID : OK
  - EVO-MASTER.md Prochain prompt executable : INIT-0098 par ID : OK
  - EVO-0025 prerequis : src/app/applier/ absent deplace hors prerequis vers note contexte : OK
  - git diff --check -- tracking/items : OK (CRLF only)
  - tests non lances (patch tracking uniquement, aucun code produit modifie)

- 2026-05-02 patch coherence re-priorisation (tracking docs only) :
  - Item en cours : redirige de INIT-0086 vers migration schema identite / EVO-0025 (PRIORITE MOTEUR) : OK
  - Prochain prompt executable : redirige vers migration schema identite user_profile : OK
  - INIT-0086 deplace en arriere-plan explicite dans Etat courant et section gel : OK
  - Gel section : PRIORITE ABSOLUE moteur promue au-dessus des contrats phase 10 : OK
  - EVO-0025 tracking file : section prerequis bloquants ajoutee (schema identite + corps lettre) : OK
  - EVO-0027 tracking file : section prerequis bloquants ajoutee (EVO-0026 DONE + followup API + email reception) : OK
  - docs/evolution/09 : note CADRAGE CONSERVE / IMPLEMENTATION GELEE ajoutee : OK
  - git diff --check -- tracking/items docs/evolution : OK (CRLF only)
  - tests non lances (patch doc+tracking uniquement, pas de code modifie)

- 2026-05-02 re-priorisation moteur autonome (tracking patch) :
  - Etat courant : deux lignes GEL IMPLEMENTATION ajoutees : OK
  - Documents de conception : doc 13 reference : OK
  - Notes d'ordre d'execution : sequencing note remplacee par GEL IMPLEMENTATION explicite : OK
  - Gaps techniques : ENGINE READINESS / IDENTITE / LETTRE deja presents (session precedente) : OK
  - Nouvelle section "Gel implementation phase 10" avec prerequis ordonnes et condition de degel : OK
  - EVO-0026 tracking file : 3 prerequis bloquants documentes (schema identite, corps lettre, EVO-0025) : OK
  - git diff --check -- tracking/items docs/evolution : OK (CRLF only)
  - tests non lances (patch doc+tracking uniquement, pas de code modifie)

- 2026-05-02 audit engine reality check :
  - `docs/evolution/13_engine_reality_check_audit.md` produit par inspection code directe
  - grep smtplib/smtp/sendmail dans src/app/**/*.py : 0 match confirme
  - src/app/applier/ : inexistant confirme
  - src/app/followup/ : inexistant confirme
  - plan.py explicitement nomme non-submitting, mapper.py couvre_letter_body_not_persisted confirme
  - user_profile schema : sans identite (first_name/email/phone/etc.) confirme
  - autopilot CycleBudget : dernier param reel = max_motivation_letters confirme
  - EVO-MASTER gaps techniques, notes d'ordre d'execution : patches minimaux appliques
  - tests non lances (patch doc+tracking uniquement, pas de code modifie)

- EVO-0025-A DONE (commit 68c64b9) :
  - src/app/applier/__init__.py cree (package marker)
  - src/app/applier/letter_engine.py cree : build_user_context_from_db, _fetch_opening_data, _fetch_company_data, _upsert_application_letter, generate_and_persist_letter
  - tests/test_applier_letter_engine.py cree : 11 tests unitaires, mock app.llm.ollama_client.generate
  - python dev.py validate : 2041 tests OK (893s) — suite complete verte
  - push origin feature/init-0042-universal-onboarding : OK

- EVO-0025-B DONE (2026-05-03) :
  - letter_engine.query_openings_pending_letters : SQL relevance_score > 0 sans lettre existante, limit support
  - continuous._run_step_candidate_generation : step DB-backed avec dry_run, budget, reporter, error counting
  - "motivation_letters" -> "candidate_generation" dans _STEP_NAMES + _CYCLE_STEP_NAMES
  - Legacy _run_step_motivation_letters conserve non appele (reference)
  - tests/test_applier_candidate_generation_step.py cree : 10 tests (dry_run, budget limit, partials errors, happy path)
  - test_workflow_run_continuously.py + test_workflow_autopilot.py mis a jour (tous les patches + step_order)
  - python dev.py validate : 2050 tests OK (840s) — suite complete verte

## Items

| ID | Titre | Phase | Status | Branche | Commits |
|----|-------|-------|--------|---------|---------|
| EVO-0001 | FastAPI skeleton + commande serve | 0 | DONE | feature/evo-0001-fastapi-skeleton | 6a4edaf |
| EVO-0002 | Event Bus interne | 0 | DONE | feature/evo-0002-event-bus | d96ebea |
| EVO-0003 | API Companies (read) | 1 | DONE | feature/evo-0003-api-companies-read | 3f4aa31 |
| EVO-0004 | API Openings (read) | 1 | DONE | feature/evo-0004-api-openings-read | 40738e3 |
| EVO-0005 | API Applications (read) | 1 | DONE | feature/evo-0005-api-applications-read | db80068 |
| EVO-0006 | API Sources + Candidates (read) | 1 | DONE | feature/evo-0006-api-sources-candidates-read | c89d952 |
| EVO-0007 | API Dashboard + Analytics (read) | 1 | DONE | feature/evo-0007-api-dashboard-analytics-read | 25eaf92 |
| EVO-0008 | API Workflow (read) | 1 | DONE | feature/evo-0008-api-workflow-read | 4e1238b |
| EVO-0009 | API mutations Companies | 2 | DONE | feature/evo-0009-api-companies-mutations | 9281879 |
| EVO-0010 | API mutations Applications | 2 | DONE | feature/evo-0010-api-applications-mutations | e7319ac |
| EVO-0011 | API mutations Sources + Candidates | 2 | DONE | feature/evo-0011-api-sources-candidates-mutations | 0a2c798 |
| EVO-0012 | API Workflow control | 2 | DONE | feature/evo-0012-workflow-control | 3491937 |
| EVO-0013 | WebSocket endpoint | 2 | DONE | feature/evo-0013-websocket-endpoint | e69b04a |
| EVO-0014 | React project setup | 3 | DONE | feature/evo-0014-react-setup | 7f22c38 |
| EVO-0015 | Dashboard page | 3 | DONE | feature/evo-0015-dashboard-page | 128ea4c |
| EVO-0016 | Machine page (pipeline 12 etapes) | 3 | DONE | feature/evo-0016-machine-page | ad7b52c |
| EVO-0017 | Companies page | 4 | DONE | feature/evo-0017-companies-page | 2c84fa4 |
| EVO-0018 | Openings page | 4 | DONE | feature/evo-0018-openings-page | 5b05f9f |
| EVO-0019 | Applications page (vue operationnelle) | 4 | DONE | feature/evo-0019-applications-page | cec9442 |
| EVO-0020 | Sources page | 4 | DONE | feature/evo-0020-sources-page | b763022 |
| EVO-0021 | Analytics page | 5 | DONE | feature/evo-0021-analytics-page | f33f020, 87c6af7 |
| EVO-0022 | Dark mode + responsive + PWA | 5 | DONE | feature/evo-0022-dark-mode-responsive | 8f8abe6 |
| EVO-0023 | Settings page | 5 | DONE | feature/evo-0023-settings-page | 9994351, 0e52fd0 |
| EVO-0024 | Profil utilisateur + qualification auto | 6 | DONE | feature/evo-0024-profile-qualification | 99077a2, 2e04940, 8850326 |
| EVO-0025 | Generation de candidatures sur mesure | 6 | DONE | feature/init-0042-universal-onboarding | slices A+B done |
| EVO-0026 | Envoi automatise de candidatures | 6 | DONE | feature/init-0042-universal-onboarding | slices A+B+C+D |
| EVO-0027 | Relance automatique + detection reponse | 6 | DONE | feature/init-0042-universal-onboarding | slices A+B+C+D |
| EVO-0028 | Page UI Profil de prospection | 6 | DONE | feature/evo-0028-prospecting-profile-page | ee2bc0e |
| EVO-0029 | Couverture sources mondiale | 6 | DONE | feature/evo-0029-worldwide-source-coverage | 57fe732, a85c707, 5f2d3ee, 3937072, 7ac1d49 |
| EVO-0030 | Profil CV et construction guidee | 7 | DONE | feature/evo-0030-cv-profile-guided-construction | 82ac6b4, 56f3df8 |
| EVO-0031 | Generation CV par offre | 7 | DONE | feature/evo-0031-cv-generation-per-opening | c52142f, 4789e89, d6ab599, 7b8defa |
| EVO-0032 | Rendu PDF professionnel | 7 | DONE | feature/evo-0032-pdf-rendering | 46981ab, 82a3657 |
| EVO-0033 | Page UI CV Builder | 7 | DONE | feature/evo-0033-cv-builder-page | 704b721, 3191b4b, c834c30 |
| EVO-0034 | Moteur de simulation d'entretien | 8 | DONE | feature/evo-0034-interview-simulation | 85b30c9, 5df8d42, aaac70b |
| EVO-0035 | Recherche entreprise et techniques | 8 | DONE | feature/evo-0035-company-research-techniques | 4436ab7, 6e19104, 5dff1aa, a1260c0, 3a7332d, 72051da, 0914c07 |
| EVO-0036 | Page UI Coaching entretien | 8 | DONE | feature/evo-0036-interview-coaching-page | 99307c1, b0143a6, 6c44f54, 79d9e29, a53eb21, eeae471, e381279 |
| EVO-0037 | Apprentissage par retour d'experience | 9 | DONE | feature/evo-0037-feedback-learning | da199e4, d4b8cb7, 1a00723, e186d0f |
| EVO-0038 | Remplisseur de formulaires adaptatif | 9 | DONE | feature/evo-0038-adaptive-form-filler | 0e2b97f, 75e5eb5, 9373c15, bc56900, ad8fb53, 0ccddf7, 12967ae |
| EVO-0039 | Adaptation automatique nouvelles plateformes | 9 | DONE | feature/evo-0039-platform-adaptation | dd4ab70, b7fa47b, 0a076f6, 441d93b, 7bbf088, a1ca691, 67858cb, 4cb7b55 |
| EVO-0040 | Application Android native | 10 | DONE | feature/evo-0040-android-native | add3d23, bf93359, f1b7fd4, fcf2de8, 8987326, 0fd7eec, 2a836cc |
| EVO-0041 | Application iPhone native | 10 | DONE | feature/evo-0041-iphone-native + feature/init-0042-universal-onboarding | c00411d, d6603fb, 2806275, 11d442d, 7f5e2d9 |
| EVO-0042 | Onboarding universel | 10 | DONE | feature/init-0042-universal-onboarding | 6db67c8 |
| EVO-0043 | Architecture multi-utilisateur | 10 | PLANNED | - | - |
| EVO-0046 | Desktop game shell and local host launcher bridge | 10 | PLANNED | - | - |
| EVO-0047 | Host-side model center as game-adjacent surface | 10 | PLANNED | - | - |
| EVO-0048 | Mobile companion control surfaces | 10 | PLANNED | - | - |
| EVO-0049 | Device pairing and remote command security | 10 | PLANNED | - | - |
| EVO-0050 | Godot project scaffold, backend bridge, and honest local launcher | 10 | PLANNED | - | - |
| EVO-0051 | Godot UI shell design system and core runtime widgets | 10 | PLANNED | - | - |
| EVO-0052 | Session state, navigation, and scene orchestration | 10 | PLANNED | - | - |
| EVO-0053 | QG scene and main command loop | 10 | PLANNED | - | - |
| EVO-0054 | World map and scanner scene | 10 | PLANNED | - | - |
| EVO-0055 | Quests, opportunities, and company intelligence scenes | 10 | PLANNED | - | - |
| EVO-0056 | Forge scene and document build views | 10 | PLANNED | - | - |
| EVO-0057 | Campaigns scene and orchestration views | 10 | PLANNED | - | - |
| EVO-0058 | Journal, notifications, and live ops scene | 10 | PLANNED | - | - |
| EVO-0059 | Interview arena, drills, and boss feedback | 10 | PLANNED | - | - |
| EVO-0060 | Laboratory, doctrines, and autonomy rules | 10 | PLANNED | - | - |
| EVO-0061 | Profile build and onboarding bridge | 10 | PLANNED | - | - |
| EVO-0062 | Agent base and room simulation | 10 | PLANNED | - | - |
| EVO-0063 | Asset import, runtime binding, and scene composition | 10 | PLANNED | - | - |
| EVO-0064 | Visual gameplay automation and human-visible regression testing | 10 | PLANNED | - | - |
| EVO-0065 | Desktop packaging, launcher, and distribution path | 10 | PLANNED | - | - |
| EVO-0044 | Modele freemium | 11 | PLANNED | - | - |
| EVO-0045 | Quotas et metriques usage | 11 | PLANNED | - | - |
| EVO-0076 | Webform ATS dans autopilot | 14 | DONE | feature/evo-0076-webform-ats-autopilot | 2217c4b |
| EVO-0077 | API directes de candidature | 14 | DONE | feature/evo-0077-direct-application-apis | 09e8804 |
| EVO-0078 | Priorisation skills vers offres | 14 | DONE | feature/evo-0078-skills-offer-prioritization | 9dfdef9 |
| EVO-0079 | Crawl volume industriel | 14 | DONE | feature/evo-0079-industrial-crawl-volume | 6877601, 3b7b4a8 |
| EVO-0090 | Game API bridge contract | 17 | DONE | dev | fe48eeb, cd91e96, 23f4e1d, 4f75b49 |
| EVO-0091 | Game state snapshot API | 17 | DONE | dev | commit 7454cbc, 2026-05-19 |
| EVO-0092 | Game command API | 17 | DONE | dev | commit 34139ee |
| EVO-0093 | Game WebSocket events | 17 | DONE | dev | 6971616 |
| EVO-0094 | Game session and consent API | 17 | DONE | dev | a1c4cd2 |
| EVO-0095 | Game bridge contract harness | 17 | DONE | dev | cdcc290 |
| EVO-0096 | Local API and CLI parity audit | 17 | DONE | dev | fafee00 |
| EVO-0097 | Local reporting and export API parity | 17 | DONE | dev | 8a95606 |
| EVO-0098 | Local sources, crawl, and discovery API parity | 17 | DONE | dev | 974ce9f |
| EVO-0099 | Local company and profile enrichment API parity | 17 | DONE | dev | 30e90d5 |
| EVO-0100 | Local workflow composite and artifact API parity | 17 | DONE | dev | bd87339 |

## Support items

| ID | Titre | Phase | Status | Branche | Commits |
|----|-------|-------|--------|---------|---------|
| INIT-0066 | Evolution gap tracking + workflow pause/resume API | support | DONE | feature/init-0042-universal-onboarding | current patch |
| INIT-0067 | Application gap tracking | support | DONE | feature/init-0067-application-gap-tracking | - |
| INIT-0068 | Candidate bulk-promote filter gap | support | DONE | feature/evo-0021-analytics-page | - |
| INIT-0069 | UI bundle splitting | support | DONE | fix/init-0069-ui-bundle-splitting | ce7e848 |
| INIT-0070 | Opening description persistence baseline | support | DONE | feature/init-0070-opening-description-persistence | 9634836, 0fae5dc |
| INIT-0071 | Prospecting profile rich API gap | support | DONE | feature/init-0071-prospecting-profile-api-gap | 6057376 |
| INIT-0072 | Desktop/mobile/models planning baseline | support | DONE | feature/init-0072-desktop-mobile-model-planning | 3700a99 |
| INIT-0073 | Desktop serve shortcut + phase-10 detailed trackers | support | DONE | feature/init-0073-desktop-launch-and-planning-items | - |
| INIT-0074 | UI asset MIME fix for local desktop host | support | DONE | fix/init-0074-ui-asset-mime | - |
| INIT-0079 | Phase-10 Godot stack + VS Code workflow rebaseline | support | SUPERSEDED | - | superseded by INIT-0083 |
| INIT-0080 | Resolution, resizing, pixel scaling, and asset contract | support | SUPERSEDED | - | superseded by INIT-0086 |
| INIT-0081 | Visual/gameplay validation contract for phase 10 | support | SUPERSEDED | - | superseded by INIT-0087 |
| INIT-0082 | Repo-native asset prompt integration for phase 10 | support | SUPERSEDED | - | superseded by INIT-0089 |
| INIT-0083 | Phase 10 corrective expansion and supersession map | support | DONE | feature/init-0042-universal-onboarding | current corrective commit |
| INIT-0084 | Godot topology and Python backend bridge contract | support | DONE | feature/init-0042-universal-onboarding | - |
| INIT-0085 | Screen inventory, navigation graph, and state map | support | DONE | feature/init-0042-universal-onboarding | - |
| INIT-0086 | Asset pipeline, import, slicing, atlas, and animation contract | support | DONE | feature/init-0042-universal-onboarding | - |
| INIT-0087 | Visual and gameplay validation harness contract | support | PLANNED | - | - |
| INIT-0088 | Parallel execution plan for art, dev, integration, and tests | support | PLANNED | - | - |
| INIT-0089 | Prompt catalog repair for the phase 10 game track | support | PLANNED | - | - |
| INIT-0090 | Honest vertical slice gate for the phase 10 game loop | support | PLANNED | - | - |
| INIT-0091 | Core gameplay resources system contract | support | PLANNED | - | - |
| INIT-0092 | Product lexicon, microcopy, and forbidden jargon contract | support | PLANNED | - | - |
| INIT-0093 | Pixel-art production bible and animation budget contract | support | PLANNED | - | - |
| INIT-0094 | Screen-by-screen interaction contract and states matrix | support | PLANNED | - | - |
| INIT-0095 | Cold-read non-gamer validation and emotional UX safety contract | support | PLANNED | - | - |
| INIT-0096 | Backend-to-fiction gameplay mapping contract | support | PLANNED | - | - |
| INIT-0097 | Minimal audio/SFX and feedback contract for phase 10 | support | PLANNED | - | - |
| INIT-0098 | Migration schema identite user_profile (first_name, last_name, email, phone, address) | moteur | DONE | feature/init-0042-universal-onboarding | current patch |
| INIT-0099 | POST /api/v1/applications/:id/send endpoint + SMTP transport helper | moteur | DONE | feature/init-0042-universal-onboarding | 857f0d0 |
| INIT-0100 | Tracking and branch governance repair (validate_tracking_governance.py + branch_governance.json) | gouvernance | DONE | fix/init-0100-tracking-and-branch-governance-repair | 5b28726, bcf87cf |
| INIT-0101 | Command reference documentation | support | DONE | feature/init-0101-command-reference-documentation | cfe41f8 |
| INIT-0102 | RPG Maker MZ skill map and execution rules | support / RPG Maker MZ agentic command-center track | DONE / CORRECTED | dev | b10fb7d, e637dcb |
| INIT-0103 | RPG Maker MZ product interface blueprint | support / RPG Maker MZ agentic command-center track | DONE | dev | 79d6ec2, e637dcb, 98cf157 |
| INIT-0104 | Command-center map scenes and room layout contract | support / RPG Maker MZ agentic command-center track | DONE | dev | e637dcb, 241c1f7 |
| INIT-0105 | Agent characters, NPCs, and dialogue contract | support / RPG Maker MZ agentic command-center track | DONE | dev | e637dcb, fb42585 |
| INIT-0106 | Campaign/batch HUD, menus, overlays, and notifications contract | support / RPG Maker MZ agentic command-center track | DONE | dev | e637dcb, 3b98765 |
| INIT-0107 | API/workflow to RPG Maker data/event/switch contract | support / RPG Maker MZ agentic command-center track | CORRECTED CONSTRAINT | dev | e637dcb |
| INIT-0108 | Command-center assets, spritesheets, tilesets, animation, and collision contract | support / RPG Maker MZ agentic command-center track | CORRECTED CONSTRAINT | dev | e637dcb |
| INIT-0109 | Playable vertical slice RPG Maker MZ agentic command center | support / RPG Maker MZ agentic command-center track | PLANNED | dev | e637dcb |
| INIT-0110 | Volume, batch, exception and human-visible validation contract | support / RPG Maker MZ agentic command-center track | PLANNED | dev | e637dcb |
| INIT-0111 | RPG Maker MZ to final engine cutover decision after agentic prototype | support / RPG Maker MZ agentic command-center track | PLANNED | dev | e637dcb |
| INIT-0112 | Sendability target coverage for industrial campaigns | autonomous application engine / industrial campaign reliability | ULTRA-PRIORITY | dev | pending |
| INIT-0113 | Demo runtime origin and API client hardening | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0114 | Demo CV import, profile, onboarding and settings parity | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0115 | Demo workflow command-center parity | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0116 | Demo real CV, letter, application and artifact wiring | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0117 | Demo send dry-run, follow-up and consent UX | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0118 | Demo openings and applications drill-down, filters and pagination | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0119 | Demo companies and intelligence surface | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0120 | Demo sources, candidates and discovery console | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0121 | Demo forms, GitHub skills, reporting, exports and Sheets surfaces | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0122 | Demo WebSocket channels and live event contract | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0123 | Demo game facade alignment for agentic command center | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0124 | Demo interview and learning interactive surfaces | support / demo HTML API parity backlog | PLANNED | dev | pending |
| INIT-0125 | Product genericization audit and commercial-readiness authority pivot | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0126 | Generic target profile domain, schema and compatibility default | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0127 | Profile-driven scoring with no hardcoded Toulouse or AI/Data assumptions | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0128 | Profile-driven company intelligence and evidence harvesting | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0129 | Profile-driven source packs and discovery seeds | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0130 | Generic reporting, exports and tracker columns | commercial beta readiness / generic product foundation | DONE | dev | 2026-05-31 |
| INIT-0131 | Secure user accounts, authentication and session foundation | beta tester access / secure multi-user foundation | DONE | dev | 2026-05-31 |
| INIT-0132 | Tenant data isolation and per-user workspaces | beta tester access / secure multi-user foundation | DONE | dev | 2026-05-31 |
| INIT-0133 | Beta onboarding, profile wizard and consent gates | beta tester access / secure multi-user foundation | DONE | dev | 2026-05-31 |
| INIT-0134 | demo.html authenticated beta mode and full API coverage alignment | demo HTML UX and beta tester surface | DONE | dev | 2026-05-31 |
| INIT-0135 | Structured logs, correlation IDs and privacy redaction | observability / beta diagnostics | DONE | dev | 2026-05-31 |
| INIT-0136 | Privacy-aware telemetry and product analytics | observability / beta diagnostics | DONE | dev | 2026-05-31 |
| INIT-0137 | Codex-ready bug reporting, diagnostics and replay bundles | observability / beta diagnostics | DONE | dev | 2026-05-31 |
| INIT-0138 | Operator/admin console for the alpha-beta server machine | observability / beta operations | DONE | dev | 2026-05-31 |
| INIT-0139 | Dedicated inference/server topology with neural accelerator awareness | deployment topology / beta operations | DONE | dev | 2026-05-31 |
| INIT-0140 | Cloud commercialization architecture and deployment plan | commercialization / industrialization | DONE | dev | 2026-05-31 |
| INIT-0141 | Business model, pricing, unit economics and profitability gates | commercialization / industrialization | DONE | dev | 2026-05-31 |
| INIT-0142 | Security, privacy, GDPR and abuse-readiness baseline | commercialization / safety and compliance baseline | DONE | dev | 2026-05-31 |
| INIT-0143 | Beta launch readiness, feedback loop and quality gates | beta launch / quality gates | DONE | dev | 2026-05-31 |
| INIT-0144 | LLM-powered interview simulation and coaching (Ollama local) | interview preparation / commercial quality | DONE | dev | 2026-05-31 |
| INIT-0145 | Elite cover letter and CV prompt rewrite | commercial quality / candidature excellence | DONE | dev | pending |
| INIT-0146 | CV generation LLM-driven per opening | commercial quality / candidature excellence | PLANNED | dev | pending |
| INIT-0147 | Mass application pipeline — 100+ candidatures en une session | commercial quality / mass automation | PLANNED | dev | pending |
| INIT-0148 | Demo.html API mapping complet + fix crawl asynchrone | demo UX / intégration API | DONE | dev | pending |
| INIT-0149 | demo.html : mapping complet de l'API | commercial readiness / interface utilisable | IN PROGRESS | dev | pending |
| INIT-0150 | CLI/API commercial agent corrective audit and execution pivot | commercial agent corrective hardening / execution authority | DONE BY TRACKING PATCH | dev | pending |
| INIT-0151 | P0 API auth registration, current-user dependency and route protection | commercial agent hardening / API security foundation | DONE | dev | pending |
| INIT-0152 | P0 tenant isolation completion and singleton profile elimination | commercial agent hardening / tenant data isolation | ULTRA-PRIORITY | dev | pending |
| INIT-0153 | P0 live automation safety gates, consent, quotas and audit logs | commercial agent hardening / safe automation | ULTRA-PRIORITY | dev | pending |
| INIT-0154 | Profile-required generic behavior with no hidden Toulouse/AI/Data fallback | commercial agent hardening / generic job-search behavior | HIGH-PRIORITY | dev | done |
| INIT-0155 | Product CLI separation for user, admin and dev/operator commands | commercial agent hardening / CLI productization | HIGH-PRIORITY | dev | pending |
| INIT-0156 | API product contract, jobs, pagination, errors and idempotency | commercial agent hardening / API contract | HIGH-PRIORITY | dev | pending |
| INIT-0157 | Multi-user persistent workflow runner and queue semantics | commercial agent hardening / runtime reliability | HIGH-PRIORITY | dev | pending |
| INIT-0158 | Secrets, token storage, packaging hygiene and artifact redaction | commercial agent hardening / secrets and distribution hygiene | HIGH-PRIORITY | dev | pending |
| INIT-0159 | Commercial regression matrix for arbitrary job seekers and abuse boundaries | commercial agent hardening / regression quality gate | HIGH-PRIORITY | dev | pending |
| INIT-0160 | Commercial readiness gate for CLI/API AI job-search agent | commercial agent hardening / release gate | PLANNED | dev | pending |
