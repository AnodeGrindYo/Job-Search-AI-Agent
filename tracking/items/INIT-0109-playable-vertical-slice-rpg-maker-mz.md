# INIT-0109 - Playable vertical slice RPG Maker MZ

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0104, INIT-0106, INIT-0107, INIT-0108
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Creer une verticale jouable QG -> Radar -> Quetes -> Forge -> Journal.
- Implementer mouvement, collisions, interactions, menus, notifications et placeholders honnetes.
- Brancher ou stubber proprement `/api/v1/game/state`, `/game/session`, `/game/consent`, `/game/commands/scan`, `/qualify`, `/build-drafts`.


## Out of scope

- Pas d'envoi reel email.
- Pas d'exports reels.
- Pas de Tier 2 complet.
- Pas de large autopilot non confirme.


## Acceptance criteria

- [ ] Le joueur peut se deplacer sans passer a travers les meubles.
- [ ] Chaque piece Tier 1 est accessible et lisible.
- [ ] Chaque interaction principale donne feedback.
- [ ] Les etats API connected/stub/degraded sont visibles.
- [ ] Le prototype est rejouable sans etat cache incoherent.


## Prompt executable

```markdown
ITEM : INIT-0109 - Playable vertical slice RPG Maker MZ
BRANCHE AUTORISEE : dev
Utilise RPG Maker MZ MCP server, 2D Game Development, Game Design Framework et Game Mechanics Designer. Cree une verticale jouable bornee QG/Radar/Quetes/Forge/Journal apres levee explicite des gates d'implementation. Ne fais aucune action externe non confirmee.
```

## Prompt slices

### A - project scaffold and map
Creer le projet et la map.

### B - interactions and UI
Ajouter objets interactifs, menus et notifications.

### C - API adapter/stub
Ajouter bridge ou stub honnete.

### D - smoke playable
Validation humaine visible.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Must not start before docs/contracts and current master execution authority allow implementation.
