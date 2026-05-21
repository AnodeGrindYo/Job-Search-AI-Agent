# INIT-0108 - Command-center assets, spritesheets, tilesets, animation and collision contract

## Metadata

- Status: CORRECTED CONSTRAINT
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0104, INIT-0105, INIT-0106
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

- Définir assets pour command center : consoles, pipeline, agents, écrans, racks, archives, consent gates.
- Définir sprites employés/agents de bureau compatibles top-down.
- Définir animations de débit, queues, erreurs, alertes, preuves.
- Définir collisions/hitboxes de meubles et consoles.

## Out of scope

- Pas de spritesheet inutilisable avec faux damier.
- Pas de personnage remplacé ou style incohérent.
- Pas d'animations décoratives qui contredisent l'état pipeline.

## Acceptance criteria

- [ ] Chaque asset a usage, taille, grille, animation, collision.
- [ ] Les consoles interactives sont lisibles.
- [ ] Les états normal/active/blocked/error sont définis.
- [ ] Les assets servent le command center, pas une agence d'emploi.



## Prompt executable

```markdown
ITEM: INIT-0108-A — define command-center asset, tileset, spritesheet, animation and collision contract
BRANCH: dev
Use RPG Maker MZ MCP server and 2D Game Development.
Create asset contract for industrial agentic command center, pipeline floor and batch exception UX.
```
