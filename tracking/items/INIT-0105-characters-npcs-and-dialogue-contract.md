# INIT-0105 - Characters, NPCs and dialogue contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0103
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Definir le joueur, les employes de bureau, les guides de piece, Bud CEO poulpe, portraits et roles UX.
- Definir micro-dialogues courts, utiles, non intrusifs.
- Definir quand un PNJ parle, quand il se tait, et comment il aide sans ralentir.


## Out of scope

- Pas de lore fantasy.
- Pas de dialogues longs obligatoires.
- Pas de personnification qui masque les consequences reelles.


## Acceptance criteria

- [ ] Chaque personnage a un role UX clair.
- [ ] Chaque personnage a un sprite/portrait attendu.
- [ ] Les dialogues servent une action, un etat ou une erreur.
- [ ] Bud reste une mascotte de feedback, pas un tutoriel bavard.


## Prompt executable

```markdown
ITEM : INIT-0105 - Characters, NPCs and dialogue contract
BRANCHE AUTORISEE : dev
Utilise Game Mechanics Designer, Game Design Framework et RPG Maker MZ MCP server. Definis personnages, PNJ, portraits, sprites et micro-dialogues. Docs only.
```

## Prompt slices

### A - role roster
Lister personnages et roles.

### B - sprite/portrait contract
Definir assets attendus.

### C - dialogue rules
Definir microcopy et limites.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds asset production and scene implementation.
