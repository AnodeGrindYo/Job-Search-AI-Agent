# FastJobCrawler — Exhaustive Usage Flowchart

> Generated from `src/app/cli/main.py` and `src/app/server/routes/`.  
> API base URL: `http://127.0.0.1:8420/api/v1`  
> CLI entrypoint: `fastjobcrawler [--root-dir PATH] <resource> <subcommand> [args]`

---

## CLI — Overview

```mermaid
graph LR
    CLI["fastjobcrawler\n[--root-dir PATH]"]

    CLI --> serve["serve"]
    CLI --> config["config"]
    CLI --> db["db"]
    CLI --> crawl["crawl"]
    CLI --> sources["sources"]
    CLI --> openings["openings"]
    CLI --> companies["companies"]
    CLI --> applications["applications"]
    CLI --> workflow["workflow"]
    CLI --> reporting["reporting"]
    CLI --> ghskills["github-skills"]
    CLI --> profile["profile"]

    serve --> srv_run["Start FastAPI server\n--host  --port"]

    config --> cfg_show["show\nPrint resolved config"]

    db --> db_init["init\nCreate SQLite DB"]
```

---

## CLI — crawl

```mermaid
graph LR
    crawl["crawl"]

    crawl --> execute["execute-crawl4ai\nReal Crawl4AI execution\n+ CrawlTargetSelection\n[--generated-at]"]
    crawl --> run["run\nMulti-source crawl\n+ CrawlTargetSelection\n[--page-limit]\n[--links-per-page-limit]"]
    crawl --> run_stub["run-stub\nMetadata stub\n+ CrawlTargetSelection\n[--generated-at]"]
    crawl --> task_req["task-requests\nPer-source metadata\n+ CrawlTargetSelection\n[--generated-at]"]
    crawl --> dispatch["dispatch-stub\nDispatch decisions\n+ CrawlTargetSelection\n[--generated-at]"]

    CTS["CrawlTargetSelection\n--source-id\n--source-name\n--source-type\n--root-url\n--status\n--access-mode\n--crawl-priority\n--target-scope"]

    execute --> CTS
    run --> CTS
    run_stub --> CTS
    task_req --> CTS
    dispatch --> CTS
```

---

## CLI — sources

```mermaid
graph TD
    sources["sources"]

    sources --> s_seed["seed\nRegister curated sources"]
    sources --> s_list["list\n[--source-type] [--status]\n[--access-mode] [--brief] [--sites]"]
    sources --> s_select["select\n+ CrawlTargetSelection\nDry-run selection"]
    sources --> s_prepare["prepare-run\n+ CrawlTargetSelection\n[--generated-at]"]
    sources --> s_inspect["inspect\n--source-id | --source-name *\n[--source-type] [--root-url]"]
    sources --> s_readiness["readiness\n[--source-type] [--status]\n[--access-mode] [--summary-only]"]
    sources --> s_override["planning-override"]
    sources --> s_disc_cand["discover-candidates\nRun bounded seed discovery"]
    sources --> s_list_cand["list-candidates\n[--source-type-candidate]\n[--promotable-only] [--domain]\n[--min-confidence] [--review-status]\n[--discovery-session-id] [--limit]"]
    sources --> s_insp_cand["inspect-candidate\n--candidate-id *"]
    sources --> s_prom_one["promote-candidate\n--candidate-id *"]
    sources --> s_prom_bulk["promote-candidates\n[--min-confidence] [--min-llm-score]\n[--source-type-candidate] [--limit]\n[--dry-run]"]
    sources --> s_catalog["catalog-summary"]
    sources --> s_coverage["coverage-report\n[--format json|table]"]
    sources --> s_disc_active["discover-active\nLLM-driven web search\n[--limit-queries] [--min-relevance]\n[--delay] [--dry-run] [--verbose]"]
    sources --> s_harvest["harvest-discovery\n[--seed-url] [--source-id]\n[--source-name] [--limit-sources]\n[--limit-pages] [--limit-links-per-page]\n[--min-confidence] [--dry-run]"]
    sources --> s_expand["expand-registry\nRegistry-wide expansion\n+ CrawlTargetSelection filters\n[--limit-sources] [--limit-pages-per-source]\n[--min-confidence] [--only-job-board]\n[--only-company-careers] [--dry-run]\n[--skip-existing-root-urls]"]

    s_override --> ov_set["set\n--source-id * --payload *"]
    s_override --> ov_clear["clear\n--source-id *"]
```

---

## CLI — openings

