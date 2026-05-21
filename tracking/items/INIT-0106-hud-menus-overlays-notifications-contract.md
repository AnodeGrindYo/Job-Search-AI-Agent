# INIT-0106 - HUD, menus, overlays and notifications for industrial campaigns

## Metadata

- Status: CORRECTED CONSTRAINT
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103, INIT-0104
- Commits: pending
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

- Définir HUD campagne active / pipeline / exceptions / consentements.
- Définir menus Doctrine, Campaign, Agent Board, Exception Queue, Observability, Proof Archive.
- Définir notifications par priorité et journal d'événements.
- Définir les états demo/stub/connected/degraded.

## Out of scope

- Pas de UI orientée sélection d'une offre individuelle comme écran principal.
- Pas de feedback visuel décoratif sans état pipeline réel.
- Pas de consentements cachés.

## Acceptance criteria

- [ ] Le HUD affiche campagne, machine state, exceptions, consentements et débit.
- [ ] Les batch actions sont premières classe.
- [ ] Les erreurs critiques ont recovery clair.
- [ ] Les notifications distinguent info/warning/critical/success.



## Prompt executable

```markdown
ITEM: INIT-0106-A — define campaign HUD, batch menus, overlays and notification contract
BRANCH: dev
Use Game Design Framework and 2D Game Development.
Design menus for campaign-first, batch-first, exception-based supervision. No one-application-at-a-time UX.
```
