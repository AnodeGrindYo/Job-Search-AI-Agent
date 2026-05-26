# INIT-0112 - Sendability target coverage for industrial campaigns

## Metadata

- Status: ULTRA-PRIORITY
- Phase: autonomous application engine / industrial campaign reliability
- Branch: dev
- Depends on: EVO-0025, EVO-0026, EVO-0076, EVO-0077, EVO-0083, INIT-0099
- Commits: pending
- Related proof run:
  - `var/proof-packs/serge-molina-industrial-run/12_auto_apply_preflight_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/19_sendability_blocker_audit.json`
  - `var/proof-packs/serge-molina-industrial-run/20_opening_only_not_application_audit.json`
  - `var/proof-packs/serge-molina-industrial-run/21_generated_artifacts_export_index.json`
  - `var/proof-packs/serge-molina-industrial-run/22_sendability_audit_before_prepare.json`
  - `var/proof-packs/serge-molina-industrial-run/27_prepare_sendability_targets_full.json`
  - `var/proof-packs/serge-molina-industrial-run/29_sendability_audit_after_reset_strict.json`
  - `var/proof-packs/serge-molina-industrial-run/32_prepare_sendability_targets_full_stricter_external_links.json`
  - `var/proof-packs/serge-molina-industrial-run/33_sendability_audit_after_stricter_external_links.json`
  - `var/proof-packs/serge-molina-industrial-run/34_convert_qualified_openings_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/36_prepare_sendability_targets_limit60_auto_fetcher_account_required.json`
  - `var/proof-packs/serge-molina-industrial-run/37_sendability_audit_after_account_required_probe.json`
  - `var/proof-packs/serge-molina-industrial-run/38_prepare_sendability_targets_limit60_external_careers_ranked.json`
  - `var/proof-packs/serge-molina-industrial-run/40_prepare_sendability_targets_full_auto_external_careers_ranked.json`
  - `var/proof-packs/serge-molina-industrial-run/41_sendability_audit_after_full_auto_external_careers_ranked.json`
  - `var/proof-packs/serge-molina-industrial-run/42_harvest_direct_company_links_full_auto.json`
  - `var/proof-packs/serge-molina-industrial-run/44_cleanup_previous_direct_link_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/45_harvest_direct_company_links_full_auto_strict.json`
  - `var/proof-packs/serge-molina-industrial-run/46_prepare_sendability_targets_after_strict_direct_link_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/47_sendability_audit_after_strict_direct_link_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/48_prepare_sendability_targets_after_ats_mapping_uplift.json`
  - `var/proof-packs/serge-molina-industrial-run/49_sendability_audit_after_ats_mapping_uplift.json`
  - `var/proof-packs/serge-molina-industrial-run/50_blocked_webform_targets_after_ats_mapping_uplift.json`
  - `var/proof-packs/serge-molina-industrial-run/51_prepare_sendability_targets_after_message_name_skill_mapping.json`
  - `var/proof-packs/serge-molina-industrial-run/52_sendability_audit_after_message_name_skill_mapping.json`
  - `var/proof-packs/serge-molina-industrial-run/53_blocked_webform_targets_after_message_name_skill_mapping.json`
  - `var/proof-packs/serge-molina-industrial-run/54_prepare_sendability_targets_after_message_name_pattern_fix.json`
  - `var/proof-packs/serge-molina-industrial-run/55_sendability_audit_after_message_name_pattern_fix.json`
  - `var/proof-packs/serge-molina-industrial-run/56_blocked_webform_targets_after_message_name_pattern_fix.json`
  - `var/proof-packs/serge-molina-industrial-run/57_harvest_direct_company_links_multi_aggregator_auto.json`
  - `var/proof-packs/serge-molina-industrial-run/58_cleanup_multi_aggregator_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/59_harvest_direct_company_links_multi_aggregator_strict_auto.json`
  - `var/proof-packs/serge-molina-industrial-run/60_prepare_sendability_targets_after_multi_aggregator_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/61_sendability_audit_after_multi_aggregator_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/62_blocked_webform_targets_after_multi_aggregator_harvest.json`
  - `var/proof-packs/serge-molina-industrial-run/63_recover_apply_urls_from_source_candidates_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/64_recover_apply_urls_from_source_candidates_strict_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/65_recover_apply_urls_from_source_candidates_stricter_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/66_recover_apply_urls_from_source_candidates_stricter.json`
  - `var/proof-packs/serge-molina-industrial-run/67a_sendability_audit_after_source_candidate_recovery_timeout.json`
  - `var/proof-packs/serge-molina-industrial-run/67_prepare_sendability_targets_after_source_candidate_recovery_limit70.json`
  - `var/proof-packs/serge-molina-industrial-run/68_sendability_audit_after_source_candidate_recovery_limit70.json`
  - `var/proof-packs/serge-molina-industrial-run/69_prepare_sendability_targets_after_source_candidate_recovery_full_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/70_sendability_audit_after_source_candidate_recovery_full_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/71_acquire_company_apply_evidence_dry_run_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/72_acquire_company_apply_evidence_strict_endpoint_dry_run_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/73_acquire_official_domains_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/74_acquire_official_domains_strict_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/75_acquire_official_domains_strict.json`
  - `var/proof-packs/serge-molina-industrial-run/76_acquire_company_apply_evidence_after_official_domains_dry_run_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/77_sendability_audit_after_official_domain_acquisition.json`
  - `var/proof-packs/serge-molina-industrial-run/78_acquire_company_apply_evidence_after_official_domains_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/79_sendability_audit_after_company_apply_evidence_persist.json`
  - `var/proof-packs/serge-molina-industrial-run/80_prepare_sendability_targets_after_existing_target_analysis_urllib.json`
  - `var/proof-packs/serge-molina-industrial-run/81_sendability_audit_after_existing_target_analysis.json`
  - `var/proof-packs/serge-molina-industrial-run/82_browser_agent_proof_app55.json`
  - `var/proof-packs/serge-molina-industrial-run/82_browser_agent_proof_app55/`
  - `var/proof-packs/serge-molina-industrial-run/83_browser_agent_batch.json`
  - `var/proof-packs/serge-molina-industrial-run/83_browser_agent_batch/`
  - `var/proof-packs/serge-molina-industrial-run/84_browser_agent_field_interaction_batch.json`
  - `var/proof-packs/serge-molina-industrial-run/84_browser_agent_field_interaction_batch/`
  - `var/proof-packs/serge-molina-industrial-run/85_prepare_browser_proof_targets_dry_run.json`
  - `var/proof-packs/serge-molina-industrial-run/86_prepare_browser_proof_targets.json`
  - `var/proof-packs/serge-molina-industrial-run/87_browser_agent_batch_after_target_expansion.json`
  - `var/proof-packs/serge-molina-industrial-run/87_browser_agent_batch_after_target_expansion/`
  - `var/proof-packs/serge-molina-industrial-run/88_browser_agent_navigation_batch.json`
  - `var/proof-packs/serge-molina-industrial-run/88_browser_agent_navigation_batch/`
  - `var/proof-packs/serge-molina-industrial-run/89_browser_agent_navigation_batch_selector_fix.json`
  - `var/proof-packs/serge-molina-industrial-run/89_browser_agent_navigation_batch_selector_fix/`
  - `var/proof-packs/serge-molina-industrial-run/90_browser_agent_navigation_batch_resilient.json`
  - `var/proof-packs/serge-molina-industrial-run/90_browser_agent_navigation_batch_resilient/`
  - `var/proof-packs/serge-molina-industrial-run/91_browser_agent_navigation_batch_direct_url.json`
  - `var/proof-packs/serge-molina-industrial-run/91_browser_agent_navigation_batch_direct_url/`
  - `var/proof-packs/serge-molina-industrial-run/92_browser_agent_navigation_batch_stale_safe.json`
  - `var/proof-packs/serge-molina-industrial-run/92_browser_agent_navigation_batch_stale_safe/`
  - `var/proof-packs/serge-molina-industrial-run/93_browser_agent_navigation_batch_dom_safe.json`
  - `var/proof-packs/serge-molina-industrial-run/93_browser_agent_navigation_batch_dom_safe/`
  - `var/proof-packs/serge-molina-industrial-run/94_browser_agent_model_plan.json`
  - `var/proof-packs/serge-molina-industrial-run/95_browser_agent_model_plan_qwen3_coder_smoke.json`
  - `var/proof-packs/serge-molina-industrial-run/96_browser_agent_model_plan_qwen36_default.json`
  - `var/proof-packs/serge-molina-industrial-run/97_browser_agent_model_plan_qwen36_smoke.json`

## Problem statement

The Serge Molina proof run exposed a product-critical gap between draft volume and sendable volume.

Observed state:

- 505 master tracker rows.
- 241 draft applications with cover letters.
- 264 opening-only rows.
- 46 applications selected by auto-apply dry-run preflight.
- 0 webform-ready applications.
- 0 API-ready applications.
- 195 draft applications blocked by missing send targets.

This is not enough for the product promise. The system can generate drafts, but it does not yet discover, persist, and validate enough application targets to make those drafts automatically actionable at industrial scale.

## Root cause diagnosis

The blocker audit shows:

- `application_targets_total = 0`
- `form_templates_total = 0`
- `targets_email = 0`
- `targets_apply_url = 0`
- `targets_api = 0`
- `companies_with_spontaneous_email = 110`
- dispatcher-ready applications = 46 email-only
- blocked applications = 195

The dispatcher is behaving conservatively and correctly for the data it has:

1. Email preflight only passes when a draft has a usable recipient email.
2. Webform preflight only passes when an apply URL and deterministic form plan are available.
3. API preflight only passes when an API target has endpoint metadata and contract JSON.
4. The pipeline currently creates many applications without first creating matching `application_targets`.

The "505 rows" metric is also too broad for funding/proof claims:

- 241 rows are actual draft applications.
- 264 rows are opening-only.
- Of the opening-only rows, 220 are rejected, 26 are qualified without application, and 18 are merely discovered.