```mermaid
graph LR
    openings["openings"]

    openings --> o_list["list\n[--company] [--source-id]\n[--source-name] [--normalized-title]\n[--remote-type] [--location]\n[--min-score] [--status]\n[--limit] [--order score_desc|score_asc|recent]"]
    openings --> o_inspect["inspect\n--opening-id *"]
    openings --> o_export["export\n--format * --output *\n[--company] [--source-name]\n[--remote-type] [--min-score] [--limit]"]
    openings --> o_export_sheets["export-sheets\n--spreadsheet-id *\n[--worksheet-name]\n[filters same as export]"]
    openings --> o_sync["sync-sheet\n--spreadsheet-id *\n[--worksheet-name]\n[filters same as export]"]
```

---

## CLI — companies

```mermaid
graph TD
    companies["companies"]

    companies --> c_list["list\n[--canonical-name] [--limit]"]
    companies --> c_inspect["inspect\n--company-id *"]
    companies --> c_update["update\n--company-id *\n[all COMPANY_COLUMNS fields]"]
    companies --> c_upsert["upsert\n--name * --canonical-name *\n[--domain] [--headquarters-city]\n[--has-toulouse-presence]\n[--careers-url] [--notes]\n[--company-type] [--sector] [--size-band]"]
    companies --> c_import["import-csv\n--csv-file *\n[--name-column] [--city-column]\n[--type-column] [--url-column]\n[--default-city] [--default-type]\n[--skip-sources]"]
    companies --> c_sync_open["sync-from-openings\nBackfill from openings"]
    companies --> c_build_intel["build-intelligence\n[--company-id] [--canonical-name]\n[--only-missing] [--limit]"]
    companies --> c_harvest["harvest-intelligence\n[--company-id] [--canonical-name]\n[--only-missing] [--limit]\n[--max-pages-per-company]\n[--include-opening-urls]\n[--include-source-urls] [--dry-run]"]
    companies --> c_sync_sheet["sync-sheet\n--spreadsheet-id *\n[--worksheet-name]\n[--company-type]\n[--has-toulouse-presence] [--limit]"]
    companies --> c_shortlist["shortlist-export\n--format * --output *\n[--canonical-name] [--company-type]\n[--sector] [--headquarters-city]\n[--has-toulouse-presence]\n[--min-fit-score] [--min-priority-score]\n[--only-without-application]\n[--only-with-openings] [--limit]"]
```

---

## CLI — applications

```mermaid
graph TD
    applications["applications"]

    applications --> a_upsert["upsert\n[--opening-id] [--company-id]\n[--status] [--application-date]\n[--channel] [--notes]"]
    applications --> a_list["list\n[--status] [--company-id]\n[--opening-id] [--limit]"]
    applications --> a_inspect["inspect\n--application-id *"]
    applications --> a_update["update\n--application-id *\n[--status] [--application-date]\n[--channel] [--notes]"]
    applications --> a_export["export\n--format * --output *\n[--status] [--company-id]\n[--opening-id] [--limit]"]
    applications --> a_export_sheets["export-sheets\n--spreadsheet-id *\n[--worksheet-name]\n[filters same as export]"]
    applications --> a_sync["sync-sheet\n--spreadsheet-id *\n[--worksheet-name]\n[filters same as export]"]
    applications --> a_create_open["create-from-opening\n--opening-id * --status *\n[--notes] [--channel]\n[--application-date]"]
    applications --> a_create_co["create-from-company\n--company-id * --status *\n[--notes] [--channel]\n[--application-date]"]
    applications --> a_mark_sync["mark-status-and-sync\n--application-id * --status *\n--spreadsheet-id *\n[--worksheet-name]\n[--notes] [--channel]"]
    applications --> a_shortlist["shortlist-export\n--format * --output *\n[--status] [--company-id]\n[--opening-id] [--channel]\n[--limit] [--include-notes]"]
```

---

## CLI — workflow

