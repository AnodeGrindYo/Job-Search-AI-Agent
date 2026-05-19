# EVO-0096 - Local API and CLI parity audit

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: feature/evo-0096-local-api-cli-parity-audit
- Depends on: EVO-0090
- Related docs: tracking/items/EVO-MASTER.md, docs/commands.md

## Context

The future packaged Godot game should not call the CLI directly. The local backend should expose meaningful CLI capabilities through a local/admin API where appropriate. However, the game client should consume a smaller `game/*` facade rather than every admin route.

This item audits CLI/API parity and creates concrete gap items. It does not implement all missing endpoints in one step.

## Scope

### Inventory
- Enumerate CLI command groups from `src/app/cli/main.py`.
- Map each command to:
  - existing API endpoint,
  - intentionally CLI-only local maintenance command,
  - or missing local/admin API gap.

### Classification
- Mark commands as:
  - `game-facing needed`
  - `admin/local API needed`
  - `CLI-only acceptable`
  - `unsafe without explicit consent`

### Output
- Add a parity matrix to this item or a small companion doc.
- Create bounded follow-up items for missing API routes.
- Ensure `EVO-0091` only depends on the game-facing subset, not on exposing every CLI command directly to Godot.

## Out of scope
- Implementing every missing endpoint.
- Godot code.
- Real application sending beyond existing safeguards.
- Removing CLI commands.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md, docs/architecture.md, docs/testing_conventions.md, docs/git_workflow.md et docs/development.md avant toute action.

ITEM : EVO-0096 - Local API and CLI parity audit
BRANCHE AUTORISEE : feature/evo-0096-local-api-cli-parity-audit

OBJECTIF : Auditer la parité entre les fonctionnalités CLI et l'API locale. Toutes les fonctionnalités CLI significatives doivent être soit exposées par API locale/admin, soit explicitement classées CLI-only avec justification, soit transformées en gaps de tracking.

INSPECTION OBLIGATOIRE :
- Lire src/app/cli/main.py.
- Lire src/app/server/routes/__init__.py et tous les modules routes pertinents.
- Lire docs/commands.md.
- Lire tracking/items/EVO-0090-game-api-bridge-contract.md.

SCOPE BORNE :
1. Produire une matrice CLI -> API.
2. Classer chaque commande : game-facing needed, admin/local API needed, CLI-only acceptable, unsafe without explicit consent.
3. Créer des items de tracking pour les gaps API réellement nécessaires.
4. Ne pas implémenter les endpoints manquants dans cet item.
5. Ne pas exposer directement toute la surface admin à Godot.

VALIDATION :
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- `.\.venv\Scripts\python.exe dev.py validate` si des fichiers hors tracking sont modifiés.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] CLI command groups are inventoried.
- [ ] Each meaningful CLI capability is mapped to API/exemption/gap.
- [ ] Unsafe operations are explicitly consent-gated.
- [ ] Follow-up API gap items are created.
- [ ] EVO-MASTER points to the next executable item.
- [ ] Tracking governance validation passes.

## Follow-up notes
- This item answers the product requirement: API parity with CLI capabilities, without making the Godot client an admin console.
