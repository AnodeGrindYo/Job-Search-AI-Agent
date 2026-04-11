# DISC-0002 - Discovery dedupe hardening

## Metadata
- Status: DONE
- Track: Discovery urgent
- Branch: feature/init-0072-discovery-traceability-review
- Related docs: docs/research/roadmap_llm_agent_impl_tests_2026.md, docs/research/roadmap_llm_agent_impl_tests_mapping.md, tracking/items/INIT-0046-source-discovery-candidates-pipeline.md, tracking/items/INIT-0053-registry-wide-source-expansion.md, tracking/items/DISC-0001-discovery-traceability-review.md
- Depends on: DISC-0001, INIT-0046, INIT-0053

## Scope
- Add additive duplicate-match metadata on `source_candidates`
- Detect near-duplicate discovery candidates against both existing `source_candidates` and `sources_registry`
- Keep the implementation non-destructive: no entity merge, no rollback machinery, no registry rewrite
- Harden promotion so duplicate candidates link to existing promoted sources instead of recreating near-identical sources
- Expose duplicate metadata through the existing candidate read paths
- Cover duplicate detection and promotion hardening with `unittest`

## Scope arbitration
- The roadmap asks for advanced deduplication and intelligent merge.
- Merge history and rollback are too broad for one safe urgent slice.
- This item therefore implements the prerequisite safety layer:
  - persisted duplicate hints
  - deterministic duplicate matching
  - promotion hardening against duplicate source creation
- Assisted merge UX and destructive merge operations remain follow-up work.

## Acceptance criteria
- [x] `source_candidates` stores additive duplicate-match fields without breaking bootstrap or existing DBs
- [x] New candidates can be marked as near-duplicates of an existing candidate or an existing registered source
- [x] Duplicate matching is deterministic and covered with noisy-data `unittest`
- [x] Candidate promotion links to an existing source when duplicate metadata proves the source already exists
- [x] Candidate/API read paths expose duplicate metadata for human review
- [x] Targeted `unittest` coverage exists for duplicate persistence and promotion behavior
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`

## Prompt slices
- A: open the tracker, inspect dedupe seams, lock a non-destructive contract
- B: implement duplicate metadata, matching, and promotion hardening
- C: validate, update tracking, commit, and push

## Work log
- Session 2026-04-11 02:30
- Opened `DISC-0002` as a bounded follow-up to `DISC-0001`
- Confirmed the current discovery dedupe is strict URL-based and insufficient for near-duplicate source prevention
- Locked the implementation to additive duplicate hints plus promotion hardening, not full entity merge
- Session 2026-04-11 03:00
- Added duplicate metadata columns on `source_candidates` and bootstrap compatibility updates
- Implemented deterministic duplicate matching against existing candidates and registered sources, including ATS-aware path handling
- Hardened single and bulk candidate promotion to link existing sources or reject unresolved duplicate-candidate promotion
- Added duplicate read-path coverage and updated manual-schema fixtures so the full validation workflow passes
- Session 2026-04-11 04:00
- Committed the bounded implementation as `32d1ad9` (`DISC-0002: harden discovery duplicate detection`)
- Pushed `feature/init-0072-discovery-traceability-review` to `origin`, then closed the item as done

## Verification notes
- Targeted validation passed:
- `.\.venv\Scripts\python.exe -m unittest tests.test_source_candidates_persistence tests.test_sources_discover_candidates tests.test_sources_promote_candidates tests.test_server_sources_candidates tests.test_llm_promotion_logic tests.test_planner tests.test_workflow_run_ledger -v`
- Full repository validation passed:
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit created: `32d1ad9`
- Push completed to `origin/feature/init-0072-discovery-traceability-review`

## Follow-up notes
- `DISC-0003` should consume duplicate outcomes as a scoring signal rather than infer them from console behavior
- A later merge-oriented item should build on the persisted duplicate metadata instead of inventing a second duplicate state machine