```mermaid
graph TD
    workflow["workflow"]

    workflow --> w_refresh["refresh-to-sheets\n--spreadsheet-id *\n[--openings-worksheet]\n[--applications-worksheet]\n+ CrawlTargetSelection\n[--company] [--remote-type]\n[--min-score] [--limit]"]
    workflow --> w_co_sheet["company-to-sheet\n--company-id * --spreadsheet-id *\n--status *\n[--applications-worksheet]\n[--openings-worksheet]\n[--notes] [--channel]\n[--application-date] [--sync-openings]"]
    workflow --> w_op_sheet["opening-to-sheet\n--opening-id * --spreadsheet-id *\n--status *\n[--applications-worksheet]\n[--openings-worksheet]\n[--notes] [--channel]\n[--application-date] [--sync-openings]"]
    workflow --> w_proof["build-proof-tracker\n--spreadsheet-id *\n[--worksheet-name]\n[--source-limit] [--candidate-limit]\n[--company-limit] [--page-limit]\n[--links-per-page-limit]\n[--min-confidence]\n[--only-missing-company-intelligence]\n[--only-missing-company-evidence]\n[--dry-run]"]
    workflow --> w_recurring["recurring-proof-run\n--spreadsheet-id *\n[--iterations] [--interval-seconds]\n[same limits as build-proof-tracker]\n[--continue-on-error]"]
    workflow --> w_list_runs["list-runs\n[--workflow-name] [--status] [--limit]"]
    workflow --> w_inspect_run["inspect-run\n--run-id *"]
    workflow --> w_run_cont["run-continuously\n[--once] [--max-cycles]\n[--sleep-seconds]\n[--continue-on-error] [--dry-run]\n[--spreadsheet-id] [--worksheet-name]\n[--max-sources-expand]\n[--max-candidate-promotions]\n[--max-sources-crawl]\n[--max-cv-generations]\n[--max-companies-harvest]\n[--max-companies-intelligence]\n[--max-motivation-letters]\n[--max-letters-per-cycle]\n[--max-auto-applications]"]
    workflow --> w_stop["stop-worker"]
    workflow --> w_autopilot["autopilot\n[same args as run-continuously]\n[--verbose]"]
    workflow --> w_stop_auto["stop-autopilot"]
    workflow --> w_gen_letters["generate-letters\n[--limit] [--dry-run] [--model]"]
    workflow --> w_conv_pdf["convert-letters-pdf\nMarkdown → PDF"]
    workflow --> w_screenshot["screenshot-emails\n--csv *\n[--output-dir]\n[--sender-name] [--sender-email]\n[--sender-title] [--sender-city]\n[--cv-filename] [--limit]"]
```

---

## CLI — reporting

```mermaid
graph LR
    reporting["reporting"]

    reporting --> r_export["master-tracker-export\n--format * --output *\n[--company-id] [--canonical-name]\n[--status] [--row-type]\n[--only-actionable]\n[--only-needs-review] [--limit]"]
    reporting --> r_sync["master-tracker-sync-sheet\n--spreadsheet-id *\n[--worksheet-name]\n[same filters as export]"]
    reporting --> r_proof["build-proof-pack\n--output-dir *\n[same filters as export]\n[--include-json] [--include-csv]"]
    reporting --> r_init["init-sheet\n[--spreadsheet-id]\n[--title] [--worksheet-name]"]
```

---

## CLI — github-skills and profile

```mermaid
graph LR
    ghskills["github-skills"]
    ghskills --> gs_extract["extract\n[--username] [--max-repos]"]
    ghskills --> gs_show["show\n[--format table|json]"]
    ghskills --> gs_sync["sync-profile\n[--username]"]

    profile["profile"]
    profile --> p_import["import-cv\nfile *\n[--force] [--model]"]
    profile --> p_enrich["enrich-skills\n[--max-questions] [--model]"]
    profile --> p_diplomas["research-diplomas\n[--model]"]
```

---

## API Routes — Health & Settings

```mermaid
graph LR
    API["GET /api/v1/health\nLiveness check"]
    SETTINGS["GET /api/v1/settings\nResolved runtime settings"]
```

---

## API Routes — Openings

```mermaid
graph LR
    O_LIST["GET /openings\n?company_id &remote_type &contract_type\n&min_relevance &status &search\n&sort &order &limit &offset"]
    O_GET["GET /openings/{opening_id}\nOpening detail + applications_count"]
```

---

## API Routes — Applications

```mermaid
graph TD
    A_LIST["GET /applications\n?status &company_id &opening_id\n&limit &offset &sort &order"]
    A_GET["GET /applications/{id}"]
    A_CREATE["POST /applications\nbody: opening_id? company_id?\nstatus application_date? channel? notes?"]
    A_PATCH["PATCH /applications/{id}\nbody: status? application_date?\nchannel? notes?"]
    A_LETTER["PUT /applications/{id}/letter\nbody: letter content"]
    A_SEND["POST /applications/{id}/send\nAuto-send email application"]
    A_FOLLOWUP["POST /applications/{id}/followup\nbody: follow-up details"]
```

---

## API Routes — Companies

