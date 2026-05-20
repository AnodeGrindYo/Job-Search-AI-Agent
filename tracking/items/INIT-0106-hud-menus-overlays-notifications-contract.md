# INIT-0106 - HUD, menus, overlays and notifications contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0103
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Definir HUD permanent, menus, overlays, inspecteurs, journal, toasts, badges et modales de consentement.
- Definir les etats loading/empty/partial/ready/running/blocked/error/degraded/success/cancelled.
- Definir lisibilite desktop/mobile et clavier/manette/souris.


## Out of scope

- Pas d'UI decorative sans action.
- Pas de police illisible.
- Pas de consentement transforme en blague.


## Acceptance criteria

- [ ] Chaque menu a un role et une sortie claire.
- [ ] Chaque notification a une priorite.
- [ ] Chaque action sensible a une modal explicite.
- [ ] Les erreurs techniques sont traduites en message humain avec code repliable.


## Prompt executable

```markdown
ITEM : INIT-0106 - HUD, menus, overlays and notifications contract
BRANCHE AUTORISEE : dev
Utilise Game Design Framework, 2D Game Development et Game Design Research. Definis HUD/menus/overlays/notifications et etats UX. Docs only.
```

## Prompt slices

### A - HUD/menu inventory
Lister composants.

### B - states matrix
Mapper les etats.

### C - notification and consent UX
Definir priorites et modales.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds implementation and validation.
