# 19 - Phase 10 RPG Maker MZ product interface blueprint

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | Product interface blueprint |
| Status | Locked by INIT-0103-A |
| Track | RPG Maker MZ agentic command-center |
| Implementation scope | None |

This document is the corrected product-interface authority for the RPG Maker MZ
prototype lane. It replaces the earlier manual job-search framing with an
industrial command-center model.

FastJobCrawler is not a one-application-at-a-time job-search game. It is an
agentic automation machine for campaigns, batches, policies, agents, exception
queues, pipeline metrics, learning, and proof packs.

This item is docs/tracking only. It does not create RPG Maker maps, game
runtime files, assets, plugins, workflow routes, or product code.

## 2. Core rule

The normal player flow must never require manual validation of hundreds of
applications one by one.

Individual inspection is allowed only for:

- exceptions;
- ambiguity;
- risk;
- blocked preflights;
- high-value targets;
- consent-sensitive operations;
- policy conflicts;
- debugging or audit.

The primary flow is:

```text
doctrine -> campaign -> dry-run -> risk/volume summary -> supervised run
  -> pipeline and agent monitoring -> batch exception review
  -> policy tuning -> learning/proofs/archive
```

## 3. Primary gameplay units

| Unit | Product meaning | UI treatment | Normal action |
|------|-----------------|--------------|---------------|
| Doctrine | Durable strategic rule set | Strategy console, presets, thresholds | choose/edit policy |
| Campaign | Bounded industrial operation | Campaign control surface | dry-run, launch, pause, resume |
| Batch | Group of similar work items | Batch cards and counters | apply rule, rerun, escalate |
| Policy | Automation constraint | sliders, toggles, rule cards | tune threshold |
| Threshold | Numeric decision boundary | visible limits and risk bands | adjust safely |
| Agent | Autonomous capability | status board and queue size | inspect workload |
| Pipeline stage | Transformation step | floor lane/counter | inspect bottleneck |
| Exception queue | Human-judgment work | grouped queue by reason/severity | resolve batch |
| Risk level | Consent and quality boundary | warning/blocked state | preview or route to safety |
| Proof pack | Evidence output | archive console | generate/export stub or real later |

The job offer and the application are secondary detail records. They may appear
inside drill-downs, samples, audits, and exceptions, but they are not the
primary unit of play.

## 4. Command-center rooms

| Room | Player question | Primary interactable | API/workflow source | Handoff |
|------|-----------------|----------------------|---------------------|---------|
| Lobby / Status Hall | Is the machine safe, ready, and running? | Status Hall Board | `/game/session`, `/game/state`, `/workflow/status` | INIT-0104, INIT-0106 |
| Strategy Room | What should the machine optimize for? | Strategy Doctrine Console | profile/settings/workflow payloads | INIT-0104, INIT-0107 |
| Campaign Control Room | What campaign should run, and in which mode? | Campaign Builder + Dry Run Console | workflow start/step, `/game/commands/*` | INIT-0104, INIT-0107, INIT-0109 |
| Agent Operations Room | Which autonomous capability is blocked or overloaded? | Agent Status Board | workflow steps and queue summaries | INIT-0105, INIT-0106 |
| Pipeline Floor | Where is throughput moving or blocked? | Pipeline Throughput Board | workflow budgets and counters | INIT-0104, INIT-0106 |
| Exception Review Room | What needs human judgment? | Exception Queue Console | preflight/learning/application groups | INIT-0106, INIT-0109 |
| Observability Room | What works, fails, or should change? | Learning Feedback Board | dashboard, analytics, learning feedback | INIT-0106, INIT-0110 |
| Proof Archive | What can be proven or exported? | Proof Pack Console | proof-pack/reporting/Sheets concepts | INIT-0107, INIT-0109 |
| Consent and Safety Room | Which real-world powers are enabled? | Consent Gate Console | `/game/consent`, settings | INIT-0106, INIT-0107 |

No room may be centered on a quest board, CV forge, or single application send
loop. Those concepts can exist only as detail surfaces inside campaign,
exception, or proof workflows.

## 5. Required interactables

