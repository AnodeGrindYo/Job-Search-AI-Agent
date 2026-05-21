# INIT-0107 - API/workflow to RPG Maker data, event and switch contract

## Metadata

- Status: CORRECTED CONSTRAINT
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103, INIT-0106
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

- Mapper les concepts API/workflow vers variables/switches/common events RPG Maker MZ.
- Prévoir des placeholders pour campagne, lots, agents, exceptions, consentements.
- Garder la source de vérité côté backend.
- Définir un adapter safe pour demo/stub/connected.

## Out of scope

- Pas de DB métier persistante dans RPG Maker.
- Pas d'appel réel réseau/LLM/email/SHEETS sans gate.
- Pas de hardcode qui contredit l'API.

## Acceptance criteria

- [ ] Variables/switches nommés stablement.
- [ ] Common events pour dry-run campaign, pause/resume, exception batch, proof pack stub.
- [ ] Mapping clair vers `/game`, `/workflow`, `/dashboard`, `/analytics`.
- [ ] Mode stub visible et honnête.



## Prompt executable

```markdown
ITEM: INIT-0107-A — map workflow/game API to RPG Maker switches, variables, common events and safe adapter
BRANCH: dev
Use RPG Maker MZ MCP server, Game Design Research and 2D Game Development.
Map industrial campaign concepts to RPG Maker data/events. No real external actions.
```