```mermaid
graph TD
    C_LIST["GET /companies\n?canonical_name &limit &offset\n&company_type &has_toulouse_presence\n&sort &order"]
    C_GET["GET /companies/{id}"]
    C_UPDATE["PUT /companies/{id}\nbody: partial company fields"]
    C_INTEL["GET /companies/{id}/intelligence"]
    C_RECRAWL["POST /companies/{id}/recrawl"]
    C_OPENINGS["GET /companies/{id}/openings"]
    C_APPS["GET /companies/{id}/applications"]
    C_IMPORT["POST /companies/import\nbody: CSV data"]
    C_SYNC_OPEN["POST /companies/sync-from-openings"]
    C_BUILD_INTEL["POST /companies/batch/build-intelligence\nbody: company_id? canonical_name?\nonly_missing? limit?"]
    C_HARVEST["POST /companies/batch/harvest-intelligence\nbody: company_id? canonical_name?\nonly_missing? limit?\nmax_pages_per_company?\ninclude_opening_urls? include_source_urls?\ndry_run?"]
```

---

## API Routes — Sources & Candidates

```mermaid
graph TD
    S_LIST["GET /sources\n?source_type &status &access_mode\n&limit &offset"]
    S_GET["GET /sources/{source_id}"]
    S_CREATE["POST /sources\nbody: source definition"]
    S_UPDATE["PUT /sources/{source_id}\nbody: full update"]
    S_STATUS["PATCH /sources/{source_id}/status\nbody: new status"]
    S_CRAWL["POST /sources/{source_id}/crawl\nTrigger single-source crawl"]
    S_PLAN_SET["PUT /sources/{source_id}/planning\nbody: planning override payload"]
    S_PLAN_DEL["DELETE /sources/{source_id}/planning\nClear planning override"]

    CAND_LIST["GET /candidates\n?source_type_candidate &promotable_only\n&domain &min_confidence\n&review_status &discovery_session_id\n&limit &offset"]
    CAND_GET["GET /candidates/{candidate_id}"]
    CAND_REVIEW["PATCH /candidates/{candidate_id}/review\nbody: review_status"]
    CAND_PROMOTE["POST /candidates/{candidate_id}/promote"]
    CAND_BULK["POST /candidates/bulk-promote\nbody: filters + limits"]
```

---

## API Routes — Admin Sources

```mermaid
graph LR
    AS_SEED["POST /admin/sources/seed\nRegister curated sources"]
    AS_READY["GET /admin/sources/readiness\n?source_type &status &access_mode\n&summary_only"]
    AS_COVERAGE["GET /admin/sources/coverage-report"]
    AS_CATALOG["GET /admin/sources/catalog-summary"]
    AS_CRAWL["POST /admin/sources/crawl-run\nbody: source selection\n+ page/links limits"]
    AS_EXPAND["POST /admin/sources/expand-registry\nbody: source filters\n+ limits + options"]
    AS_HARVEST["POST /admin/sources/harvest-discovery\nbody: seed_urls source_ids source_names\nlimits + options"]
    AS_DISCOVER["POST /admin/sources/discover-active\nbody: limit_queries min_relevance\ndelay dry_run verbose"]
```

---

## API Routes — Admin Reporting

```mermaid
graph TD
    AR_APPS["GET /admin/exports/applications\n?status &company_id &opening_id\n&limit &format"]
    AR_APPS_SHORT["GET /admin/exports/applications/shortlist\n?status &channel &company_id\n&opening_id &limit &include_notes &format"]
    AR_OPENS["GET /admin/exports/openings\n?company &source_name &remote_type\n&min_score &limit &format"]
    AR_CO_SHORT["GET /admin/exports/companies/shortlist\n?canonical_name &company_type &sector\n&headquarters_city &has_toulouse_presence\n&min_fit_score &min_priority_score\n&only_without_application\n&only_with_openings &limit &include_notes &format"]
    AR_TRACKER["GET /admin/reporting/master-tracker\n?company_id &canonical_name &status\n&row_type &only_actionable\n&only_needs_review &limit &format"]
    AR_PROOF["POST /admin/reporting/proof-pack\nbody: output_dir + filters"]
    AR_SHEETS["POST /admin/sheets/{projection}/sync\nbody: spreadsheet_id worksheet_name\n+ projection-specific filters"]
    AR_INIT["POST /admin/sheets/init\nbody: spreadsheet_id? title?\nworksheet_name?"]
```

---

## API Routes — Profile & Qualification