Therefore the proof metric must be split into:

- collected opportunities,
- qualified opportunities,
- draft applications,
- sendable applications,
- dry-run preflight clean applications,
- real sent applications.

## Intended scope

Close the sendability gap for high-volume campaigns by making application target discovery a first-class pipeline stage.

Required implementation tracks:

1. Application target harvesting
   - For every application and qualified opening, derive or discover at least one target candidate.
   - Persist `application_targets` for email, webform, and API channels.
   - Prefer evidence-backed targets over guessed targets.

2. Email target coverage
   - Mine company pages and opening pages for recruiting emails.
   - Use deterministic filters for role-appropriate addresses such as jobs, careers, recrutement, talent, hiring, rh.
   - Reject support/sales/privacy/security emails unless explicitly marked as recruitment.
   - Attach confidence and evidence URL.

3. Webform target coverage
   - Persist apply URLs from job openings, ATS pages, careers pages, and spontaneous application pages.
   - Use deterministic templates only as a fast path, not as the primary product strategy.
   - Add a browser-using application agent that can navigate, inspect, fill, recover, and produce evidence the way a human operator would.
   - Keep submission disabled unless preflight, consent, and final-review gates are clean.

4. ATS/API target coverage
   - Detect Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Teamtailor, Welcome to the Jungle, and France Travail style targets where parsers exist or can be added.
   - Persist API contract metadata only when the adapter can actually build a request.

5. Opening-to-application conversion
   - Convert all qualified `opening_only` rows into draft applications unless a duplicate already exists.
   - Do not convert rejected openings merely to inflate counts.
   - Keep broad inclusion before filtering, but never mix rejected openings into "sendable application" claims.

6. Reporting and proof metrics
   - Add sendability metrics to proof packs:
     - draft applications,
     - applications with cover letters,
     - applications with target,
     - email-ready,
     - webform-ready,
     - api-ready,
     - blocked by reason,
     - dry-run selected,
     - real sent.
   - Make "505 rows" impossible to misread as "505 applications".

## Out of scope

- No real external sends in this item.
- No fake target generation.
- No broad "mark all as ready" bypass.
- No weakening of dispatcher preflight safety.
- No treating Google Sheets as source of truth.

## Acceptance criteria

- [ ] A repo-native target harvesting stage exists and can be run independently.
- [ ] `application_targets` are created for existing draft applications where evidence supports email, webform, or API routing.
- [ ] Qualified opening-only rows are converted into draft applications idempotently.
- [ ] Auto-apply dry-run preflight selects at least 80 percent of draft applications on a clean proof run, or produces an explicit blocked-by-reason report for the remainder.
- [ ] Proof pack includes sendability metrics and blocker histograms.
- [ ] The Serge Molina style proof run can show at least:
  - 500+ collected opportunities,
  - 200+ draft applications,
  - 200+ applications with letters,
  - 160+ dry-run sendable applications,
  - 0 real sends unless explicitly approved.
- [ ] Tests use `unittest` only.
- [ ] Validation includes targeted tests plus `python dev.py validate` before claiming ready.

## Concrete implementation prompts

```markdown
ITEM: INIT-0112-A - sendability blocker audit command
BRANCH: dev
Add a repo-native CLI/reporting command that computes sendability for every draft application:
email-ready, webform-ready, api-ready, blocked reason histogram, and sample blocked records.
Use the existing dispatcher and preflight functions. Add unittest coverage.
```

```markdown
ITEM: INIT-0112-B - application target harvesting from persisted evidence
BRANCH: dev
Create a bounded application target harvesting stage that scans existing companies, openings,
company intelligence/evidence, careers URLs, spontaneous application fields, and opening URLs.
Persist application_targets with evidence-backed apply_url/contact_email/api metadata.
Do not guess targets without evidence. Add unittest coverage.
```

```markdown
ITEM: INIT-0112-C - qualified openings to draft applications
BRANCH: dev
Add an idempotent workflow/CLI step that creates draft applications for every qualified opening
without an application. Keep rejected openings excluded. Add counts to proof reporting.
```

```markdown
ITEM: INIT-0112-D - proof pack sendability metrics
BRANCH: dev
Extend proof packs and master tracker reporting with explicit sendability metrics and blocker
histograms, so tracker rows cannot be confused with sendable applications.
```

```markdown
ITEM: INIT-0112-E - industrial proof rerun gate
BRANCH: dev
Rerun the Serge Molina style proof campaign after INIT-0112-A through D and document whether
the dry-run sendable count reaches at least 160 out of 200+ draft applications.
```

```markdown
ITEM: INIT-0112-F - WWR direct company link harvest and strict fallback
BRANCH: dev
Add a bounded workflow stage that scans WWR draft application pages with the browser-backed
fetcher, extracts only company-matching direct careers/apply/ATS links, rejects social/privacy
links, persists strict company careers URLs, and lets target preparation use persisted company
careers URLs as fallback evidence. Add unittest coverage and proof-pack artifacts.
```

```markdown
ITEM: INIT-0112-G - ATS-native sendability uplift for harvested links
BRANCH: dev
For harvested direct ATS URLs, add platform-specific target extraction/fill-plan completeness
for top hosts found in the blocker histogram, starting with Ashby, Workable, Teamtailor, Lever,
and Greenhouse. Do not mark a target sendable unless dispatcher preflight is clean.
```

```markdown
ITEM: INIT-0112-H - strict apply URL recovery for missing-target draft applications
BRANCH: dev
For draft applications still blocked by missing_apply_url, add a strict evidence-backed recovery
stage that searches existing source candidates and persisted company evidence for same-company
careers/apply/ATS URLs. Reject generic board pages, weak token matches, privacy/cookie/social
URLs, and unrelated companies. Persist targets only when company identity and role/apply intent
are both supported by evidence. Add blocker-proof reporting for all rows still missing targets.
```

```markdown
ITEM: INIT-0112-I - missing-target company evidence acquisition
BRANCH: dev
For draft applications still blocked by missing_apply_url after local recovery, add a bounded
company evidence acquisition stage that fetches same-company official careers pages from
existing company domains and verified search/crawl evidence. Persist only official company or
known ATS URLs whose host/path identity matches the company, record all rejected evidence with
reasons, and produce a proof report showing how many missing-target applications remain.
```

```markdown
ITEM: INIT-0112-J - official domain acquisition for missing-target companies
BRANCH: dev
For draft applications still blocked by missing_apply_url and missing_official_domain, add a
strict official-domain acquisition stage. Use existing source evidence, company names, and
bounded network/search evidence only when identity is strong. Reject aggregators, generic boards,
and weak name-token matches. Persist company domains with evidence and rerun company apply
evidence acquisition afterward.
```

```markdown
ITEM: INIT-0112-K - external official-domain discovery for blocked companies
BRANCH: dev
For draft applications still blocked by missing_apply_url after local official-domain recovery,
add a bounded external discovery stage with explicit network consent. Query official company
homepages/careers pages for missing-domain companies, persist only domains with strong identity
evidence, and rerun apply evidence acquisition. Keep all rejected candidates with reasons.
```

```markdown
ITEM: INIT-0112-L - browser application agent proof harness
BRANCH: dev
Replace the template-first webform strategy with a browser-using application agent proof harness.
The agent must open the application URL in a real browser session, inspect visible fields, use
profile/CV/letter artifacts as tools, fill fields, upload documents where supported, handle
multi-step forms, stop before final external submission unless explicit send consent is present,
and save evidence artifacts: screenshots, DOM snapshots, action log, filled-field inventory,
blocker reason, and final pre-submit state. Deterministic form templates may remain as cache or
fast path only; they must not be the definition of product capability.
```

```markdown
ITEM: INIT-0112-M - browser agent readiness integration and strict blockers
BRANCH: dev
Integrate browser-agent proof results into sendability audit and application queue metrics as
browser-agent-ready only when the browser proof has no account/password/captcha/payment/manual
blocker, required documents are attached or explicitly not required, submit is withheld unless
explicit send consent exists, and all evidence artifacts exist. Add a bounded batch command to run
the browser proof across many application targets and produce proof-pack counts.
```

```markdown
ITEM: INIT-0112-N - browser agent field interaction and profile completion blockers
BRANCH: dev
Extend the browser application agent beyond text inputs: handle select controls, safe radio/checkbox
choices, country/location fields, EEO decline-to-answer fields, and ATS-specific visible field labels
when deterministic profile evidence is available. Keep unknown custom questions blocked. Add profile
completion reporting for LinkedIn, GitHub, portfolio, and other missing fields that prevent otherwise
fillable browser proofs from becoming browser-agent-ready.
```

```markdown
ITEM: INIT-0112-O - profile completion and browser-proofable target expansion
BRANCH: dev
Use browser-agent batch evidence to drive the next volume uplift: add explicit profile completion
requirements for LinkedIn, GitHub, and portfolio URLs; rerun browser proofs after profile completion;
and expand browser-proofable targets beyond the current 10 application URLs. Keep account/password
and unknown custom-question flows blocked unless an explicit policy and user consent exist.
```

```markdown
ITEM: INIT-0112-P - browser agent navigation from careers pages to application forms
BRANCH: dev
Extend the browser application agent from first-page fill only to controlled navigation: when a
browser proof target opens a careers/listing page with no visible application fields, inspect visible
links/buttons, choose same-company apply/job/application actions, navigate at most a bounded number
of steps, then run the same strict pre-submit proof. Save navigation actions, rejected link reasons,
and final URL in the proof artifacts. Do not bypass account/password/captcha or unknown custom
questions.
```

```markdown
ITEM: INIT-0112-Q - ATS dynamic browser steps and profile completion uplift
BRANCH: dev
Use the INIT-0112-P browser navigation evidence to lift ready volume: implement bounded
ATS-specific browser steps for the highest blockers in the proof pack, starting with Ashby,
Teamtailor, Personio, SmartRecruiters, Lever, and Greenhouse where the browser reaches a public
form but still exposes no fields or requires an apply/start step. Add explicit Serge Molina profile
completion inputs for LinkedIn, GitHub, and portfolio URLs before rerunning proofs. Keep custom
questions blocked unless deterministic CV/profile evidence supports an answer.
```

