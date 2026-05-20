# INIT-0102 - RPG Maker MZ skill map and execution rules

## Metadata
- Status: DONE
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0101 command reference documentation and RPG Maker UIUX docs bundle integration
- Commits: b10fb7d
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- Game Design Architect — `https://mcpmarket.com/tools/skills/game-design-architect`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Verrouiller le pack MCP/skills a utiliser pour chaque type de tache.
- Creer un tableau `item -> skills -> resultat attendu`.
- Distinguer le serveur MCP RPG Maker MZ des skills de design.
- Expliquer pourquoi les related skills generiques ne sont pas prioritaires.


## Out of scope

- Pas d'implementation RPG Maker.
- Pas de decision definitive supprimant Godot.
- Pas de recherche de nouvelles skills au hasard.


## Acceptance criteria

- [x] Document skill map complet.
- [x] Chaque item `INIT-0103` a `INIT-0111` pointe vers les skills exactes.
- [x] La difference MCP server / skill est explicite.
- [x] Les anti-patterns sont listes.


## Prompt executable

```markdown
ITEM : INIT-0102 - RPG Maker MZ skill map and execution rules
BRANCHE AUTORISEE : dev
Utilise Game Design Research, Game Design Architect, Game Mechanics Designer, Game Design Framework, 2D Game Development, et RPG Maker MZ MCP server comme references. Verrouille le mapping des skills et les regles d'utilisation. Tracking/docs only.
```

## Prompt slices

### A - inventory
Lire les docs et confirmer les besoins.

### B - mapping
Produire le tableau item -> skills.

### C - guardrails
Ajouter interdictions et checklist d'usage.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.
- 2026-05-20: `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md` expanded with exact MCP/skill references, MCP-vs-skill boundary, item-by-item mapping for `INIT-0102` through `INIT-0111`, livrable mapping, required reading list, implementation checklist, and anti-patterns.
- 2026-05-20: No RPG Maker project, product code, tests, workflows, requirements, or CI files modified.

## Verification notes
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`: PASS, `Tracking and branch governance validation passed.`
- `git diff --check -- docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md tracking/items/INIT-0102-rpg-maker-mz-skill-map-and-execution-rules.md tracking/items/EVO-MASTER.md memories/session/evo-progress.md`: PASS, Git line-ending warnings only.
- Product tests intentionally not run for this docs/tracking-only item.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds all downstream RPG Maker MZ UI/UX items.
Next executable item after validation: `INIT-0103-A` product interface blueprint.
