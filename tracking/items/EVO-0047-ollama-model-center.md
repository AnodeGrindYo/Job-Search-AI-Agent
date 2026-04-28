# EVO-0047 - Ollama model center

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md, src/app/server/routes/settings.py

## Scope
- Add a host-side model center for Ollama centered on the desktop host.
- Cover six explicit concerns: local inventory, remote catalog, benchmark ingestion, local hardware profile, transparent recommendation policy, and install/download orchestration.
- Keep benchmark provenance explicit: source, timestamp, metric meaning, and applicability to the local hardware profile.
- Rank models against the user’s actual hardware and task intent, not against generic marketing claims.
- Keep recommendation logic inspectable and deterministic where possible.

## Out of scope
- No claim that iPhone executes Ollama locally.
- No silent benchmark scraping without provenance/freshness metadata.
- No opaque “best model” answer generated only by prompt text.
- No mobile device-side installation flow in this item; mobile may observe or trigger host actions later through `EVO-0048`/`EVO-0049`.

## Acceptance criteria
- [ ] A dedicated tracker exists before execution starts.
- [ ] Slice A defines the data contracts for local inventory, remote catalog entries, benchmark evidence, hardware profile, and recommendation output.
- [ ] Slice B implements only bounded backend/UI slices that preserve transparent scoring and explicit provenance.
- [ ] Any install/download orchestration remains host-side and traceable.
- [ ] Slice C validates, tracks, commits, pushes, and confirms CI on the final branch HEAD.

## Prompt slices
- A: inspect the current Ollama-related settings surface, define additive contracts for inventory/catalog/benchmarks/hardware/recommendations, and lock the desktop-host-only assumption.
- B: implement only the bounded backend/UI/model-selection pieces covered by the additive contracts, keeping provenance and score explanations visible.
- C: run the relevant `unittest` scope plus `python dev.py validate`, update tracking, commit, push, and confirm GitHub Actions.

## Work log
### Session 2026-04-28 22:00
- Tracker initialized from `INIT-0073` so the Ollama model-center work now has a real bounded specification entrypoint.

## Verification notes
- Pending.

## Follow-up notes
- `EVO-0047` should reuse `Settings` only as a baseline inspection surface, not as the final information architecture for model management.
- If remote benchmark sources are unstable or rate-limited, open a dedicated support item for caching and refresh policy instead of burying that concern inside the model-center slice.
