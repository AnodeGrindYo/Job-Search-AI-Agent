# 22 - Phase 10 RPG Maker MZ HUD, overlay, menu, and notification contract

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | HUD, menu, overlay, and notification contract |
| Status | Locked by INIT-0106-A |
| Track | RPG Maker MZ agentic command-center |
| Implementation scope | None |

This document defines the first RPG Maker MZ UI surfaces needed for the
campaign-first command-center prototype: HUD, menus, overlays, notifications,
and journal/ticker behavior.

This item is docs/tracking only. It does not create RPG Maker UI plugins,
windows, scenes, switches, variables, assets, scripts, maps, or product code.

## 2. UI priority

The player must always understand:

1. which campaign or dry-run is active;
2. whether the machine is idle, running, paused, blocked, or locked;
3. where throughput is moving or blocked;
4. which agent or batch needs attention;
5. whether real-world effects are disabled, stubbed, or consent-gated;
6. what proof/evidence was produced;
7. what next action has the highest leverage.

The UI must not make individual applications the primary navigation object.
Applications may appear only as samples, audits, or exception details.

## 3. HUD surfaces

| Surface id | Name | Always visible? | Source room/concept | First-slice content |
|------------|------|-----------------|---------------------|---------------------|
| HUD_MACHINE_STATUS | Machine status strip | yes | Lobby / Status Hall | idle/running/paused/blocked/locked |
| HUD_CAMPAIGN_CARD | Active campaign card | yes when campaign exists | Campaign Control | doctrine, mode, status, volume target |
| HUD_PIPELINE_MINI | Pipeline mini counters | yes after dry-run | Pipeline Floor | discovered, qualified, drafts, exceptions, proof |
| HUD_EXCEPTION_BADGE | Exception badge | yes when exceptions > 0 | Exception Review | count + highest severity |
| HUD_CONSENT_BADGE | Consent/effect badge | yes | Consent Safety | demo/stub/real locked/consented |
| HUD_NEXT_ACTION | Next best action chip | yes | Observability | room/action suggestion |
| HUD_PROOF_BADGE | Proof badge | yes when proof exists | Proof Archive | proof stub ready/export blocked |

In the first playable slice, these may be implemented as simple RPG Maker text
windows, pictures, or message overlays. Their logical content is locked here;
their final rendering belongs to `INIT-0109`.

## 4. HUD state model

The HUD must support these state names from INIT-0105:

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

Additional UI state names reserved by this item:

```text
HUD_VISIBLE
HUD_SUPPRESSED_FOR_MESSAGE
NOTIFICATION_INFO
NOTIFICATION_WARNING
NOTIFICATION_CRITICAL
NOTIFICATION_SUCCESS
OVERLAY_CAMPAIGN_OPEN
OVERLAY_AGENT_BOARD_OPEN
OVERLAY_EXCEPTION_QUEUE_OPEN
OVERLAY_PROOF_ARCHIVE_OPEN
OVERLAY_CONSENT_OPEN
```

`INIT-0107` owns final variable and switch mapping. This document only defines
the state vocabulary and expected behavior.

## 5. Campaign menu

Surface id:

```text
MENU_CAMPAIGN_CONTROL
```

Required fields:

| Field | First-slice value | Notes |
|-------|-------------------|-------|
| campaign_name | `Remote Technical Campaign` | stub allowed |
| mode | demo / dry_run / real_locked | real remains locked |
| doctrine | selected preset | from Strategy Doctrine Console |
| status | draft/running/complete/blocked | mirrors HUD machine state |
| volume_target | integer | e.g. 300 |
| budgets | workflow budget names | preserve API names |
| thresholds | min relevance, auto-send min, human-review below, max risk | editable later |
| controls | dry-run, pause, resume, emergency stop | real launch locked |

Forbidden: a primary list of individual job offers as this menu's core.

## 6. Agent board menu

Surface id:

```text
MENU_AGENT_BOARD
```

Required columns:

| Column | Meaning |
|--------|---------|
| agent | display name from INIT-0105 |
| capability | product capability |
| queue | queue name |
| count | queue size |
| state | idle/active/blocked/warning/locked |
| next_action | inspect bottleneck, rerun batch, route exception, grant consent |

The board must show at least one active agent and one blocked agent in the first
slice. Agent rows are not manual task assignments. They are supervision
surfaces for autonomous capabilities.

## 7. Pipeline overlay

Surface id:

```text
OVERLAY_PIPELINE_THROUGHPUT
```

Required stages:

| Stage | Counter key | Agent/concept |
|-------|-------------|---------------|
| Sources | source_groups | Source Scout |
| Openings | openings_discovered | Market Harvester / Opening Qualifier |
| Qualified | qualified | Opening Qualifier |
| Drafts | drafts | CV Tailor / Letter Writer |
| Preflight | preflight_ready | Preflight Inspector |
| Send-ready | sent_or_ready_to_send | Campaign Sender |
| Follow-ups | followups_due | Follow-up Clerk |
| Responses | responses | Response Watcher |
| Exceptions | exceptions | Exception Review |
| Proof | proof_items | Proof Archivist |

The first slice may use stub counters, but labels must match these keys.

## 8. Exception queue menu

Surface id:

```text
MENU_EXCEPTION_QUEUE
```

Required grouped fields:

