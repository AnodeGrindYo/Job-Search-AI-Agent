# INIT-0111 - RPG Maker MZ to final engine cutover decision after agentic prototype

## Metadata

- Status: PLANNED
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0109, INIT-0110
- Commits: e637dcb
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`
  - `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`
  - `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md`
  - `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`
  - `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`
  - `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`


## MCP / skills exacts à utiliser

- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- Game Design Architect — `https://mcpmarket.com/tools/skills/game-design-architect`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`



## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## Scope

- Décider après prototype si RPG Maker MZ reste outil de prototypage, devient cible temporaire, ou est remplacé par Godot/React/native.
- Évaluer à partir de la preuve jouable agentique : volume UX, API integration, assets, packaging, maintainability.
- Documenter l'impact tracking sans casser l'historique Godot/Phase 10.

## Out of scope

- Pas de changement moteur implicite.
- Pas de suppression des contrats historiques.
- Pas de décision avant verticale agentique validée.

## Acceptance criteria

- [ ] Decision record clair.
- [ ] Critères : vitesse, UX, intégration API, assets, coût, maintenance, packaging.
- [ ] Impacts tracking listés.
- [ ] Prochaine chaîne d'items proposée.



## Prompt executable

```markdown
ITEM: INIT-0111-A — decide RPG Maker MZ prototype/cutover after agentic vertical slice validation
BRANCH: dev
Use Game Design Research, Game Design Architect and Game Design Framework.
Write decision record only after the agentic command-center prototype has been human-visible validated.
```