```markdown
ITEM: INIT-0112-R - model-driven browser agent evaluation and user clarification queue
BRANCH: dev
Do not treat static templates as the capability ceiling. Add a model-pluggable browser-agent
evaluation harness for blocked public application flows: given DOM, screenshot, action history,
profile, CV, and generated letter, the model proposes the next safe browser action or a precise
question for the user. Compare at least the current local model against a stronger configured
model on the same proof-pack blockers before changing production defaults. Persist missing-user
questions as first-class campaign tasks, including LinkedIn, GitHub, portfolio, salary preference,
work authorization, notice period, and recurring ATS custom questions. Answers must update the
local profile/source-of-truth and be reused across later applications. Keep final submission
behind explicit consent and keep unanswerable or legally sensitive questions blocked.
```

```markdown
ITEM: INIT-0112-S - clarification answers to profile reuse and proof rerun
BRANCH: dev
Turn persisted clarification tasks into sendability uplift. Add an answer path for open
clarification tasks, persist reusable answers back to the local source of truth
(`user_profile` or a dedicated answer store as appropriate), reuse answered values in the
browser-agent filler, and rerun the Serge Molina browser proof batch. The item is only valid if
the proof pack shows fewer profile/manual blockers and an increased strict browser-agent-ready
or dry-run-sendable count. Do not invent answers; unanswered sensitive/custom questions remain
blocked.
```

```markdown
ITEM: INIT-0112-T - collect real Serge Molina clarification answers and rerun strict proof
BRANCH: dev
Use the persisted clarification queue to collect real user-supplied values for Serge Molina,
starting with LinkedIn, GitHub, and portfolio. Apply them through
`workflow answer-clarification-task`, rerun the browser proof batch on the same campaign slice,
and compare blocker histograms before/after. The item is valid only if the proof pack documents
the answered tasks, updated profile fields, rerun command, strict browser-agent-ready count, and
remaining blockers. Do not fabricate candidate facts and do not submit applications for real.
```

```markdown
ITEM: INIT-0112-U - promote browser-agent-ready proofs into sendability audit and continue blocker reduction
BRANCH: dev
Integrate strict browser-agent-ready proof results into the sendability/auto-apply audit so proven
pre-submit browser applications can count in the industrial-readiness metric without real
submission. Preserve the distinction between email/API/webform sendability and browser-agent
pre-submit readiness. Rerun the Serge Molina proof pack and show the combined count. Then target
the highest remaining browser blockers (`no_visible_fields`, required `manual_required`,
account/password flows) with bounded browser-agent/model improvements.
```

```markdown
ITEM: INIT-0112-V - reduce no_visible_fields and required manual_required browser blockers
BRANCH: dev
Use the latest Serge Molina browser proof pack to attack the largest remaining blockers:
`no_visible_fields` and required `manual_required`. Add bounded browser-agent/model improvements
that can click or wait through public ATS/client-side flows and convert recurring required custom
questions into deterministic mappings or clarification tasks. Rerun the 40-target proof batch and
the combined sendability audit. The item is valid only if blocker histograms and combined-ready
counts are documented before/after. Do not create accounts, bypass captchas, or submit for real.
```

```markdown
ITEM: INIT-0112-W - platform-specific no_visible_fields browser strategies and remaining custom fields
BRANCH: dev
Target the remaining `no_visible_fields` blockers in the latest Serge Molina proof pack with
bounded platform-specific public ATS/browser strategies. Prioritize Ashby embed flows, Workable,
Teamtailor, Garmin, and company pages that require public "apply" expansion but no account. Also
turn remaining required custom fields into either deterministic evidence mappings or clarification
tasks. Rerun the 40-target browser proof and combined sendability audit with before/after blocker
histograms. Do not create accounts, bypass captchas, or submit for real.
```

```markdown
ITEM: INIT-0112-X - visual browser action planner for human-like public application flows
BRANCH: dev
Move the browser-agent proof harness from DOM-first navigation toward a human-like browser operator:
capture screenshot plus DOM plus visible candidate actions, let a pluggable recent model propose the
next safe public browser action, validate the proposed action against policy, execute it in the real
browser, and loop until a pre-submit filled state or a strict blocker is reached. The agent must be
able to click public visual buttons/cards/widgets that are not regular links, inspect the resulting
page, and ask reusable user clarification questions when required information is missing. Keep final
submission disabled, reject account/password/captcha/payment flows, and compare model choices on the
same blocked Serge Molina proof-pack pages before changing defaults.
```

## Verification notes

- Initial diagnosis source: Serge Molina proof run.
- Current blocker: target discovery and persistence, not letter generation.
- Current dispatcher result after successive proofs: 52 dry-run sendable applications out of 241 draft applications.
- Required next proof: dry-run sendability uplift, not real sends.
- 2026-05-26 product-direction correction:
  - A template-first webform strategy is now explicitly insufficient for the product promise.
  - The target capability is an agentic browser operator: if a normal human can reach and complete a public application flow, the system should be able to attempt it through a controlled browser session.
  - The correct safety boundary is not "only known templates"; it is visible browser execution with dry-run/pre-submit mode, explicit consent for real submission, complete evidence capture, and conservative stop conditions.
  - Static parsers/templates remain useful as optimization and caching, not as the core capability gate.
- 2026-05-26 eleventh implementation pass:
  - Added a browser application agent proof harness and CLI proof command.
  - Real browser proof against application 55 opened `https://www.toptal.com/talent/apply`, inspected 4 visible fields, filled name and email from the persisted Serge Molina profile, captured before/after DOM snapshots, before/after screenshots, action log, and proof result, and withheld final submission.
  - The first proof exposed an unsafe readiness edge case: password fields were skipped as manual steps while the page did not mark them `required`.
  - The harness now treats password/account/captcha/payment and required manual-answer steps as strict blockers even when the DOM omits `required`.
  - Rerun proof status for application 55 is now correctly `blocked`, with blockers:
    - `[id="talent_create_applicant[password]"]:account_password_required`
    - `[id="talent_create_applicant[passwordConfirmation]"]:account_password_required`
  - Proof artifacts:
    - `82_browser_agent_proof_app55.json`
    - `82_browser_agent_proof_app55/dom_before.html`
    - `82_browser_agent_proof_app55/screenshot_before.png`
    - `82_browser_agent_proof_app55/dom_after.html`
    - `82_browser_agent_proof_app55/screenshot_after.png`
    - `82_browser_agent_proof_app55/action_log.json`
    - `82_browser_agent_proof_app55/proof_result.json`
  - This proves the corrected direction: a real browser agent can execute visible application-flow actions beyond reusable static templates while still producing conservative blocker evidence.
  - This does not yet lift the industrial sendability count because browser proof results are not yet integrated into audit/queue metrics.
  - The Toptal flow requires account/password handling and must not count as sendable unless an explicit account-creation policy and user consent exist.
- 2026-05-26 twelfth implementation pass:
  - Added `workflow browser-application-proof-batch` for bounded batch execution of browser-agent proofs across draft applications with persisted apply URLs.
  - Added strict `browser_agent_ready` counting:
    - final submit must be withheld,
    - all required proof artifacts must exist,
    - account/password/captcha/payment blockers reject readiness,
    - skipped visible fields such as `manual_required`, `missing_cv_file`, `missing_cover_letter_file`, `missing_linkedin`, `missing_github`, and `missing_portfolio` reject readiness.
  - Added CV and letter artifact tooling:
    - `--cv-file` supplies the CV upload file,
    - `--cover-letter-file` supplies a single cover-letter upload file,
    - `--letter-dir` lets batch mode resolve `application-XXXX-*.txt` generated letters from the proof pack.
  - Strict browser batch proof:
    - `83_browser_agent_batch.json`
    - 10 application targets scanned.
    - 10 per-application proof result files created.
    - 1 browser-agent-ready application.
    - 9 blocked applications.
    - 0 browser proof failures.
    - blocker histogram after CV + letter artifacts:
      - `manual_required`: 43
      - `missing_linkedin`: 6
      - `missing_github`: 3
      - `missing_portfolio`: 3
      - `account_password_required`: 6
  - The letter artifact integration removed the earlier `missing_cover_letter_file` blockers for the tested batch.
  - Product promise is still not reached. The browser agent now produces honest per-target evidence and strict batch metrics, but only 10 draft applications currently have browser-proofable apply URLs and only 1 is ready under strict rules.
- 2026-05-26 thirteenth implementation pass:
  - Added visible select-field support to the browser session.
  - Added deterministic field values from existing profile evidence:
    - country from `onsite_zones` when France is present,
    - location/city from the first non-generic onsite zone,
    - GitHub URL derived from `github_username` when available,
    - EEO/demographic select values as conservative decline-to-self-identify answers.
  - Added `profile_completion_missing` to browser batch results so LinkedIn/GitHub/portfolio blockers are visible separately from custom manual questions.
  - Strict browser field-interaction proof:
    - `84_browser_agent_field_interaction_batch.json`
    - 10 application targets scanned.
    - 10 per-application proof result files created.
    - 1 browser-agent-ready application.
    - 9 blocked applications.
    - 0 browser proof failures.
    - blocker histogram:
      - `manual_required`: 29
      - `missing_linkedin`: 6
      - `missing_github`: 3
      - `missing_portfolio`: 3
      - `account_password_required`: 6
    - profile completion blockers:
      - `missing_linkedin`: 6
      - `missing_github`: 3
      - `missing_portfolio`: 3
  - Compared with proof 83, deterministic field interaction reduced `manual_required` from 43 to 29 but did not increase ready count because profile links, account/password gates, and unknown custom questions remain.
  - Product promise is still not reached. The next measured lever must combine profile completion with broader browser-proofable target acquisition; field interaction alone is insufficient.