```mermaid
graph TD
    P_GET["GET /profile"]
    P_UPDATE["PUT /profile\nbody: profile fields"]
    P_SKILL_GAPS["GET /profile/skill-gaps"]
    P_IMPORT_CV["POST /profile/import-cv\nbody: cv_text force? model?"]
    P_IMPORT_FILE["POST /profile/import-cv-file\nbody: multipart file upload"]
    P_DIPLOMAS["POST /profile/research-diplomas\nbody: model?"]

    Q_QUEUE["GET /qualification/queue"]
    Q_MATCHED["GET /qualification/matched"]
    Q_REJECTED["GET /qualification/rejected"]
    Q_SUMMARY["GET /qualification/summary"]
    Q_STATS["GET /qualification/stats"]
    Q_RUN["POST /qualification/run\nbody: limit? model?"]
```

---

## API Routes — CV

```mermaid
graph LR
    CV_PROFILE["GET /cv/profile"]
    CV_UPDATE["PUT /cv/profile\nbody: profile fields"]
    CV_GEN["POST /cv/generate\nbody: model? opening_id? company_id?"]
    CV_DOCS["GET /cv/documents"]
    CV_PDF["GET /cv/documents/{cv_document_id}/pdf\nDownload rendered PDF"]
```

---

## API Routes — GitHub Skills

```mermaid
graph LR
    GH_TOKEN["PUT /github/token\nbody: github_token"]
    GH_EXTRACT["POST /github/extract\nbody: username? max_repos?"]
    GH_SKILLS["GET /github/skills"]
    GH_REPOS["GET /github/repos"]
    GH_STATUS["GET /github/status"]
```

---

## API Routes — Workflow Engine

```mermaid
graph TD
    WF_STATUS["GET /workflow/status"]
    WF_START["POST /workflow/start\nbody: cycle config params"]
    WF_STOP["POST /workflow/stop"]
    WF_PAUSE["POST /workflow/pause"]
    WF_RESUME["POST /workflow/resume"]
    WF_STEP["POST /workflow/step\nbody: step config"]
    WF_RUNS["GET /workflow/runs\n?workflow_name &status &limit"]
    WF_LATEST["GET /workflow/runs/latest"]
    WF_RUN_GET["GET /workflow/runs/{workflow_run_id}"]
```

---

## API Routes — Workflow Composite & Artifacts

```mermaid
graph LR
    WC_CO["POST /workflow/composite/company-to-sheet\nbody: company_id spreadsheet_id status\noptions + worksheet names"]
    WC_OP["POST /workflow/composite/opening-to-sheet\nbody: opening_id spreadsheet_id status\noptions + worksheet names"]
    WC_REFRESH["POST /workflow/composite/refresh-to-sheets\nbody: spreadsheet_id + filters\n+ worksheet names"]
    WA_LETTERS["POST /workflow/artifacts/generate-letters\nbody: limit? dry_run? model?"]
    WA_PDF["POST /workflow/artifacts/convert-letters-pdf\nMarkdown → PDF batch conversion"]
```

---

## API Routes — Dashboard & Analytics

```mermaid
graph LR
    DASH["GET /dashboard\nAggregated KPIs"]
    AN_DISC["GET /analytics/discovery\nSource discovery stats"]
    AN_MON["GET /analytics/discovery-monitoring\nCrawl health monitoring"]
    AN_PIPE["GET /analytics/pipeline\nFull pipeline metrics"]
    AN_SRC["GET /analytics/sources\nSource-level analytics"]
    AN_FUNNEL["GET /analytics/funnel\nApplication funnel"]
    AN_MACH["GET /analytics/machine\nAutopilot machine status"]
```

---

## API Routes — Interview

```mermaid
graph TD
    IV_UPCOMING["GET /interview/upcoming"]
    IV_SCHEDULE["POST /interview/schedule\nbody: application_id date time type"]
    IV_TECH["GET /interview/techniques"]
    IV_TECH_GET["GET /interview/techniques/{technique_id}"]
    IV_GET["GET /interview/{session_id}"]
    IV_BRIEF["GET /interview/{session_id}/company-brief"]
    IV_SALARY["POST /interview/{session_id}/salary-prep"]
    IV_SIM_START["POST /interview/{session_id}/simulate"]
    IV_SIM_RESP["POST /interview/{session_id}/simulate/respond"]
    IV_SIM_FB["GET /interview/{session_id}/simulate/feedback"]
```

---

## API Routes — Learning, Forms, Onboarding, Game

