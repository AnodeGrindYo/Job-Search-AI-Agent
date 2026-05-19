# EVO-0100 - Local workflow composite and artifact API parity

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md

## Context

EVO-0096 found that workflow status/control has meaningful API coverage, but composite CLI workflows and artifact commands are not fully represented: refresh-to-sheets, company-to-sheet, opening-to-sheet, build-proof-tracker, recurring-proof-run, letter generation, PDF conversion, and email screenshots.

This item is local/admin API parity. The Godot facade should expose only safe high-level commands and game-readable status.

## Scope

- Define and implement local/admin API routes for composite workflow operations that are currently CLI-only.
- Expose budget and dry-run controls equivalent to the CLI where operationally necessary.
- Cover artifact generation status for letters, PDFs, proof runs, and screenshots.
- Gate real send/followup, Sheets writes, LLM generation, and local file exports behind explicit consent.

## Out of scope

- Godot code.
- Changing the underlying workflow semantics.
- Removing CLI commands.

## Verification notes

- Planned item only; no implementation yet.

