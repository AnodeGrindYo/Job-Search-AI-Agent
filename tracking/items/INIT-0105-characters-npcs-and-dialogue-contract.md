# INIT-0105 - Agents, operators, NPCs and dialogue contract

## Metadata

- Status: CORRECTED CONSTRAINT
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103, INIT-0104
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

- Définir les personnages comme agents/fonctions du pipeline.
- Définir le Player Operator.
- Définir les micro-dialogues utiles : statut, blocage, exception, consentement, preuve.
- Donner à chaque agent une file, un état, une erreur possible et une action de supervision.

## Out of scope

- Pas de PNJ donnant des quêtes d'emploi classiques.
- Pas de dialogues longs décoratifs.
- Pas de personnages qui remplacent l'automatisation par du manuel.

## Acceptance criteria

- [ ] Chaque personnage correspond à une fonction pipeline.
- [ ] Chaque dialogue explique une action réelle ou un état utile.
- [ ] Les agents montrent le débit, les erreurs et les queues.



## Prompt executable

```markdown
ITEM: INIT-0105-A — define agent/operator character and dialogue contract
BRANCH: dev
Use Game Mechanics Designer, Game Design Framework and 2D Game Development.
Define visual agent roles and concise system dialogues for industrial campaign supervision. No manual job-search NPC quests.
```
