# EVO-0046 - Desktop control room

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, ui/src/app/router.tsx, src/app/server/routes/settings.py

## Scope
- Upgrade the existing desktop UI into a denser control room without changing the local-first architecture.
- Add explicit desktop navigation/contracts for `Models Lab` and `Devices`.
- Improve operator ergonomics: faster route switching, richer live activity surfaces, denser inspection panels, and clearer action grouping.
- Treat the desktop host as the main Ollama execution node and the main command surface for the whole system.
- Keep the desktop shell aligned with the existing FastAPI + React architecture; do not fork a second desktop stack.

## Out of scope
- No new source of truth outside the local database.
- No hidden mobile-host behavior and no claim that mobile can replace the desktop host.
- No model-catalog implementation details that belong to `EVO-0047`.
- No secure remote write-control implementation that belongs to `EVO-0049`.

## Acceptance criteria
- [ ] A dedicated tracker exists before execution starts.
- [ ] Slice A inventories the real desktop routes/components already present and defines the exact route/entry-point additions for `Models Lab` and `Devices`.
- [ ] Slice B adds only bounded desktop-shell changes consistent with the current API surface and available backend data.
- [ ] Slice B keeps the desktop host operator path repo-native and easy to launch locally.
- [ ] Slice C validates the desktop-shell change on the current repository state, updates tracking, commits, pushes, and confirms CI.

## Prompt slices
- A: inspect the current desktop shell, route map, layout conventions, and available backend surfaces; create or refine the exact desktop route contract for `Models Lab` and `Devices`, plus the operator launch expectations.
- B: implement only the bounded shell/control-room changes supported by the inspected backend surfaces, keeping the UI dense and operational rather than marketing-style.
- C: run the relevant `unittest` scope plus `python dev.py validate`, update tracking, commit, push, and confirm GitHub Actions.

## Work log
### Session 2026-04-28 22:00
- Tracker initialized from `INIT-0073` so this item now exists as a concrete future execution target instead of a single line in the master tracker.

## Verification notes
- Pending.

## Follow-up notes
- `EVO-0046` should treat `python dev.py serve` as the expected repo-native launch path once `INIT-0073` lands.
- Keep route additions honest: if a backend surface does not exist yet, expose a bounded placeholder contract rather than fake live data.
