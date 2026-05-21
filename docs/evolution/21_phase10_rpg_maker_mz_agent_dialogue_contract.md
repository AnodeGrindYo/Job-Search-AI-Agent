# 21 - Phase 10 RPG Maker MZ agent and dialogue contract

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | Agent, operator, NPC, and dialogue contract |
| Status | Locked by INIT-0105-A |
| Track | RPG Maker MZ agentic command-center |
| Implementation scope | None |

This document defines the player operator, visual agents, assistant characters,
and concise dialogue rules for the RPG Maker MZ command-center lane.

Characters are UI metaphors for FastJobCrawler capabilities. They must make
automation, queues, bottlenecks, exceptions, risk, consent, and proof visible.
They must not become classic quest-giver NPCs or replace the agentic system
with manual job-search tasks.

This item is docs/tracking only. It does not create RPG Maker actors, events,
sprites, facesets, plugins, scripts, maps, assets, or product code.

## 2. Character categories

| Category | Purpose | Implementation owner later |
|----------|---------|----------------------------|
| Player Operator | Human supervisor moving through the command center | INIT-0109 |
| Visual Agent | Product capability represented as an operator/avatar | INIT-0109 / INIT-0108 |
| Console Assistant | Short UI voice for a room console or board | INIT-0106 / INIT-0109 |
| Safety Steward | Consent/risk guard visible in the safety room | INIT-0106 / INIT-0107 |
| Archive Clerk | Proof/export steward visible in Proof Archive | INIT-0106 / INIT-0107 |

The player is not an applicant manually applying to jobs. The player is the
operator supervising a campaign machine.

## 3. Player operator contract

| Field | Contract |
|-------|----------|
| Role | Human operator of FastJobCrawler |
| Agency | chooses doctrine, launches dry-runs, pauses/resumes, resolves exception batches, grants/revokes consent |
| Normal work | supervise agents and adjust policies |
| Forbidden framing | individual job seeker walking from offer to offer |
| First slice state | starts in Lobby / Status Hall at x=19,y=25 |

The player may inspect individual examples only as samples, audits, debug cases,
or exceptions. Individual review is never the required routine path.

## 4. Visual agent roster

| Agent id | Display name | Room | Product capability | Queue shown | Useful states |
|----------|--------------|------|--------------------|-------------|---------------|
| AG_SOURCE_SCOUT | Source Scout | Agent Operations / Pipeline | source expansion and discovery | source groups, URLs | idle, scouting, saturated, blocked |
| AG_MARKET_HARVESTER | Market Harvester | Pipeline Floor | source crawl and opening harvest | active sources | idle, crawling, throttled, failed |
| AG_CANDIDATE_PROMOTER | Candidate Promoter | Pipeline Floor | candidate promotion | pending candidates | idle, promoting, constrained, blocked |
| AG_OPENING_QUALIFIER | Opening Qualifier | Pipeline Floor | score and qualification | discovered openings | idle, scoring, low-signal, threshold-blocked |
| AG_COMPANY_ANALYST | Company Analyst | Agent Operations | company intelligence | companies needing evidence | idle, enriching, missing-data, failed |
| AG_CV_TAILOR | CV Tailor | Agent Operations | CV generation | qualified openings | idle, drafting, template-missing, blocked |
| AG_LETTER_WRITER | Letter Writer | Agent Operations | motivation letters/messages | draft queue | idle, drafting, generic-warning, blocked |
| AG_PREFLIGHT_INSPECTOR | Preflight Inspector | Exception Review / Pipeline | risk and send readiness checks | ready candidates | idle, checking, warning, critical |
| AG_CAMPAIGN_SENDER | Campaign Sender | Campaign Control / Consent Safety | auto_apply/send queue | send queue | locked, armed, paused, sending |
| AG_FOLLOWUP_CLERK | Follow-up Clerk | Agent Operations | followup_dispatch | follow-ups due | idle, scheduling, cadence-limited, blocked |
| AG_RESPONSE_WATCHER | Response Watcher | Observability | response_detection | inbox/events | idle, watching, signal-found, consent-blocked |
| AG_PROOF_ARCHIVIST | Proof Archivist | Proof Archive | reporting and sheets_sync | proof rows | idle, collecting, export-ready, export-blocked |
| AG_LEARNING_ANALYST | Learning Analyst | Observability | feedback and tuning | outcomes | idle, analyzing, recommendation-ready, no-data |

