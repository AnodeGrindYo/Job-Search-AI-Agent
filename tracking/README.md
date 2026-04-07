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
