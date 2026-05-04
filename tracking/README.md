# Tracking

Every meaningful implementation step must create or update a tracked item under
`tracking/items/`.

Each item must record at least:

* stable identifier
* short title
* intended scope
* status
* verification notes
* follow-up notes if incomplete

Recommended file name pattern:

* `tracking/items/<ID>-<short-title>.md`

Recommended sections inside each tracked item:

* `Identifier`
* `Title`
* `Scope`
* `Status`
* `Verification Notes`
* `Follow-up Notes`

Cross-chat continuity files for the evolution workflow:

* `tracking/items/EVO-MASTER.md`
* `tracking/items/EVO-XXXX-*.md`
* `memories/session/evo-progress.md`
* `docs/evolution/07_execution_system.md`
* `docs/evolution/08_prompt_catalog.md`

Optional dedicated trackers may coexist for bounded non-EVO workstreams when
they must not disturb the active evolution chain. The urgent discovery roadmap
currently uses:

* `tracking/items/DISCOVERY-URGENT-MASTER.md`
* `tracking/items/DISC-XXXX-*.md`

## Execution authority

- The next executable item is defined only by `tracking/items/EVO-MASTER.md`.
- Duplicate item ids in `tracking/items/` are forbidden.
- Historical audit/contract docs may inform design, but they do not override the current execution authority.