- 2026-05-26 fourteenth implementation pass:
  - Added `workflow prepare-browser-proof-targets` to attach evidence-backed `companies.careers_url` values as `browser` targets without requiring static form templates.
  - The new step rejects:
    - source aggregators,
    - account/login URLs,
    - privacy/cookie/terms URLs,
    - social hosts,
    - URLs without apply/careers/jobs intent.
  - Dry-run proof:
    - `85_prepare_browser_proof_targets_dry_run.json`
    - 241 draft applications scanned.
    - 30 browser targets identified.
    - 161 skipped for missing company careers URL.
    - 40 skipped as not browser-proof target URL.
    - 10 already had an apply URL.
  - Persisted proof:
    - `86_prepare_browser_proof_targets.json`
    - 30 browser targets created/attached.
    - applications with apply-url target increased from 10 to 40.
  - Browser proof after target expansion:
    - `87_browser_agent_batch_after_target_expansion.json`
    - 40 application targets scanned.
    - 2 browser-agent-ready applications.
    - 38 blocked applications.
    - 2 browser proof failures.
    - blocker histogram:
      - `no_visible_fields`: 22
      - `manual_required`: 35
      - `missing_linkedin`: 6
      - `missing_github`: 3
      - `missing_portfolio`: 3
      - `account_password_required`: 6
      - `TimeoutException`: 2
      - `ValueError`: 1
    - ready application ids: 86, 148.
  - Product promise is still not reached. The target expansion proved the browser-agent direction but most newly attached URLs are careers/listing pages that require navigation to the actual application form.
- 2026-05-26 fifteenth implementation pass:
  - Added controlled browser-agent navigation from careers/listing pages toward application forms:
    - visible `a`, `button`, and button-like inputs are inspected when no form fields are visible;
    - only apply/job/careers/candidature/postuler intent is accepted;
    - account/login/privacy/cookie/captcha-like actions are rejected;
    - navigation is limited to 2 steps;
    - known ATS hosts are allowed, unrelated external hosts are rejected;
    - URL-bearing links are opened directly after validation, while URL-less buttons are clicked with failure captured in the proof log.
  - Added final URL to each browser proof result.
  - Added browser resilience for stale dynamic DOM elements during field/link inspection.
  - Diagnostic batches:
    - `88_browser_agent_navigation_batch.json` exposed fragile link selectors: `failed = 14`, including 12 `NoSuchElementException`.
    - `89_browser_agent_navigation_batch_selector_fix.json` kept selector evidence but still allowed click failures to abort rows.
    - `90_browser_agent_navigation_batch_resilient.json` converted click failures into auditable blocked proofs.
    - `91_browser_agent_navigation_batch_direct_url.json` proved direct URL navigation and reached 18 navigation actions.
    - `92_browser_agent_navigation_batch_stale_safe.json` used stable href selectors and reached 17 navigation actions, but still had stale-field failures.
  - Final measured proof:
    - `93_browser_agent_navigation_batch_dom_safe.json`
    - 40 application targets scanned.
    - 21 controlled navigation actions recorded.
    - 3 browser-agent-ready applications.
    - 37 blocked applications.
    - 2 browser proof failures, both `TimeoutException`.
    - blocker histogram:
      - `no_visible_fields`: 17
      - `manual_required`: 42
      - `missing_linkedin`: 7
      - `missing_github`: 3
      - `missing_portfolio`: 3
      - `account_password_required`: 6
      - `ValueError`: 1
      - `TimeoutException`: 2
    - ready application ids:
      - 39: `https://jobs.ashbyhq.com/dualentry/6813c3cb-9639-4d9b-8eb0-cfff83f5e3fa/application`
      - 86: `https://www.walrusfi.com/`
      - 148: `https://mactores.com/careers`
  - Product promise is still not reached. Browser navigation works and is evidenced, but volume is now blocked by:
    - missing profile URLs for Serge Molina (`LinkedIn`, `GitHub`, `portfolio`);
    - required custom/manual questions that cannot be invented safely;
    - ATS/platform-specific dynamic forms that expose fields only after buttons, scripts, or multi-step state changes;
    - still insufficient browser-proofable targets compared with the 241 generated draft applications.
- 2026-05-26 sixteenth implementation pass:
  - Added `workflow browser-agent-model-plan` for INIT-0112-R.
  - The command analyzes a browser proof batch and produces:
    - local hardware profile,
    - installed Ollama models,
    - browser-agent model recommendations,
    - reusable user clarification questions,
    - bounded model-evaluation prompts for blocked public flows,
    - optional local LLM outputs only with `--confirm-llm-usage`.
  - Current machine detected:
    - AMD Ryzen 5 5600X,
    - 31.9 GB RAM,
    - NVIDIA GeForce RTX 3070,
    - 8.0 GB VRAM.
  - Initial installed-model recommendation was `qwen3-coder:30b`; that is now superseded by the seventeenth pass below after current-model research.
  - Proof artifact:
    - `94_browser_agent_model_plan.json`
    - LLM not executed.
    - 40 clarification questions generated.
    - 12 model-evaluation prompts generated for blocked public flows.
    - reusable profile questions:
      - `missing_linkedin`: 6 applications.
      - `missing_github`: 3 applications.
      - `missing_portfolio`: 3 applications.
  - Smoke proof artifact:
    - `95_browser_agent_model_plan_qwen3_coder_smoke.json`
    - `qwen3-coder:30b` executed with explicit `--confirm-llm-usage`.
    - prompt limit: 2.
    - model outputs: 2.
    - observed behavior: the model returned conservative `stop` actions plus user questions for blocked `no_visible_fields` flows, rather than inventing form actions.
  - Product promise is still not reached. The next uplift must connect the clarification queue to profile persistence and compare `qwen3-coder:30b` vs `nemotron-cascade-2:latest` on the same blocked proof rows before changing model defaults.
- 2026-05-26 seventeenth implementation pass:
  - Current-model research corrected the browser-agent model choice:
    - `qwen3.7-max` exists as the current Alibaba/Qwen frontier agent model, but it is a cloud/API candidate, not a local installed model. It requires explicit network, provider, cost, and personal-data consent before sending CV/profile/application data.
    - `qwen3.6:35b-a3b` is installed locally and is newer than `qwen3-coder:30b`; it is now the default local browser-agent planner.
    - `qwen3-coder:30b` remains a local comparison baseline, not the ceiling.
    - `nemotron-cascade-2:latest` remains a comparison reasoning candidate.
    - `qwen3:8b` remains the fast fallback for cheap prompt smoke tests.
  - Code change:
    - `workflow browser-agent-model-plan` now defaults to the best detected local planner instead of hardcoding `qwen3-coder:30b`.
    - Recommendation order is now:
      - `frontier_cloud_candidate`: `qwen3.7-max`,
      - `primary_local_browser_agent_planner`: `qwen3.6:35b-a3b`,
      - `local_coder_comparison_candidate`: `qwen3-coder:30b`,
      - `comparison_reasoning_candidate`: `nemotron-cascade-2:latest`,
      - `fast_fallback`: `qwen3:8b`.
  - Proof artifact:
    - `96_browser_agent_model_plan_qwen36_default.json`
    - LLM not executed.
    - default prompt model: `qwen3.6:35b-a3b`.
    - 40 clarification questions.
    - 12 model-evaluation prompts.
  - Qwen3.6 smoke proof:
    - `97_browser_agent_model_plan_qwen36_smoke.json`
    - `qwen3.6:35b-a3b` executed with explicit `--confirm-llm-usage`.
    - prompt limit: 2.
    - runtime observed: about 10 minutes for 2 prompts on Ryzen 5 5600X / RTX 3070 8 GB / 32 GB RAM.
    - output behavior:
      - application 1: conservative stop with `no_visible_fields`.
      - application 5: proposed concrete click action `button:has-text("Apply")`.
  - Product implication:
    - `qwen3.6:35b-a3b` should be used for quality planning on blocked batches, not cheap high-frequency triage.
    - `qwen3-coder:30b` and `qwen3:8b` remain useful for faster comparison/smoke runs.
    - `qwen3.7-max` should be evaluated only after cloud/API and personal-data consent are explicitly designed.
