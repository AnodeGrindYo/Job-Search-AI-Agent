# INIT-0108 - Assets, spritesheets, tilesets, animation and collision contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0104, INIT-0105
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Definir spritesheets employes de bureau, personnages, portraits, tilesets, props, objets interactifs, collisions et animations.
- Integrer les contraintes issues des prototypes spritesheet : pixel-art crisp, fond transparent, grille parametrable, hitboxes propres, preview jouable.
- Definir budget d'animations par personnage/piece.


## Out of scope

- Pas de damier comme faux fond transparent.
- Pas de personnages remplaces par erreur.
- Pas de spritesheets inutilisables en runtime.


## Acceptance criteria

- [ ] Chaque asset a dimensions, grille, nommage, animation et usage runtime.
- [ ] Les collisions/hitboxes sont decrites.
- [ ] Les frames sont testables dans un previewer.
- [ ] Les objets interactifs ont etats normal/hover/active/blocked.


## Prompt executable

```markdown
ITEM : INIT-0108 - Assets, spritesheets, tilesets, animation and collision contract
BRANCHE AUTORISEE : dev
Utilise 2D Game Development et RPG Maker MZ MCP server. Verrouille assets/spritesheets/tilesets/collisions/animations. Docs only.
```

## Prompt slices

### A - asset inventory
Lister familles et dimensions.

### B - animation/collision rules
Definir frames, FPS, hitboxes.

### C - import validation
Definir preview et tests visuels.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds vertical slice and visual validation.
