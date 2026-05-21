# INIT-0104 - Command-center map, scenes and room layout contract

## Metadata

- Status: CORRECTED CONSTRAINT
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103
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

- Définir une map compacte de command center.
- Décrire les salles : Lobby, Strategy, Campaign Control, Agent Operations, Pipeline, Exception Review, Observability, Proof Archive, Consent Safety.
- Définir disposition, collisions, interactables, transitions.
- Préparer une map implémentable RPG Maker MZ.

## Out of scope

- Pas de bâtiment type agence de recrutement.
- Pas de salle Quêtes/Forge comme centre principal.
- Pas de plan trop grand impossible à prototyper.

## Acceptance criteria

- [ ] Plan ASCII ou grille exacte.
- [ ] Liste des events par salle.
- [ ] Règles de collision/passability.
- [ ] Chemin testable en moins de 3 minutes.



## Prompt executable

```markdown
ITEM: INIT-0104-A — define compact FastJobCrawler agentic command-center floor plan
BRANCH: dev
Use RPG Maker MZ MCP server and 2D Game Development.
Define the compact building map for campaign supervision, agent operations, pipeline monitoring and batch exception review. No quest-board-first layout.
```