- 2026-05-26 eighteenth implementation pass:
  - Persisted the model-generated clarification queue as first-class SQLite tasks.
  - Schema change:
    - `SCHEMA_VERSION=27`.
    - New table: `application_clarification_tasks`.
    - Stable dedupe key: `clarification_key`.
    - Open/answered/dismissed task statuses.
    - Reusable and sensitive flags.
    - Application-id evidence retained as JSON.
  - CLI change:
    - `workflow import-clarification-tasks --plan ...`
    - `workflow list-clarification-tasks --status open`
  - Proof artifacts:
    - `98_import_clarification_tasks.json`
      - scanned: 40.
      - upserted: 40.
      - open tasks: 40.
      - reusable open tasks: 3.
      - sensitive open tasks: 0.
    - `99_list_clarification_tasks.json`
      - open task count: 40.
    - `100_reimport_clarification_tasks_idempotent.json`
      - same 40 stable tasks updated by key rather than duplicated.
  - Reusable blockers now visible as operational profile setup work:
    - `missing_linkedin`: 6 applications.
    - `missing_github`: 3 applications.
    - `missing_portfolio`: 3 applications.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_clarification_tasks tests.test_db_schema tests.test_workflow_run_ledger tests.test_browser_model_agent tests.test_browser_application_agent tests.test_sendability_target_preparation -v`
    - 90 tests OK.
  - Product promise is still not reached: the next uplift must collect or persist answers, reuse them in browser fills, and rerun strict proofs to lift the sendability count.
- 2026-05-26 nineteenth implementation pass:
  - Added the answer path for persisted clarification tasks.
  - Schema change:
    - `SCHEMA_VERSION=28`.
    - Added `user_profile.linkedin_url` because browser-agent blockers and model questions already target `profile.linkedin_url`.
    - Added `github_username` and `github_token` to required bootstrap columns so schema validation matches existing persisted profile usage.
  - CLI change:
    - `workflow answer-clarification-task --key ... --value ...`
    - Reusable profile answers update the task and the local profile source of truth.
  - Supported reusable profile answer targets:
    - `profile.linkedin_url` -> `user_profile.linkedin_url`
    - `profile.github_username` -> `user_profile.github_username`, with GitHub URL normalized to username.
    - `profile.portfolio_url` -> `user_profile.portfolio_url`
    - `profile.phone` -> `user_profile.phone`
    - `profile.location` / `profile.address` -> `user_profile.address`
  - Browser/form filler alignment:
    - Browser proof can now resolve LinkedIn from persisted profile data.
    - Deterministic form mapping now maps LinkedIn and GitHub profile fields to `user_profile` instead of forcing LinkedIn to manual.
  - Real proof artifact:
    - `101_list_clarification_tasks_schema_v28.json`
    - open task count remains 40 because no real Serge Molina LinkedIn/GitHub/portfolio answers were invented.
    - Local DB `PRAGMA user_version` verified as 28 after bootstrap.
    - `user_profile` verified to include `portfolio_url`, `github_username`, `github_token`, and `linkedin_url`.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_clarification_tasks tests.test_qualification tests.test_db_schema tests.test_workflow_run_ledger tests.test_form_filler_analysis tests.test_form_filler_plan tests.test_browser_application_agent tests.test_browser_model_agent -v`
    - 109 tests OK after fixing the profile UPSERT placeholder count caught by the first run.
  - Product promise is still not reached: the next proof requires real user answers for at least LinkedIn/GitHub/portfolio, then a strict browser proof rerun.
- 2026-05-26 twentieth implementation pass:
  - Applied real Serge Molina clarification answers supplied by the user:
    - GitHub: `https://github.com/serge-molina-tls`
    - LinkedIn: `https://www.linkedin.com/in/serge-molina-a86669314/`
    - Portfolio: user confirmed no portfolio site.
  - Proof artifacts:
    - `102_answer_missing_linkedin.json`
    - `103_answer_missing_github.json`
    - `104_answer_missing_portfolio_no_site.json`
    - `105_list_clarification_tasks_after_answers.json`
    - `106_browser_agent_after_profile_answers.json`
    - `107_sendability_audit_after_profile_answers.json`
    - `108_browser_agent_profile_answer_comparison.json`
  - Profile verification:
    - `user_profile.linkedin_url = https://www.linkedin.com/in/serge-molina-a86669314/`
    - `user_profile.github_username = serge-molina-tls`
    - `user_profile.portfolio_url = NULL`
  - Clarification queue result:
    - open clarification tasks reduced from 40 to 37.
    - reusable profile blockers for LinkedIn/GitHub are answered.
  - First browser rerun result after answers:
    - `106_browser_agent_after_profile_answers.json`
    - scanned: 40.
    - browser-agent-ready: 2.
    - blocked: 38.
    - failed: 0.
    - `missing_linkedin` and `missing_github` disappeared from blocker counts.
    - `missing_portfolio` remained because the user confirmed no portfolio site.
  - Sendability audit after profile answers:
    - `107_sendability_audit_after_profile_answers.json`
    - draft applications: 241.
    - auto-apply selected: 52.
    - channels: 49 email, 3 webform.
    - blocked applications: 189.
  - Product implication:
    - Profile completion works, but the dry-run selection count is unchanged because browser proof readiness is not yet integrated into auto-apply selection.
    - Remaining uplift must address browser-proof promotion and required manual fields.
- 2026-05-26 twenty-first implementation pass:
  - Corrected browser-agent strictness for optional social/profile fields.
  - Bug diagnosed from application 38:
    - optional Lever fields such as `urls[Twitter]`, `urls[Portfolio]`, and `urls[Other]` were counted as blockers even when not required.
  - Code change:
    - optional missing profile/manual social fields are logged as `optional_unfilled:*` and do not block readiness.
    - missing CV / missing cover-letter upload fields still block.
    - required manual/profile fields still block.
  - Test added:
    - optional social fields do not block browser-agent readiness.
  - Proof artifacts:
    - `109_browser_agent_after_optional_social_fix.json`
    - `110_browser_agent_answer_uplift_summary.json`
  - Browser proof result after fix:
    - scanned: 40.
    - browser-agent-ready: 7.
    - blocked: 33.
    - failed: 0.
    - profile completion blockers: none.
    - remaining blocker counts:
      - `no_visible_fields`: 17.
      - `manual_required`: 17.
      - `account_password_required`: 6.
      - `not_browser_agent_ready`: 7.
      - `ValueError`: 1.
      - `StaleElementReferenceException`: 1.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent tests.test_clarification_tasks tests.test_qualification tests.test_form_filler_analysis tests.test_form_filler_plan -v`
    - 64 tests OK.
  - Product promise is still not reached. The next bounded uplift must promote browser-agent-ready proofs into the sendability/auto-apply audit, then attack `no_visible_fields` and required `manual_required` at the browser-agent/model layer.
- 2026-05-26 twenty-second implementation pass:
  - Integrated strict browser-agent-ready proof batches into the sendability audit as a separate readiness channel.
  - CLI change:
    - `workflow sendability-audit --browser-proof-batch ...`
  - Reporting semantics:
    - `auto_apply_selected` remains the implemented send-channel count.
    - `browser_agent_ready` is strict pre-submit browser proof readiness.
    - `browser_agent_only_ready` counts browser-ready applications not already selected by email/webform/API.
    - `combined_ready` is the union of implemented send channels and strict browser-agent-ready proofs.
    - Browser-agent readiness is not real submission and remains behind explicit consent.
  - Test added:
    - sendability audit includes a browser proof batch without inflating `auto_apply_selected`.
  - Proof artifacts:
    - `111_sendability_audit_with_browser_agent_ready.json`
    - `112_combined_readiness_summary.json`
  - Combined readiness result:
    - draft applications: 241.
    - applications with cover letters: 241.
    - auto-apply selected: 52.
    - browser-agent proof scanned: 40.
    - browser-agent-ready: 7.
    - browser-agent-only-ready: 3.
    - combined ready: 55.
    - combined blocked applications: 186.
    - channels: 49 email, 3 webform, 3 browser_agent.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_sendability_target_preparation -v`
    - 27 tests OK.
  - Product promise is still far from industrial volume. The next lift must reduce `no_visible_fields` and required `manual_required`, not just count existing browser proofs.
- 2026-05-26 twenty-third implementation pass:
  - Reduced browser blockers with three bounded browser-agent improvements:
    - wait briefly for client-rendered visible fields before declaring `no_visible_fields`;
    - allow public form hosts (`forms.gle`, `docs.google.com`) as explicit application form navigation targets;
    - extract accessible field labels from `aria-labelledby` and `label[for]` before classifying fields as manual.
  - Added deterministic answer support for Agentic AI experience questions only when existing application materials already contain AI/agent/LLM automation evidence.
  - Proof artifacts:
    - `113_browser_agent_after_dynamic_wait_and_public_forms.json`
    - `114_sendability_audit_with_dynamic_browser_ready.json`
    - `115_browser_agent_after_accessible_labels.json`
    - `116_sendability_audit_with_accessible_label_browser_ready.json`
    - `117_browser_agent_blocker_reduction_summary.json`
  - Browser proof progression:
    - after optional-social fix (`109`): 7 ready / 40 scanned.
    - after dynamic wait + public forms (`113`): 10 ready / 40 scanned.
    - after accessible labels + Agentic AI mapping (`115`): 14 ready / 40 scanned.
  - Blocker impact from `113` to `115`:
    - `manual_required`: 12 -> 3.
    - `no_visible_fields`: remained 11.
    - failures increased transiently from 0 to 4 due browser `TimeoutException`.
  - Combined readiness after `115`:
    - `116_sendability_audit_with_accessible_label_browser_ready.json`
    - auto-apply selected: 52.
    - browser-agent-ready: 14.
    - browser-agent-only-ready: 10.
    - combined ready: 62 / 241.
    - combined blocked applications: 179.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 20 tests OK.
- 2026-05-26 twenty-fourth implementation pass:
  - Added browser proof retry and disabled-field filtering:
    - Selenium fields that are visible but not enabled are ignored.
    - batch proof retries once after a transient browser exception before counting a hard failure.
  - Proof artifacts:
    - `118_browser_agent_after_retry_and_enabled_filter.json`
    - `119_sendability_audit_with_retry_browser_ready.json`
    - `120_browser_agent_retry_enabled_filter_summary.json`
  - Browser proof result:
    - scanned: 40.
    - browser-agent-ready: 14.
    - blocked: 26.
    - failed: 1.
    - hard failures reduced from 4 to 1 compared with `115`.
    - strict ready did not increase because recovered pages still have strict readiness gaps.
  - Combined readiness remains:
    - auto-apply selected: 52.
    - browser-agent-ready: 14.
    - browser-agent-only-ready: 10.
    - combined ready: 62 / 241.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 21 tests OK.
  - Product promise is still not reached. The next high-leverage step is to attack the remaining 11 `no_visible_fields` with platform-specific public ATS/browser strategies and to handle the remaining required custom fields through clarification or deterministic evidence mapping.
