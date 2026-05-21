# INIT-0109 - Playable vertical slice RPG Maker MZ agentic command center

## Metadata

- Status: PLANNED
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0104, INIT-0106, INIT-0107, INIT-0108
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

- Implémenter une verticale jouable de command center.
- Le joueur se déplace, ne traverse pas les meubles, interagit avec des consoles.
- Le joueur lance une campagne dry-run stub, observe le pipeline, consulte agents, traite une exception batch, ouvre preuves/consentements.
- Les interactions sont mappées explicitement aux futures commandes API/workflow.

## Out of scope

- Pas d'envoi réel.
- Pas de campagne réelle sans consentements et adapter safe.
- Pas de validation candidature par candidature.
- Pas de map décorative non testable.

## Acceptance criteria

- [ ] Player movement + collisions fonctionnels.
- [ ] Consoles : Doctrine, Campaign, Agent Board, Pipeline Board, Exception Queue, Observability, Proof Archive, Consent.
- [ ] Dry-run campaign stub change des compteurs visibles.
- [ ] Exception batch action met à jour le journal.
- [ ] Manual test path documenté.



## Prompt executable

```markdown
ITEM: INIT-0109-A — implement first playable FastJobCrawler agentic command-center vertical slice
BRANCH: dev
Use RPG Maker MZ MCP server, 2D Game Development, Game Design Framework and Game Mechanics Designer.
Implement a compact top-down command-center prototype with campaign dry-run, agent board, pipeline board, exception batch and proof archive placeholders. Never implement one-application-at-a-time validation.
```
