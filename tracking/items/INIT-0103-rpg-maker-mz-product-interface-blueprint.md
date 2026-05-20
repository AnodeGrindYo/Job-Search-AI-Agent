# INIT-0103 - RPG Maker MZ product interface blueprint

## Metadata
- Status: PLANNED
- Phase: support / RPG Maker MZ UIUX track
- Branch: dev
- Depends on: INIT-0102
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md, docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md, docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md

## MCP / skills exacts a utiliser
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- Game Design Architect — `https://mcpmarket.com/tools/skills/game-design-architect`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`

## Context

Cet item appartient a la voie RPG Maker MZ UI/UX. Il utilise les specifications produites pour FastJobCrawler : batiment top-down, pieces metier, personnages employes de bureau, menus lisibles, notifications hierarchisees, consentements explicites et branchement sur la couche `/api/v1/game/*`.

## Scope

- Convertir les mecanismes deja definis en blueprint implementeur : espace, temps, objets, actions, regles, competence, chance.
- Definir la boucle principale `observer -> choisir -> comprendre -> agir -> feedback -> notification -> nouvel etat`.
- Definir les canaux d'information : spatial, visuel, textuel, numerique, sonore/haptique, journal.


## Out of scope

- Pas de map RPG Maker concrete.
- Pas d'assets.
- Pas de code.


## Acceptance criteria

- [ ] Les sept mecaniques sont documentees de maniere implementable.
- [ ] Chaque mecanique pointe vers un usage API ou un etat UI.
- [ ] La boucle d'interaction est testable.
- [ ] Les consentements et effets reels sont traites comme regles de jeu non negociables.


## Prompt executable

```markdown
ITEM : INIT-0103 - RPG Maker MZ product interface blueprint
BRANCHE AUTORISEE : dev
Utilise Game Mechanics Designer, Game Design Framework et Game Design Architect. Transforme les specs FastJobCrawler en blueprint d'interface jouable et actionnable. Docs only.
```

## Prompt slices

### A - mechanics consolidation
Consolider les mecanismes.

### B - interaction loop
Verrouiller la boucle et les canaux.

### C - done criteria
Definir la definition de done UX.


## Work log
- Item cree pour rendre executable la voie UI/UX RPG Maker MZ sans deriver vers un dashboard decoratif ni vers un RPG fantasy generique.

## Verification notes
- Tant que l'item est un contrat/design, validation docs/tracking uniquement.
- Quand l'item devient implementation, ajouter une validation humaine visible, pas seulement des tests techniques.

## Follow-up notes
Feeds room/layout and menu/HUD items.
