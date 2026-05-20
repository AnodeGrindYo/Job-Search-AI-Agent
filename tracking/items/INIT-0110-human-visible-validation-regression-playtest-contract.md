# INIT-0110 - Human-visible validation, regression and playtest contract

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0106, INIT-0108, INIT-0109
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Definir la validation humaine visible : captures, parcours, matrix d'etats, resize, lisibilite, consentement, erreurs.
- Definir les tests de regression visuelle/playable smoke.
- Definir ce que Codex doit rapporter apres chaque item implementation.


## Out of scope

- Pas de validation limitee a 'aucune exception'.
- Pas de screenshot unique qui ignore les etats erreurs/vides.
- Pas de claims de completion sans parcours humain.


## Acceptance criteria

- [ ] Checklist de validation par piece.
- [ ] Parcours testables bout en bout.
- [ ] Captures/cas attendus definis.
- [ ] Rapport final standardise.


## Prompt executable

```markdown
ITEM : INIT-0110 - Human-visible validation, regression and playtest contract
BRANCHE AUTORISEE : dev
Utilise Game Design Framework, 2D Game Development et Game Design Research. Definis validation visible et playtest contract. Docs/support only.
```

## Prompt slices

### A - validation matrix
Definir etats et parcours.

### B - screenshot/replay protocol
Definir captures et replays.

### C - reporting format
Definir rapport Codex obligatoire.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds all future implementation close criteria.