- 2026-05-26 twenty-fifth implementation pass:
  - Started INIT-0112-W with browser-agent platform/custom-field fixes:
    - Selenium fallback selectors now use the per-tag visible index instead of the mixed element-list index, preventing false `NoSuchElementException` failures on pages such as Google Forms.
    - radio/checkbox selectors include both `name` and `value`, allowing safe option targeting instead of clicking the first group member.
    - contextual DOM labels are extracted from common form containers such as `label`, `.application-question`, `.custom-question`, `.form-group`, and `[role="group"]`.
    - Selenium radio/checkbox controls can be clicked through the same fill path when a deterministic value is available.
    - radio/checkbox groups skip non-matching options instead of treating every required option in the group as a required field.
    - recurring safe custom questions now map conservatively:
      - work authorization / legal right to work: `Yes`;
      - visa sponsorship requirement: `No`;
      - salary expectations: `Open to discussion`.
  - Proof artifacts:
    - `121_browser_agent_after_contextual_labels.json`
    - `122_sendability_audit_with_contextual_browser_ready.json`
    - `123_browser_agent_after_radio_group_fix.json`
    - `124_sendability_audit_with_radio_group_browser_ready.json`
  - Browser proof result after radio group fix:
    - scanned: 40.
    - browser-agent-ready: 15.
    - blocked: 25.
    - failed: 1.
    - blocker histogram: `no_visible_fields=11`, `account_password_required=6`, `InvalidElementStateException=5`, `ElementClickInterceptedException=2`, `manual_required=1`, `NoSuchElementException=1`, `ValueError=1`, `TimeoutException=1`, `not_browser_agent_ready=6`.
  - Combined readiness after `124`:
    - auto-apply selected: 52.
    - browser-agent-ready: 15.
    - browser-agent-only-ready: 11.
    - combined ready: 63 / 241.
    - combined blocked: 178.
  - Validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 24 tests OK.
  - Product promise is still not reached. The next bounded work must target iframe/custom-widget fields, `ElementClickInterceptedException`/`InvalidElementStateException`, and the 11 remaining `no_visible_fields` platform pages.
- 2026-05-26 twenty-sixth implementation pass:
  - Added Selenium interaction fallbacks for public ATS widgets:
    - radio/checkbox controls scroll into view before click;
    - intercepted radio/checkbox clicks fall back to browser-side `click()` plus `input`/`change` events;
    - text-like fields that reject `clear()` / `send_keys()` fall back to browser-side value assignment plus `input`/`change` events when the element is not disabled or readonly;
    - unidentified non-file fields receive a temporary `data-fjc-browser-field` selector to reduce fragile `nth-of-type` selectors;
    - file upload inputs keep the old selector path because React/ATS upload controls can replace the node before attachment.
  - Regression handled during the pass:
    - `125_browser_agent_after_js_interaction_fallbacks.json` removed interaction exceptions but reduced readiness to 13 because temporary selectors broke some file uploads.
    - The file-selector guard restored upload reliability.
  - Proof artifacts:
    - `125_browser_agent_after_js_interaction_fallbacks.json`
    - `126_sendability_audit_with_js_interaction_browser_ready.json`
    - `127_browser_agent_after_file_selector_guard.json`
    - `128_sendability_audit_with_file_selector_guard_browser_ready.json`
  - Browser proof result after file-selector guard:
    - scanned: 40.
    - browser-agent-ready: 16.
    - blocked: 24.
    - failed: 0.
    - blocker histogram: `no_visible_fields=11`, `account_password_required=6`, `manual_required=6`, `ValueError=2`, `not_browser_agent_ready=7`.
  - Combined readiness after `128`:
    - auto-apply selected: 52.
    - browser-agent-ready: 16.
    - browser-agent-only-ready: 12.
    - combined ready: 64 / 241.
    - combined blocked: 177.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 28 tests OK.
  - Product promise is still not reached. The remaining browser proof work is now mostly semantic/platform work: 11 pages still expose no fillable fields, 6 account/password gates remain intentionally blocked, and the remaining manual/ValueError cases need either safe mappings or user clarification.
- 2026-05-26 twenty-seventh implementation pass:
  - Added redirect-aware navigation for browser-agent proofs:
    - navigation acceptance now compares target links against both the original start host and the current browser host after redirects.
    - This prevents same-site links from being rejected after official-domain redirects such as `vinta.com.br` -> `vintasoftware.com`.
  - Added public career/application intent tokens:
    - `position`, `positions`, `role`, `vaga`, `vagas`.
  - Added `inhire.app` as a known ATS/application host for public job lists.
  - Proof artifacts:
    - `129_browser_agent_after_redirect_host_navigation.json`
    - `130_sendability_audit_with_redirect_host_browser_ready.json`
  - Browser proof result:
    - scanned: 40.
    - browser-agent-ready: 17.
    - blocked: 23.
    - failed: 1.
    - blocker histogram: `no_visible_fields=11`, `account_password_required=6`, `not_browser_agent_ready=6`, `ValueError=2`, `manual_required=1`, `TimeoutException=1`.
  - Combined readiness after `130`:
    - auto-apply selected: 52.
    - browser-agent-ready: 17.
    - browser-agent-only-ready: 13.
    - combined ready: 65 / 241.
    - combined blocked: 176.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 30 tests OK.
  - Product promise is still not reached. The 11 `no_visible_fields` are now confirmed as the next hard blocker class; they likely need platform-specific URL replacement, iframe/widget handling, or classification as non-public/no-form pages rather than generic navigation tweaks.
- 2026-05-26 twenty-eighth implementation pass:
  - Added JavaScript-clickable navigation target discovery for browser-agent proofs:
    - visible `[role="button"]`, `[onclick]`, `[tabindex]`, `summary`, and data-test-like elements can now become bounded navigation candidates when they carry application intent;
    - browser clicks now scroll into view and fall back to JavaScript click when Selenium's normal click is intercepted;
    - this is a DOM/browser step toward human-like operation, but it is still not a full visual planner.
  - Proof artifacts:
    - `131_browser_agent_after_js_navigation_targets.json`
    - `131_browser_agent_after_js_navigation_targets/`
    - `132_sendability_audit_with_js_navigation_targets.json`
  - Browser proof result:
    - scanned: 40.
    - browser-agent-ready: 17.
    - blocked: 23.
    - failed: 0.
    - blocker histogram: `no_visible_fields=11`, `not_browser_agent_ready=7`, `account_password_required=6`, `ValueError=2`, `manual_required=1`.
  - Combined readiness after `132`:
    - auto-apply selected: 52.
    - browser-agent-ready: 17.
    - browser-agent-only-ready: 13.
    - combined ready: 65 / 241.
    - combined blocked: 176.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_application_agent -v`
    - 32 tests OK.
  - Product promise is still not reached. This pass proves that extra DOM-click handling alone does not unlock the remaining pages; the next bounded lever must be a screenshot/visual browser action planner plus strict policy validation and reusable user-clarification capture.
- 2026-05-26 twenty-ninth implementation pass:
  - Started INIT-0112-X with a screenshot-backed browser planner prompt slice:
    - browser-agent model prompts now include screenshot/DOM/action-log/proof-result artifact paths with existence flags;
    - prompts include visible navigation/action candidates gathered during the real browser proof;
    - instructions now require proposed actions to be public-page actions a human could perform, with final submit/account/password/captcha/payment still blocked.
  - Proof artifact:
    - `133_visual_browser_model_plan.json`
  - Model-plan proof result:
    - `llm_executed=false`.
    - detected machine: AMD Ryzen 5 5600X, 31.9 GB RAM, NVIDIA RTX 3070, 8.0 GB VRAM.
    - top recommendations: `qwen3.7-max`, `qwen3.6:35b-a3b`, `qwen3-coder:30b`.
    - clarification questions: 2.
    - generated planner prompts: 12.
    - model outputs: 0.
    - first prompt includes `visual_browser_context` and `screenshot_before`.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_model_agent -v`
    - 5 tests OK.
  - Product promise is still not reached. This creates the input contract for a real visual planner, but it has not yet executed model-selected browser actions or lifted readiness counts.
- 2026-05-26 thirtieth implementation pass:
  - Added a strict policy gate for model-proposed browser actions:
    - parses strict JSON or fenced JSON from the model;
    - accepts reusable `user_question` and explicit `blocked_reason` outputs;
    - accepts only `click`, `open`, or `stop` as browser action types;
    - rejects submit/send actions;
    - rejects selectors that were not observed as visible browser candidates;
    - rejects account/login/password/captcha/payment/privacy/cookie/terms candidates;
    - records the policy decision beside every executed model output in `browser-agent-model-plan`.
  - Proof artifact:
    - `134_visual_browser_model_plan_qwen36_policy_smoke.json`
  - Qwen3.6 smoke result:
    - command used `--model qwen3.6:35b-a3b --prompt-limit 1 --confirm-llm-usage --timeout 900`.
    - elapsed time: about 12 minutes.
    - `llm_executed=true`.
    - prompts: 1.
    - model outputs: 1.
    - output response preview was empty.
    - policy decision: `accepted=false`, `reason=invalid_json`.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_model_agent -v`
    - 9 tests OK.
  - Product promise is still not reached. The local Qwen3.6 planner is currently too slow and did not produce a usable JSON action on the first blocked-flow smoke. The next step must either tighten prompt/output constraints further, compare another current model on the same prompt, or add a browser-action execution loop once a model produces policy-accepted actions.
- 2026-05-26 thirty-first implementation pass:
  - Made model-plan execution resilient to LLM failures:
    - a model exception no longer aborts the command;
    - `model_outputs[]` now includes `response_error` when generation fails;
    - failed model calls produce `policy_decision.accepted=false` with reason `llm_error:<ExceptionType>`.
  - Proof artifact:
    - `135_visual_browser_model_plan_qwen3_8b_policy_smoke.json`
  - Qwen3 8B smoke result:
    - command used `--model qwen3:8b --prompt-limit 1 --confirm-llm-usage --timeout 30`.
    - `llm_executed=true`.
    - model outputs: 1.
    - `response_error.type=TimeoutError`.
    - policy decision: `accepted=false`, `reason=llm_error:TimeoutError`.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_model_agent -v`
    - 10 tests OK.
  - Product promise is still not reached. The next practical lever is prompt compaction and strict JSON-mode/tool-call shaping before running more expensive model comparisons; the current visual prompt is too heavy for quick local loops.
