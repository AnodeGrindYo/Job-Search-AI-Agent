# INIT-0107 - API to RPG Maker data/event/switch contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0102, INIT-0106
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Mapper les objets API vers RPG Maker MZ database, variables, switches, common events, map events et plugin JS.
- Definir un adaptateur API local pour `/api/v1/game/*`.
- Definir la difference demo/stub/degraded/connected.


## Out of scope

- Pas d'action externe sans consentement.
- Pas de DB locale remplacee par RPG Maker.
- Pas de hardcode durable de donnees metier.


## Acceptance criteria

- [ ] Chaque endpoint game utile a un binding UI/RPG Maker propose.
- [ ] Chaque switch/variable a un nom stable.
- [ ] Les common events sont bornes et testables.
- [ ] Le mode demo ne pollue pas le mode reel.


## Prompt executable

```markdown
ITEM : INIT-0107 - API to RPG Maker data/event/switch contract
BRANCHE AUTORISEE : dev
Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Research. Mappe API -> RPG Maker MZ database/events/switches/variables/plugin JS. Docs only.
```

## Prompt slices

### A - API inventory
Lister endpoints et payloads.

### B - RPG Maker model mapping
Definir database/switches/variables/events.

### C - adapter contract
Definir le bridge HTTP ou stub.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds prototype implementation.
