# EVO-0097 - Local reporting and export API parity

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: dev
- Depends on: EVO-0096
- Related docs: tracking/items/EVO-0096-local-api-cli-parity-audit.md, docs/commands.md

## Context

EVO-0096 identified that reporting, CSV/JSON exports, proof packs, and Google Sheets projection commands are meaningful CLI capabilities without local/admin API parity.

This is an admin/local API item, not a Godot game-facing facade item.

## Scope

- Define and implement bounded local/admin API routes for reporting/export operations that currently exist only through CLI.
- Cover master tracker export, proof-pack generation, application/opening/company shortlist exports, and Sheets projection commands where appropriate.
- Require explicit consent flags for Google Sheets writes and exports containing personal data.
- Keep SQLite as source of truth and Sheets as projection only.

## Out of scope

- Godot UI.
- Replacing CLI commands.
- Making Sheets the source of truth.

## Verification notes

- Planned item only; no implementation yet.

