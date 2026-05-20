# INIT-0104 - Building map scenes and room layout contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0103
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Definir le plan du batiment FastJobCrawler.
- Definir les scenes RPG Maker MZ, leur decor, leurs portes, collisions, objets interactifs et transitions.
- Garantir que chaque piece correspond a une fonction produit reelle.


## Out of scope

- Pas de generation finale d'assets.
- Pas de Tier 2 tant que le Tier 1 n'est pas lisible.
- Pas de couloirs decoratifs sans fonction.


## Acceptance criteria

- [ ] Chaque scene a une mission UX claire.
- [ ] Chaque decor important mappe une donnee, action ou etat.
- [ ] Les collisions et chemins sont specifiques.
- [ ] Les transitions QG/Radar/Quetes/Forge/Campagnes/Journal sont decrites.


## Prompt executable

```markdown
ITEM : INIT-0104 - Building map scenes and room layout contract
BRANCHE AUTORISEE : dev
Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Framework. Definis les maps/scenes/rooms sans implementation large. Docs only sauf generation de manifests si explicitement autorisee.
```

## Prompt slices

### A - floor plan
Definir le plan compact.

### B - room contracts
Definir chaque piece.

### C - transitions/collisions
Definir collisions, portes, objets interactifs.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds assets, events and vertical-slice prototype.
