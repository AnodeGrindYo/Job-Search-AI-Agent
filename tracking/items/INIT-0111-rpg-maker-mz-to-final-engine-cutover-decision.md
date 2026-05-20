# INIT-0111 - RPG Maker MZ to final engine cutover decision

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0109, INIT-0110
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`
- Game Design Architect — `https://mcpmarket.com/tools/skills/game-design-architect`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Comparer la voie RPG Maker MZ avec les contrats Godot existants apres prototype.
- Decider si RPG Maker MZ reste prototype, devient outil de generation, ou remplace la cible client.
- Documenter consequences sur tracking sans casser historique.


## Out of scope

- Pas de changement d'engine implicite.
- Pas de suppression des docs Godot historiques.
- Pas de promesse commerciale avant validation playable.


## Acceptance criteria

- [ ] Decision record clair.
- [ ] Critiques : vitesse, qualite, integrabilite API, assets, UX, packaging, maintenance.
- [ ] Impact tracking documente.
- [ ] Prochaine chaine d'items recommandee.


## Prompt executable

```markdown
ITEM : INIT-0111 - RPG Maker MZ to final engine cutover decision
BRANCHE AUTORISEE : dev
Utilise Game Design Research, Game Design Architect et Game Design Framework. Ecris une decision repo-native prototype-only/pivot/cutover apres validation de la verticale. Docs only.
```

## Prompt slices

### A - evidence review
Lire prototype et validations.

### B - decision matrix
Comparer options.

### C - tracking cutover
Proposer mise a jour tracking.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds possible future EVO chain or phase 10 cutover.