These agents are not independent business logic. They are labels, animations,
dialogue voices, and supervision surfaces over existing or future product
capabilities.

## 5. Room placement contract

| Room id | Required characters | Optional characters | Dialogue focus |
|---------|---------------------|---------------------|----------------|
| R01 Lobby / Status Hall | none required | Console Assistant | global state, next best intervention |
| R02 Strategy Room | none required | Learning Analyst | doctrine, thresholds, policy impact |
| R03 Campaign Control Room | Campaign Sender | Console Assistant | campaign mode, dry-run, pause/resume |
| R04 Agent Operations Room | Source Scout, Company Analyst, CV Tailor, Letter Writer, Follow-up Clerk | Response Watcher | agent queues and blocked capabilities |
| R05 Pipeline Floor | Market Harvester, Candidate Promoter, Opening Qualifier | Preflight Inspector | throughput and bottlenecks |
| R06 Exception Review Room | Preflight Inspector | Learning Analyst | grouped exceptions and batch rule actions |
| R07 Observability Room | Learning Analyst, Response Watcher | Console Assistant | outcomes, bottlenecks, next tuning |
| R08 Proof Archive | Proof Archivist | Archive Clerk | evidence, proof packs, export gates |
| R09 Consent and Safety Room | Safety Steward, Campaign Sender | Proof Archivist | consent boundaries and real-world effects |

`INIT-0109` may use static events or animated sprites, but each visible
character must map to one of these roles.

## 6. Dialogue principles

Every line must do at least one of these:

- report campaign state;
- report queue size or throughput;
- explain why an agent is blocked;
- explain a consent/risk boundary;
- explain a batch action;
- point to the next highest-leverage room;
- identify proof/evidence produced.

Dialogue must be short. RPG Maker message boxes should prefer one or two
sentences. Long lore, jokes, motivational speeches, and decorative exposition
are out of scope for the first slice.

## 7. Dialogue state grammar

Every agent or assistant dialogue should follow this structure:

```text
STATE: <short visible status>
FACT: <queue/counter/risk/proof information>
ACTION: <what the operator can do next>
BOUNDARY: <consent/stub/real-effect warning when relevant>
```

Not every message needs all four parts, but every interactive character must
have at least one state line, one useful fact, and one action/boundary line.

## 8. Required first-slice dialogue lines

These are baseline text contracts for `INIT-0109`. Exact wording may be tuned,
but the meaning and product mapping must remain.

| Event/agent | Trigger state | Required message intent |
|-------------|---------------|-------------------------|
| EVT_STATUS_HALL_BOARD | before doctrine | Machine is idle; choose a doctrine before campaign dry-run |
| EVT_STRATEGY_DOCTRINE_CONSOLE | preset selected | Doctrine selected; thresholds and source groups now shape the campaign |
| EVT_CAMPAIGN_BUILDER_CONSOLE | draft | Campaign draft shows target role, source groups, volume target, and budgets |
| EVT_LAUNCH_DRY_RUN_CONSOLE | launch | Dry-run is safe and local/stubbed; no external sends happen |
| EVT_LAUNCH_REAL_CAMPAIGN_CONSOLE | locked | Real campaign is locked until consent and preflight gates are satisfied |
| EVT_MACHINE_PAUSE_RESUME_CONSOLE | running/paused | Pause/resume affects the machine state, not individual job review |
| AG_SOURCE_SCOUT | scouting | Source queue and expansion coverage are visible |
| AG_MARKET_HARVESTER | crawling | Active source crawl count and throttle/block state are visible |
| AG_OPENING_QUALIFIER | threshold-blocked | Qualification threshold blocks a batch, not one application |
| AG_CV_TAILOR | drafting | CV draft count is a pipeline counter |
| AG_LETTER_WRITER | generic-warning | Generic draft warning should route to batch rerun or tighter policy |
| AG_PREFLIGHT_INSPECTOR | critical | A group is blocked by risk/consent/preflight, requiring batch review |
| AG_CAMPAIGN_SENDER | locked | Sending is consent-locked and never silently enabled |
| AG_FOLLOWUP_CLERK | cadence-limited | Follow-up cadence is controlled by policy |
| AG_RESPONSE_WATCHER | consent-blocked | Response detection requires inbox/data consent when real |
| AG_LEARNING_ANALYST | recommendation-ready | A bottleneck or policy recommendation is available |
| AG_PROOF_ARCHIVIST | export-ready | A proof pack can be generated as stub/evidence depending on consent |
| EVT_CONSENT_GATE_CONSOLE | locked | Network, LLM, Sheets, personal data export, and sending gates are explicit |