| Interactable | Purpose | Minimum states | Effect rule |
|--------------|---------|----------------|-------------|
| Strategy Doctrine Console | Select strategy preset and thresholds | empty, preset, changed | local/stub until mapped |
| Campaign Builder Console | Compose campaign budgets and mode | draft, dry-run-ready, blocked | no external effect |
| Launch Dry Run Console | Simulate campaign volume/risk | ready, running, complete, failed | safe placeholder or dry-run only |
| Launch Real Campaign Console | Show real-run gate | locked, preflight, consent-required | disabled until explicit consent path |
| Pause / Resume / Emergency Stop Console | Control worker state | idle, running, paused, stopping | maps to game/workflow controls |
| Agent Status Board | Show autonomous agents and queues | idle, active, overloaded, blocked | read-only in INIT-0103 |
| Pipeline Throughput Board | Show source-to-proof counters | empty, moving, bottleneck, complete | read-only/stub in prototype |
| Batch Preflight Console | Summarize risks before action | clean, warning, blocked | no silent send |
| Exception Queue Console | Group human review work | empty, warning, critical, resolved | batch action, not one-by-one |
| Batch Rule Application Console | Convert review into policy | proposed, applied, rollback-needed | local/stub until mapped |
| Learning Feedback Board | Show outcomes and next tuning | no-data, signal, trend, warning | read-only summary |
| Proof Pack Console | Generate evidence artifact | empty, ready, generated, export-blocked | consent/export gated |
| Consent Gate Console | Manage sensitive permissions | locked, partial, enabled, revoked | required before real effects |

## 6. Campaign model

A campaign view model must be expressible with these fields before any map or
plugin implementation:

```yaml
campaign:
  name: string
  mode: demo | dry_run | real
  status: draft | queued | running | paused | blocked | completed | failed
  target_roles: list[string]
  target_markets: list[string]
  source_groups: list[string]
  volume_target: int
  budgets:
    max_sources_expand: int
    max_candidate_promotions: int
    max_sources_crawl: int
    max_cv_generations: int
    max_companies_harvest: int
    max_companies_intelligence: int
    max_motivation_letters: int
    max_sends: int
  thresholds:
    min_relevance: float
    auto_send_min_score: float
    human_review_below_score: float
    max_risk: float
  counters:
    source_groups: int
    openings_discovered: int
    qualified: int
    drafts: int
    preflight_ready: int
    sent_or_ready_to_send: int
    followups_due: int
    responses: int
    exceptions: int
    proof_items: int
```

For INIT-0109, these fields may be stubbed, but the stub must be labelled and
must map back to the field names above.

## 7. Agent model

| Agent | Workflow concept | Queue | Player action |
|-------|------------------|-------|---------------|
| Source Scout | source expansion/discovery | source groups and URLs | inspect coverage |
| Market Harvester | source crawl | active sources | inspect bottleneck |
| Candidate Promoter | candidate promotion | pending candidates | rerun/apply rule |
| Opening Qualifier | qualification | discovered openings | tune score threshold |
| Company Analyst | company intelligence | companies | inspect missing data |
| CV Tailor | CV generation | qualified openings | inspect readiness |
| Letter Writer | motivation letters | drafts | inspect quality warning |
| Preflight Inspector | send readiness/risk | ready candidates | resolve batch block |
| Campaign Sender | auto_apply | send queue | locked by consent |
| Follow-up Clerk | followup_dispatch | sent applications | inspect cadence |
| Response Watcher | response_detection | inbox/events | read outcomes |
| Proof Archivist | reporting/sheets_sync | proof rows | generate proof pack |

Agents are UI metaphors for product capabilities. They must not become a second
business-logic layer.

## 8. Exception model

Exceptions are grouped by reason and severity. The player resolves groups, not
routine applications.

| Reason | Severity default | Batch actions |
|--------|------------------|---------------|
| low_score | warning | lower threshold, reject batch, inspect sample |
| missing_consent | critical | route to Consent Gate Console |
| uncertain_recipient | warning | rerun preflight, inspect sample |
| risky_company | warning | blacklist, require review, allow batch |
| generic_letter | warning | rerun Letter Writer, tighten policy |
| smtp_error | critical | pause sends, route to settings |
| unknown_form | warning | defer, route to webform adapter work |
| source_suspect | critical | disable source group, inspect source |
| duplicate | info | merge/reject batch |
| sheets_export_blocked | warning | route to Proof Archive consent/export |