| Field | Meaning |
|-------|---------|
| reason | low_score, missing_consent, uncertain_recipient, risky_company, generic_letter, smtp_error, unknown_form, source_suspect, duplicate, sheets_export_blocked |
| severity | info, warning, critical |
| count | affected items |
| sample_available | whether sample inspection is possible |
| suggested_batch_actions | reject batch, rerun agent, apply rule, inspect sample, route to consent, pause sends |
| policy_prevention | what rule could avoid repeat |

Batch action is first-class. Sample inspection is allowed, but routine
one-by-one approval is not.

## 9. Proof archive menu

Surface id:

```text
MENU_PROOF_ARCHIVE
```

Required fields:

| Field | Meaning |
|-------|---------|
| proof_pack_id | stub or real identifier |
| campaign_name | source campaign |
| generated_at | stub timestamp allowed in first slice |
| contents | doctrine, campaign summary, counters, exceptions, actions, consent state |
| export_state | stub_ready, export_blocked, export_ready |
| consent_required | Sheets/export/personal data flags |

The first slice must label proof output as stub unless connected deliberately by
a later item.

## 10. Consent overlay

Surface id:

```text
OVERLAY_CONSENT_AND_EFFECTS
```

Required gates:

| Gate | First-slice state | Product meaning |
|------|-------------------|-----------------|
| network | locked or demo-only | real crawl/scan effects |
| llm | locked or demo-only | real generation effects |
| sheets | locked | export/write projection |
| personal_data_export | locked | CV/profile/proof export |
| sending | locked | email/webform/API sends |
| inbox_response_detection | locked | inbox/events access |

The overlay must make real effects impossible to confuse with dry-run or stub
behavior.

## 11. Notifications

Notification severities:

| Severity | Use | Visual expectation |
|----------|-----|--------------------|
| info | state transition, room hint | quiet neutral |
| success | dry-run complete, batch rule applied, proof stub generated | positive but restrained |
| warning | agent blocked, threshold conflict, generic draft warning | visible and recoverable |
| critical | consent missing for real effect, send blocked, external error | high contrast, explicit recovery |

Required notification ids:

```text
NTF_DOCTRINE_SELECTED
NTF_DRY_RUN_STARTED
NTF_DRY_RUN_COMPLETE
NTF_AGENT_BLOCKED
NTF_EXCEPTION_BATCH_PENDING
NTF_BATCH_RULE_APPLIED
NTF_PROOF_STUB_READY
NTF_CONSENT_REQUIRED
NTF_REAL_EFFECT_LOCKED
NTF_MACHINE_PAUSED
NTF_MACHINE_RESUMED
```

Each notification must be journaled.

## 12. Journal/ticker

Surface id:

```text
HUD_COMMAND_CENTER_JOURNAL
```

The journal is a compact chronological log of user-visible state changes. It
must show the sequence of the first slice without pretending that real external
effects happened.

Required first-slice journal entries:

```text
Operator entered command center.
Doctrine selected: Remote-first technical roles.
Dry-run campaign started.
Pipeline counters updated from stub campaign.
Agent blocked: Preflight Inspector.
Exception batch pending: 42 items / 3 reasons.
Batch rule applied: rerun generic letters.
Proof pack generated: stub evidence record.
Real effects remain locked by consent gates.
```

## 13. Overlay hierarchy

Only one major overlay should be open at a time:

```text
HUD base
  -> notification toast
  -> room console menu
    -> detail/sample panel
      -> consent warning modal
```

Consent warning modals must override all other overlays. They cannot be skipped
by entering another room.

## 14. Recovery rules

| Problem | Required recovery |
|---------|-------------------|
| agent blocked | show responsible room and batch/consent action |
| dry-run failed | show campaign control and retry/inspect options |
| consent missing | route to Consent and Safety Room |
| export blocked | route to Proof Archive and Consent/Safety |
| generic draft warning | route to Exception Review batch rule |
| pipeline no-data | route to Campaign Control dry-run |
| API disconnected later | label state degraded and keep local stub clearly marked |

No critical notification may end without a recovery target.

## 15. First-slice minimum

`INIT-0109` must implement, at minimum:

- machine status strip;
- active campaign card after doctrine/campaign draft;
- pipeline mini counters after dry-run;
- exception badge and exception queue menu;
- consent/effect badge and consent overlay;
- proof badge after proof stub generation;
- notification toasts or equivalent message events;
- command-center journal/ticker.

## 16. Forbidden UI drift

- No job-offer list as the home screen.
- No application-by-application approval queue as normal progress.
- No hidden real effect behind a pleasant notification.
- No decorative feedback that does not map to campaign, batch, pipeline, agent,
  exception, consent, or proof state.
- No fictional resource replacing real product concepts.
- No critical state without an explicit recovery route.

## 17. Handoff to INIT-0107

INIT-0107 must map the HUD state names, notification ids, menus, and overlays to
RPG Maker data, switches, variables, common events, and existing API/workflow
concepts. It must preserve the no-real-effect-without-consent rule.

## 18. Handoff to INIT-0108

INIT-0108 must define UI assets for the HUD strips, badges, panels, severity
icons, boards, consoles, and notification visuals.

## 19. Handoff to INIT-0109

INIT-0109 must implement only the minimum first-slice UI listed above unless
`EVO-MASTER.md` explicitly broadens the scope.

## 20. Acceptance for INIT-0106

INIT-0106 is complete when:

- HUD surfaces cover campaign, machine state, pipeline, exceptions, consent,
  proof, and next action;
- menus make batch actions first-class;
- notification severities and recovery paths are explicit;
- consent and real-effect states are visible and unambiguous;
- downstream handoffs to INIT-0107, INIT-0108, and INIT-0109 are clear.