```mermaid
graph TD
    subgraph Learning
        L_SUMMARY["GET /learning/feedback/summary"]
        L_LIST["GET /learning/feedback\n?limit &offset"]
        L_POST["POST /learning/feedback\nbody: feedback data"]
    end

    subgraph Forms
        F_KNOWN["GET /forms/known\nKnown ATS form types"]
        F_ANALYZE["POST /forms/analyze\nbody: url or form content"]
        F_FILL["POST /forms/fill-plan\nbody: form data + profile"]
    end

    subgraph Onboarding
        ON_STEP["POST /onboarding/step/{step}\nbody: step payload"]
        ON_PROGRESS["GET /onboarding/progress"]
        ON_COMPLETE["PUT /onboarding/complete"]
    end

    subgraph Game
        G_SESSION_GET["GET /game/session"]
        G_SESSION_PUT["PUT /game/session"]
        G_CONSENT_GET["GET /game/consent"]
        G_CONSENT_PUT["PUT /game/consent"]
        G_SCAN["POST /game/commands/scan"]
        G_QUALIFY["POST /game/commands/qualify"]
        G_DRAFTS["POST /game/commands/build-drafts"]
        G_PAUSE["POST /game/commands/pause"]
        G_RESUME["POST /game/commands/resume"]
        G_STATE["GET /game/state"]
    end
```

---

## WebSocket

```mermaid
graph LR
    WS["WS /ws\nBidirectional event stream"]
    WS --> WS_READY["server → connection.ready\nbody: channels list"]
    WS --> WS_SUBSCRIBE["client → subscribe\nbody: channel name"]
    WS --> WS_EVENTS["server → domain events\ncrawl.progress, workflow.step,\napplication.updated, ..."]
    WS --> WS_ERR["server → error\nINVALID_JSON | INVALID_MESSAGE\n| UNKNOWN_CHANNEL"]
```

---

## End-to-End Data Flow

```mermaid
flowchart TD
    SEED["Seed sources\nfastjobcrawler sources seed\nor POST /admin/sources/seed"]
    EXPAND["Expand registry\nfastjobcrawler sources expand-registry\nor POST /admin/sources/expand-registry"]
    DISCOVER["Discover candidates\nfastjobcrawler sources discover-active\nor POST /admin/sources/discover-active"]
    PROMOTE["Promote candidates\nfastjobcrawler sources promote-candidates\nor POST /candidates/bulk-promote"]
    CRAWL["Crawl openings\nfastjobcrawler crawl run\nor POST /admin/sources/crawl-run"]
    HARVEST_CO["Harvest company evidence\nfastjobcrawler companies harvest-intelligence\nor POST /companies/batch/harvest-intelligence"]
    BUILD_INTEL["Build company intelligence\nfastjobcrawler companies build-intelligence\nor POST /companies/batch/build-intelligence"]
    QUALIFY["Qualify openings\nfastjobcrawler profile enrich-skills\nor POST /qualification/run"]
    GEN_CV["Generate CV\nPOST /cv/generate"]
    GEN_LETTERS["Generate letters\nfastjobcrawler workflow generate-letters\nor POST /workflow/artifacts/generate-letters"]
    APPLY["Create applications\nfastjobcrawler applications create-from-opening\nor POST /applications"]
    SEND["Send application\nPOST /applications/{id}/send"]
    SYNC["Sync to Google Sheets\nfastjobcrawler reporting master-tracker-sync-sheet\nor POST /admin/sheets/{projection}/sync"]
    TRACK["Track & follow up\nGET /applications, POST /applications/{id}/followup"]

    SEED --> EXPAND
    EXPAND --> DISCOVER
    DISCOVER --> PROMOTE
    PROMOTE --> CRAWL
    CRAWL --> HARVEST_CO
    HARVEST_CO --> BUILD_INTEL
    BUILD_INTEL --> QUALIFY
    QUALIFY --> GEN_CV
    GEN_CV --> GEN_LETTERS
    GEN_LETTERS --> APPLY
    APPLY --> SEND
    SEND --> TRACK
    TRACK --> SYNC
    SYNC --> TRACK

    AUTOPILOT["workflow autopilot\nworkflow run-continuously\nRunning the full loop automatically"]
    AUTOPILOT -.->|"orchestrates"| SEED
    AUTOPILOT -.->|"orchestrates"| EXPAND
    AUTOPILOT -.->|"orchestrates"| CRAWL
    AUTOPILOT -.->|"orchestrates"| GEN_LETTERS
    AUTOPILOT -.->|"orchestrates"| SYNC
```