Every exception surface must answer:

- how many items are affected;
- why the machine stopped or asked for help;
- what batch action is safe;
- what policy would prevent the same issue next time.

## 9. Consent and effect model

| Operation | Normal room | Required gate |
|-----------|-------------|---------------|
| dry-run campaign | Campaign Control | none beyond demo/local state |
| scan/crawl network | Campaign Control / Pipeline | network/automation consent when real |
| LLM generation | Agent Operations / Campaign Control | LLM consent when real |
| email/webform send | Campaign Control / Consent Safety | send consent + preflight |
| follow-up dispatch | Campaign Control / Consent Safety | send consent + cadence |
| response detection | Agent Operations | inbox/data consent when real |
| Sheets sync | Proof Archive | Sheets/export consent |
| personal data export | Proof Archive | personal data export consent |

Real effects must be previewed, consented, and journaled. In INIT-0109, real
send/export controls must remain disabled or explicitly stubbed unless a safe
adapter is intentionally scoped.

## 10. Information architecture

The UI hierarchy is:

```text
global machine state
  -> active campaign
    -> pipeline counters
      -> agent workloads
        -> exception groups
          -> batch action preview
            -> proof, journal, learning outcome
```

This hierarchy prevents the prototype from drifting back into raw tables or
single-offer gameplay.

## 11. API and workflow mapping

| Product concept | Existing source of truth | Prototype interpretation |
|-----------------|--------------------------|--------------------------|
| session/mode | `/api/v1/game/session` | demo/real/stub banner |
| permissions | `/api/v1/game/consent` | Consent Safety room |
| compact state | `/api/v1/game/state` | Lobby counters and degraded state |
| scan | `/api/v1/game/commands/scan` | campaign discovery command |
| qualification | `/api/v1/game/commands/qualify` | Opening Qualifier stage |
| drafts | `/api/v1/game/commands/build-drafts` | CV Tailor and Letter Writer stages |
| pause/resume | `/api/v1/game/commands/pause`, `/resume` | machine controls |
| budgets | workflow start/step config | campaign builder sliders |
| candidate_generation | workflow step | draft generation stage |
| auto_apply | workflow step | consent-locked send stage |
| followup_dispatch | workflow step | follow-up agent |
| response_detection | workflow step | response watcher |
| sheets_sync | workflow/reporting | Proof Archive |

The RPG Maker prototype may use local stub data first, but every visible action
must declare which API/workflow concept it is standing in for.

## 12. Handoff to INIT-0104

INIT-0104 must define a compact map from this room list. Required map outcome:

- one lobby/status hub;
- eight adjacent functional rooms;
- one primary console per room;
- reachable interaction zones;
- collision-separated furniture and consoles;
- no quest-board-first or forge-first layout.

INIT-0104 may define room geometry, passability, event names, transfer points,
and placeholder object positions. It must not redefine the product loop.

## 13. Handoff to INIT-0109

INIT-0109 must implement only the first playable stub slice:

1. player starts in Lobby / Status Hall;
2. Strategy Doctrine Console selects a preset doctrine;
3. Campaign Control launches a dry-run stub;
4. Pipeline Floor counters update from the stub campaign;
5. Agent Status Board shows at least one active and one blocked agent;
6. Exception Queue Console groups exceptions and applies one batch rule;
7. Observability shows the bottleneck and next best action;
8. Proof Archive generates a labelled stub proof record;
9. Consent Gate Console shows real-run controls locked;
10. Journal/ticker records the sequence.

The slice must not implement real sends, real exports, or single-application
approval as the normal path.

## 14. Acceptance for INIT-0103

INIT-0103 is complete when:

- the blueprint explains campaign-scale processing;
- all primary rooms are command-center oriented;
- human review is batch/exception/policy-driven;
- the handoff to INIT-0104 is specific enough to build a compact floor plan;
- the handoff to INIT-0109 is specific enough to build a safe playable stub;
- no current authority document presents quest-board/forge/single-send as the
  main loop for the RPG Maker MZ lane.
