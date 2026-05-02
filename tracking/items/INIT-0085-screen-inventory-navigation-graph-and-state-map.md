# INIT-0085 - Screen inventory, navigation graph, and state map

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10a_phase10_screen_inventory.md, docs/evolution/10b_phase10_navigation_graph_and_state_map.md, docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md
- Depends on: INIT-0083, INIT-0084

## Scope
- define primary/secondary screens, scene ownership, navigation graph, selected/alert/live state map, and drill-down rules

## Out of scope
- asset generation details, import presets, or final visual polish

## Acceptance criteria
- every major screen has a runtime owner and navigation place
- selected-state, alert-state, and live-state behavior are defined screen by screen
- drill-down and back-navigation contracts are explicit

## Prompt slices
### A - screen inventory — DONE 2026-05-02
Define the canonical screen list and priority order.
Deliverable: `docs/evolution/10a_phase10_screen_inventory.md`
- 13 screens catalogued: 5 Tier 1 (vertical slice), 5 Tier 2 (deferred), 2 Tier 3 (drill-down), 1 shell container
- EVO ownership recorded per screen
- Scene folder targets recorded per screen
- Tier 2 and agent_base lock rules stated
- INIT-0092/INIT-0094 handoff boundaries stated
- Backend route families cross-referenced to 09b

### B - navigation and state map — DONE 2026-05-02
Define screen transitions, selected entity state, alert state, and live state.
Deliverable: `docs/evolution/10b_phase10_navigation_graph_and_state_map.md`
- Shell navigation layer model defined (3 layers: global nav / drill-down / overlay)
- 5 Tier 1 screens and their navigation properties locked
- 4 authorized entry points (cold start, connected, degraded, error recovery) documented
- Fully-connected Tier 1 navigation graph defined with contextual forward transitions
- Forbidden and deferred transitions listed explicitly
- Tier 3 drill-down rules (company_dossier / messenger) defined
- Shell state machine: 6 states, transitions, invariants
- Reentry and restoration rules documented
- 6 anti-slop constraints stated
- Handoff to INIT-0085-C and INIT-0094 explicit

### C - screen ownership close — DONE 2026-05-02
Record which future EVO owns which runtime surface and close the planning item.
Deliverable: `docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md`
- Layer ownership table (shell / screen / bridge / runtime / future) locked
- Per-screen ownership contract: role, inputs, outputs, layer boundary for all 5 Tier 1 screens
- Minimal display states (loading / empty / ready / recoverable_error / degraded) per screen
- Explicit out-of-scope list per screen
- Handoff table to INIT-0091, INIT-0092, INIT-0094, INIT-0096, EVO-0052–0058
- 12 facts locked by INIT-0085 that must not be redefined downstream
- 5 anti-slop boundary rules stated

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- 2026-05-02 INIT-0085-A: produced `docs/evolution/10a_phase10_screen_inventory.md` — canonical screen list, priority tiers, scene folder targets, EVO ownership map, Tier 2 lock rules, INIT-0090/0092/0094 handoff boundaries, backend endpoint cross-references.
- 2026-05-02 INIT-0085-B: produced `docs/evolution/10b_phase10_navigation_graph_and_state_map.md` — navigation graph, shell state machine (6 states), 4 entry points, authorized Tier 1 transitions, forbidden transitions, Tier 3 drill-down rules, reentry rules, 6 anti-slop constraints.
- 2026-05-02 INIT-0085-C: produced `docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md` — layer ownership table, per-screen ownership contracts (role/inputs/outputs/boundaries) for all 5 Tier 1 screens, minimal state sets per screen, explicit out-of-scope lists, downstream handoff table, 12 locked facts, 5 anti-slop boundaries. INIT-0085 closed.

## Verification notes
- Tracking-only item; validate internal coherence with docs 09 and 10.
- INIT-0085-A verification (2026-05-02):
  - `docs/evolution/10a_phase10_screen_inventory.md` present: OK
  - 5 Tier 1 screens match vertical slice scope from 09a and INIT-0090: OK
  - Scene folder targets coherent with 09a topology contract: OK
  - agent_base lock rule present: OK
  - INIT-0092/INIT-0094 handoff boundaries present: OK
  - Backend route families cross-referenced to 09b: OK
  - No interaction behavior defined (deferred to INIT-0094): OK
  - No navigation transitions defined (deferred to INIT-0085-B): OK
  - git diff --check: CRLF warnings only (expected on Windows): OK
  - Product tests not run (doc-only slice): explicit
- INIT-0085-B verification (2026-05-02):
  - `docs/evolution/10b_phase10_navigation_graph_and_state_map.md` present: OK
  - Shell state machine covers all 6 states and transitions: OK
  - 4 startup entry points match 09c scenarios: OK
  - Tier 1 navigation graph fully connected: OK
  - Contextual forward transitions documented: OK
  - Forbidden Tier 2 transitions explicitly listed: OK
  - Tier 3 drill-down surfaces (company_dossier, messenger) scoped to parent screen only: OK
  - 3-layer nav model (global / drill-down / overlay) defined: OK
  - 6 anti-slop constraints present: OK
  - Reentry and restoration rules present: OK
  - No GDScript code produced (doc-only slice): OK
  - No interaction behavior defined (deferred to INIT-0094): OK
  - Product tests not run (doc-only slice): explicit

- INIT-0085-C verification (2026-05-02):
  - `docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md` present: OK
  - All 5 Tier 1 screens have per-screen ownership contract: OK
  - Minimal display states (loading/empty/ready/recoverable_error/degraded) per screen: OK
  - Layer boundary table does not duplicate 09a autoload contracts: OK
  - Handoff table references INIT-0091, INIT-0092, INIT-0094, INIT-0096 and EVO-0052–0058: OK
  - 12 locked facts prevent downstream redefinition: OK
  - Anti-slop boundary table present: OK
  - No GDScript code produced (doc-only slice): OK
  - No interaction detail produced (deferred to INIT-0094): OK
  - No microcopy produced (deferred to INIT-0092): OK
  - Product tests not run (doc-only slice): explicit

## Follow-up notes
- Feeds EVO-0052 and all screen EVO items.
- INIT-0085 DONE. Next: proceed with INIT-0086 through INIT-0089, then INIT-0090 gate.