- 2026-05-26 thirty-second implementation pass:
  - Compacted the visual browser planner prompt:
    - removed the raw 40-action payload from the prompt;
    - keeps strict JSON-only instructions;
    - limits visible action candidates to 12;
    - includes only 8 recent browser events;
    - keeps screenshot/DOM/action-log/proof-result artifact paths as visual evidence pointers.
  - Proof artifacts:
    - `136_compact_visual_browser_model_plan.json`
    - `137_compact_visual_browser_model_plan_qwen3_8b_smoke.json`
  - Compact no-LLM model-plan proof:
    - prompts: 12.
    - min prompt size: 2245 characters.
    - max prompt size: 6584 characters.
    - average prompt size: 4741.4 characters.
    - prompts include `recent_browser_events` and strict JSON-only instructions.
  - Qwen3 8B compact smoke result:
    - command used `--model qwen3:8b --prompt-limit 1 --confirm-llm-usage --timeout 180`.
    - `llm_executed=true`.
    - model outputs: 1.
    - `response_error.type=TimeoutError`.
    - policy decision: `accepted=false`, `reason=llm_error:TimeoutError`.
  - Targeted validation:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_browser_model_agent -v`
    - 11 tests OK.
  - Product promise is still not reached. Prompt compaction reduces the planning context to a sane size, but local `qwen3:8b` still timed out. The next step should execute the compact prompt against a stronger/faster hosted or local runtime that can return strict JSON, then wire policy-accepted actions into the browser proof loop.
- 2026-05-25 artifact export added for inspectability:
  - 110 generated CV PDFs exported under `var/proof-packs/serge-molina-industrial-run/generated_cvs_pdf/`.
  - 241 generated cover letters exported under `var/proof-packs/serge-molina-industrial-run/generated_letters_txt/`.
  - Indexes: `21_generated_artifacts_export_index.json` and `21_generated_artifacts_export_index.csv`.
- 2026-05-25 INIT-0112-A/B first implementation pass added:
  - `workflow sendability-audit`
  - `workflow prepare-sendability-targets`
  - deterministic apply-link selection,
  - strict recruiting-email filtering,
  - form-template analysis from fetched apply pages,
  - application cover-letter mapping in fill plans.
- 2026-05-25 full strict preparation attempt did not reach the product promise:
  - Before: 46 dry-run sendable out of 241 draft applications.
  - Full target-preparation attempt found only a small number of evidence-backed targets and exposed additional blockers:
    - required unidentified form fields,
    - missing profile fields on some ATS forms,
    - aggregator pages without usable application forms,
    - repeated external ATS links that require stricter same-job validation.
  - The generated doubtful targets/templates were reset from SQLite after the diagnostic run so the local DB is not left in a misleading state.
  - Current strict audit after reset remains 46 dry-run sendable out of 241 draft applications.
- 2026-05-25 second implementation pass:
  - Hidden React required controls are ignored by form analysis when they are explicitly `aria-hidden` / `tabindex=-1`.
  - Required source-attribution fields such as "Where did you hear about this role?" map to deterministic constant value `FastJobCrawler`.
  - External ATS apply links are rejected unless the target URL matches the source company, preventing RemoteRocketship related-job false positives.
  - Qualified-opening conversion CLI was added and dry-run proof found 26 qualified openings without applications.
  - Latest strict run result:
    - 241 draft applications with letters.
    - 48 dry-run sendable applications.
    - Channels: 47 email, 1 webform.
    - 5 evidence-backed `application_targets`.
    - 4 `form_templates`.
    - 193 blocked applications remain.
    - Product promise is still not reached.
- 2026-05-25 third implementation pass:
  - `workflow prepare-sendability-targets` now supports `--fetcher urllib|crawl4ai|auto`.
  - Crawl4AI adapter now uses a silent logger to avoid Rich/Windows console Unicode crashes.
  - WWR probe with `--fetcher auto` proves browser fetch works but WWR redirects apply actions to account creation.
  - Limit-60 proof result:
    - 19 applications blocked as `account_required`.
    - 24 still `form_analysis_failed`.
    - 3 targets/templates prepared.
    - dry-run sendable after probe: 47 out of 241.
  - This confirms WWR cannot contribute industrial sendability without authenticated session support or a different evidence source for direct company apply links.
- 2026-05-25 fourth implementation pass:
  - WWR public pages were found to expose external company/careers links in some cases.
  - Target ranking now prefers a company-matching external careers/apply URL over WWR account-registration links.
  - Full auto-fetch proof result after external-careers ranking:
    - 241 draft applications with letters scanned.
    - 6 evidence-backed `application_targets`.
    - 5 `form_templates`.
    - 48 dry-run sendable applications.
    - Channels: 47 email, 1 webform.
    - 193 blocked applications remain.
  - External careers links did not produce enough clean forms to materially lift sendability.
  - Product promise is still not reached.
- 2026-05-25 fifth implementation pass:
  - Added `workflow harvest-direct-company-links` for WWR aggregator pages.
  - Added strict direct-link harvesting filters:
    - reject social hosts,
    - reject privacy/terms/candidate privacy URLs,
    - require careers/apply/jobs or known ATS signal,
    - avoid writing ATS/social hosts into `companies.domain`.
  - Added `prepare-sendability-targets` fallback to persisted `companies.careers_url`.
  - Initial permissive harvest was explicitly cleaned:
    - `42_harvest_direct_company_links_full_auto.json`: 37 links found, 35 companies updated, later deemed too permissive.
    - `44_cleanup_previous_direct_link_harvest.json`: 35 `careers_url` values and 35 `domain` values cleared from that run.
  - Strict harvest proof:
    - `45_harvest_direct_company_links_full_auto_strict.json`
    - 146 WWR draft applications scanned.
    - 11 strict direct links found.
    - 10 companies updated.
    - 135 WWR pages still had no acceptable direct company link.
  - Post-harvest preparation proof:
    - `46_prepare_sendability_targets_after_strict_direct_link_harvest.json`
    - 241 draft applications scanned.
    - 50 dry-run sendable applications after audit.
    - Channels: 49 email, 1 webform.
    - 191 blocked applications remain.
  - Product promise is still not reached; the current evidence proves WWR direct-link harvesting alone cannot get from 50 to 160+ sendable applications.
- 2026-05-26 sixth implementation pass:
  - ATS/form-fill mappings were extended conservatively:
    - current country and location now resolve from `user_profile.onsite_zones`,
    - preferred/name fields resolve from `user_profile.full_name`,
    - message fields resolve from persisted `applications.cover_letter_body`,
    - Python/JavaScript/REST/GraphQL proficiency fields resolve from `cv_profile.core_skills`,
    - expected salary text fields resolve to the explicit non-numeric constant `Open to discussion`,
    - EEO self-identification fields resolve to `Decline to self-identify`.
  - Non-learned form templates are refreshed when deterministic mapping rules improve, preventing stale `mapping_json` from keeping old blockers.
  - Proof after first mapping uplift:
    - `49_sendability_audit_after_ats_mapping_uplift.json`
    - 51 dry-run sendable applications.
    - Channels: 49 email, 2 webform.
  - Proof after message/name/skills pattern fix:
    - `55_sendability_audit_after_message_name_pattern_fix.json`
    - 52 dry-run sendable applications.
    - Channels: 49 email, 3 webform.
    - 189 blocked applications remain.
  - Remaining webform blockers are intentionally not auto-filled:
    - GitLab asks whether the candidate previously worked at or consulted for GitLab; local evidence does not prove the answer.
    - UpMetrics/Lever requires opaque custom card responses plus GitHub and LinkedIn URLs; the Serge profile currently has no persisted GitHub/LinkedIn/portfolio URL.
  - Product promise is still not reached; next uplift must create many more evidence-backed targets, not only improve mappings for the few existing webforms.
- 2026-05-26 seventh implementation pass:
  - Direct company-link harvesting was extended beyond WWR to supported aggregators including RemoteRocketship, AIJobs, DataJobs, and LinkedIn-source rows.
  - The first multi-aggregator run was explicitly cleaned because PhantomBuster cookie-policy links passed the earlier filters:
    - `57_harvest_direct_company_links_multi_aggregator_auto.json`
    - `58_cleanup_multi_aggregator_harvest.json`
  - Cookie-policy URLs were added to strict rejection rules before rerunning the harvest.
  - Strict multi-aggregator harvest proof:
    - `59_harvest_direct_company_links_multi_aggregator_strict_auto.json`
    - 241 draft applications scanned.
    - 25 strict direct links found.
    - 23 companies updated.
    - 182 rows still had no direct company link.
    - 34 rows were on unsupported or non-recoverable aggregator contexts.
  - Post-harvest preparation proof:
    - `60_prepare_sendability_targets_after_multi_aggregator_harvest.json`
    - `61_sendability_audit_after_multi_aggregator_harvest.json`
    - application targets increased from 8 to 10.
    - form templates increased from 5 to 7.
    - missing apply URLs dropped only from 187 to 185.
    - dry-run sendable count stayed at 52 out of 241 draft applications.
    - channels stayed at 49 email and 3 webform.
    - 189 applications remain blocked.
  - Blocked webform proof:
    - `62_blocked_webform_targets_after_multi_aggregator_harvest.json`
    - Remaining form blockers are legitimate missing profile or human-knowledge fields, including GitHub/LinkedIn URLs and role-specific custom questions.
  - Product promise is still not reached. The current measured bottleneck is now clearly target URL coverage: 185 draft applications still have no usable apply URL.
- 2026-05-26 eighth implementation pass:
  - Added `workflow recover-apply-urls` for strict source-candidate apply URL recovery.
  - The recovery stage rejects weak or misleading evidence:
    - generic boards and aggregators,
    - social/privacy/cookie URLs,
    - generic token-only company matches such as `tech`, `work`, `startup`, `solutions`, or `systems`,
    - company-name matches that are present only in page metadata but not in URL identity.
  - Dry-run proof showed why strictness is required:
    - `63_recover_apply_urls_from_source_candidates_dry_run.json` exposed false positives such as Ann Arbor for Arbor and Airbus pages for unrelated companies.
    - `64_recover_apply_urls_from_source_candidates_strict_dry_run.json` and `65_recover_apply_urls_from_source_candidates_stricter_dry_run.json` document the tightened filters.
  - Strict persisted recovery proof:
    - `66_recover_apply_urls_from_source_candidates_stricter.json`
    - 241 draft applications scanned.
    - 20 plausible apply/careers URLs recovered.
    - 5 companies updated.
    - 165 applications still had no strict source-candidate match.
  - Preparation proof after recovery:
    - The first full browser-backed preparation attempt timed out and was not counted as validation.
    - `67a_sendability_audit_after_source_candidate_recovery_timeout.json` proves the audit remained unchanged after recovering URLs alone.
    - `67_prepare_sendability_targets_after_source_candidate_recovery_limit70.json` covered the early recovered rows and produced no sendability lift.
    - `69_prepare_sendability_targets_after_source_candidate_recovery_full_urllib.json` scanned all 241 rows with the faster fetcher and still produced no sendability lift.
    - `70_sendability_audit_after_source_candidate_recovery_full_urllib.json` remains at 52 dry-run sendable applications: 49 email and 3 webform.
  - Product promise is still not reached. The local persisted source-candidate corpus does not contain enough clean application endpoints to lift the campaign to several hundred sendable applications.
- 2026-05-26 ninth implementation pass:
  - Added `workflow acquire-company-apply-evidence` for official company/ATS apply evidence acquisition.
  - The command scans draft applications still blocked by `missing_apply_url`, fetches official company domains and known careers URLs, and only accepts direct application endpoints:
    - same official domain with `/apply`, `/application`, `/postuler`, `/candidature`, or equivalent path,
    - or known ATS URLs with a job/application-specific path and company identity match.
  - The first dry-run proof exposed overly broad ATS/job-board roots:
    - `71_acquire_company_apply_evidence_dry_run_urllib.json`
    - Examples rejected by stricter logic include Teamtailor `/jobs`, Personio root, and Ashby company root pages.
  - Strict endpoint dry-run proof:
    - `72_acquire_company_apply_evidence_strict_endpoint_dry_run_urllib.json`
    - 241 draft applications scanned.
    - 0 direct official application endpoints found.
    - 0 application targets created.
    - 175 applications skipped because no official domain is available.
    - 10 applications had a domain/careers context but no direct endpoint.
    - 4 applications were not blocked by `missing_apply_url` and need form/profile resolution instead.
  - Product promise is still not reached. The dominant blocker is now upstream identity/evidence coverage: most blocked companies do not have a verified official domain in the local database.
- 2026-05-26 tenth implementation pass:
  - Added `workflow acquire-official-domains` for strict official-domain recovery from existing `source_candidates`.
  - The workflow rejects:
    - aggregators and job boards,
    - ATS hosts,
    - social hosts,
    - hosted app/doc subdomains such as `*.vercel.app` and `*.gitbook.io`,
    - billing/login/account hosts,
    - weak company-name matches based only on generic tokens such as `cloud`, `data`, `shop`, `talent`, `world`, `hiring`, or `tech`.
  - Domain acquisition proofs:
    - `73_acquire_official_domains_dry_run.json` exposed 14 candidates before final strict filtering.
    - `74_acquire_official_domains_strict_dry_run.json` retained 11 strict domain candidates.
    - `75_acquire_official_domains_strict.json` persisted 11 company domains.
  - Apply evidence rerun after domain acquisition:
    - `76_acquire_company_apply_evidence_after_official_domains_dry_run_urllib.json`
    - 3 official direct application URLs found, all for Toptal.
    - `78_acquire_company_apply_evidence_after_official_domains_urllib.json` persisted 3 application targets.
  - Audit after persistence:
    - `79_sendability_audit_after_company_apply_evidence_persist.json`
    - application targets increased from 10 to 13.
    - `missing_apply_url` decreased from 185 to 182.
    - 3 new blockers are now `missing_form_template`.
    - dry-run sendable count stayed at 52.
  - Existing-target template analysis was added so `prepare-sendability-targets` can analyze apply URLs already attached to applications.
  - Preparation proof:
    - `80_prepare_sendability_targets_after_existing_target_analysis_urllib.json`
    - `81_sendability_audit_after_existing_target_analysis.json`
    - the 3 Toptal URLs still did not produce usable templates; sendability remains 52.
  - Product promise is still not reached. Existing local evidence can recover only a small number of official domains and does not lift the dry-run sendable count.

## Follow-up notes

- If target harvesting cannot lift sendability above 80 percent, open a separate ATS parser/adapters item for the top blocked platforms found in the blocker histogram.
- If too many openings are rejected by geography despite remote relevance, open a separate qualification-profile tuning item. Do not hide this inside sendability.
- Next ultra-priority work must focus on ATS-specific target extraction and fill-plan completeness, not more draft generation:
  - replace template-first webform readiness with a browser application agent proof harness;
  - count applications as browser-agent-ready when the browser reaches a pre-submit filled state with evidence, even if no reusable static template exists;
  - keep real external submission behind explicit consent and audit;
  - parse same-job apply endpoints for AIJobs/Greenhouse/Lever without selecting related jobs,
  - handle required unknown ATS fields conservatively,
  - add profile completion requirements for missing required fields,
  - only count webform-ready when dispatcher preflight is clean.
  - add a Crawl4AI/browser-backed WWR adapter: current HTTP fetches receive 403, and WWR represents 146 draft applications plus all 26 qualified openings without applications.
  - WWR adapter must include authenticated storage state/session support or treat WWR as a non-sendable discovery source only; unauthenticated browser access still lands on account creation for apply actions.
  - External careers links from WWR should be harvested as company intelligence, but they do not replace authenticated apply access unless the downstream company page exposes a deterministic application form.
  - Direct ATS links harvested from WWR are now the next measurable lever, but they require ATS-native parsers/fill-plan coverage before they can count as sendable.
  - Profile completion is now a measurable blocker for some ATS forms: missing GitHub/LinkedIn/portfolio data prevents otherwise valid webforms from becoming preflight-clean.
  - generate letters for converted qualified openings only after their targets are harvestable, otherwise the draft count grows without improving sendability.
  - The next highest-volume lever is strict apply URL recovery for the 185 `missing_apply_url` draft applications; rough source-candidate matching produced many false positives and must not be persisted without stricter company identity checks.
  - Source-candidate recovery is now implemented and measured; it recovered a small number of URLs but did not improve sendability. The next bounded lever must add new evidence acquisition, not re-rank the current local corpus:
    - authenticated or session-backed aggregator apply extraction for WWR/LinkedIn/AIJobs where legally and operationally allowed,
    - direct company web search/crawl for missing companies,
    - or product-level profile completion plus ATS-specific adapters for the existing blocked forms.
  - Company apply evidence acquisition is now implemented and measured; it proves the current database lacks official domains for 175 blocked draft applications. The next bounded lever is official domain acquisition, then a rerun of INIT-0112-I.
  - Official-domain acquisition from local evidence is now implemented and measured; it recovered 11 domains and 3 apply URLs, but no additional sendable applications. The next bounded lever requires external official-domain discovery with explicit network consent or authenticated aggregator extraction.
  - Browser-agent proof is now implemented for a single real application target. The next bounded lever is batch execution plus strict readiness integration so several hundred targets can be counted only when browser evidence proves a safe pre-submit state.
  - Browser-agent batch proof is now implemented and measured. The next bounded lever is advanced browser field interaction plus profile-completion blockers, then broader target acquisition; otherwise the system remains limited by only 10 browser-proofable apply URLs and many required visible fields that cannot yet be answered safely.
  - Browser field interaction now resolves safe select/location/EEO/GitHub cases, but the ready count remains 1/10. Next work must either complete the profile links and rerun proofs, or acquire many more browser-proofable apply URLs; otherwise the product promise cannot move toward several hundred ready applications.
  - Browser-proof target expansion increased target coverage from 10 to 40, and controlled browser navigation reached 21 navigation actions with 3 ready proofs. The next implementation must add ATS-specific dynamic step handling and explicit profile completion for Serge Molina before the ready count can move toward several hundred applications.
  - A stronger model may be required for human-like browser operation, but it must be introduced through an evaluation harness, not by swapping defaults blindly. The proof pack needs side-by-side results on the same blocked flows.
  - Missing user information must become an explicit product loop:
    - collect precise questions from blockers,
    - ask the user once,
    - persist answers in the local SQLite source of truth,
    - reuse answers across all compatible applications,
    - keep unanswered sensitive/custom questions blocked instead of inventing facts.
  - INIT-0112-R first slice is implemented as a proof-pack planning/evaluation command. The remaining product work is persistence of clarification answers and model comparison at larger sample size.
  - JavaScript-clickable target discovery is implemented and measured; it did not lift combined readiness beyond 65/241. The next step is a genuine visual browser action planner that can reason over screenshots and visible UI candidates, still with no account creation, captcha bypass, or real submit.
  - The first INIT-0112-X slice now exposes screenshot-backed prompt context. The next implementation must parse/validate model JSON actions, execute only policy-safe actions in the browser, and rerun the same blocked pages to measure readiness uplift.
  - Model action policy validation is implemented and measured. The first Qwen3.6 smoke produced an empty invalid response, so no browser action was executed. The next bounded lever is model comparison or prompt tightening until policy-accepted actions exist, then execution in the browser proof harness.
  - LLM error handling is now proof-pack safe. Both tested local model calls failed to produce an executable action (`qwen3.6:35b-a3b` empty invalid response; `qwen3:8b` timeout under a short guard), so the next step should reduce prompt size and force a smaller strict action schema before another model run.
  - Compact prompt shaping is implemented and measured. The local 8B model still timed out at 180 seconds, which points away from more prompt-only tuning and toward either a better model/runtime for browser planning or a direct deterministic platform strategy for the remaining blockers.