## 9. Dialogue samples

These samples are implementation-ready placeholders.

```text
Status Hall Board:
Machine state: idle.
Select a doctrine, then launch a dry-run campaign. No external action is active.
```

```text
Strategy Doctrine Console:
Doctrine loaded: Remote-first technical roles.
This changes campaign thresholds and source priorities, not individual job approval.
```

```text
Campaign Builder Console:
Campaign draft: 12 source groups, target volume 300, dry-run mode.
Budgets limit discovery, crawl, CV drafts, letters, and sends.
```

```text
Launch Dry Run Console:
Dry-run launched.
Agents will simulate discovery, qualification, draft generation, exceptions, and proof output.
```

```text
Agent Status Board:
Agents active: Source Scout, Market Harvester, Opening Qualifier.
Blocked: Preflight Inspector. Review the exception batch, not individual routine applications.
```

```text
Exception Queue Console:
42 items need human judgment across 3 reasons.
Apply a batch rule, inspect a sample, or route the batch back to an agent.
```

```text
Consent Gate Console:
Real effects are locked.
Network, LLM, Sheets export, personal data export, and sending each require explicit consent.
```

## 10. Forbidden dialogue drift

- Do not say "pick a job from the board" as the main loop.
- Do not ask the player to approve every application.
- Do not frame agents as passive helpers waiting for manual task assignment.
- Do not hide real effects behind playful wording.
- Do not imply stub data is connected to production.
- Do not use long decorative lore to explain product concepts.
- Do not invent fictional resources that obscure campaign, batch, policy,
  exception, risk, consent, and proof concepts.

## 11. State and variable handoff

`INIT-0107` owns final switch/variable mapping. `INIT-0105` only reserves the
state names that dialogues must be able to express:

```text
MACHINE_IDLE
DOCTRINE_SELECTED
CAMPAIGN_DRAFTED
DRY_RUN_RUNNING
DRY_RUN_COMPLETE
AGENT_ACTIVE
AGENT_BLOCKED
EXCEPTION_BATCH_PENDING
BATCH_RULE_APPLIED
PROOF_STUB_READY
CONSENT_LOCKED
REAL_EFFECT_DISABLED
```

These names may become RPG Maker switches/variables later, but no switch or
variable is created in this item.

## 12. Handoff to INIT-0106

INIT-0106 must turn these states into HUD, overlay, menu, and notification
requirements. Dialogue must remain a concise supplement, not the only way the
player understands campaign status.

## 13. Handoff to INIT-0107

INIT-0107 must map agent states and dialogue triggers to API/workflow concepts
without introducing product logic in RPG Maker events.

## 14. Handoff to INIT-0108

INIT-0108 must derive character, console, and room asset requirements from this
roster. Agents should be visually distinct by capability and state, not by
quest-giver personality.

## 15. Handoff to INIT-0109

INIT-0109 must implement the first playable stub with at least:

- one Player Operator;
- one readable Status Hall board;
- one doctrine dialogue;
- one dry-run launch dialogue;
- one Agent Status Board showing active and blocked agents;
- one Exception Queue Console explaining grouped batch review;
- one Consent Gate Console explaining locked real effects;
- one Proof Archive dialogue generating a labelled stub proof record.

## 16. Acceptance for INIT-0105

INIT-0105 is complete when:

- every visible character category maps to a pipeline capability or command
  center function;
- each primary dialogue explains state, queue, risk, action, proof, or consent;
- the contract forbids manual job-search NPC quests;
- the first playable slice has concrete dialogue baselines;
- downstream items have clear handoffs.
