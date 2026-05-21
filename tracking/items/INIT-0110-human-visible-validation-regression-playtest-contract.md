# INIT-0110 - Volume, batch, exception and human-visible validation contract

## Metadata

- Status: PLANNED
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0109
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

- Définir validation visible du gameplay agentique.
- Tester compréhension en cold-read : campagne, agents, pipeline, exceptions, preuves.
- Tester volume : centaines d'objets simulés sans UI unitaire obligatoire.
- Tester erreurs/consentements/stub/degraded.

## Out of scope

- Pas de validation limitée à "la map se lance".
- Pas de screenshot unique sans états alternatifs.
- Pas de claim de succès si le testeur pense devoir traiter les candidatures une par une.

## Acceptance criteria

- [ ] Parcours humain complet en moins de 3 minutes.
- [ ] Le testeur comprend campagne/batch/exception.
- [ ] Les états error/blocked/consent/stub sont couverts.
- [ ] Un rapport de validation standard est défini.



## Prompt executable

```markdown
ITEM: INIT-0110-A — define human-visible validation for industrial agentic RPG Maker vertical slice
BRANCH: dev
Use Game Design Framework, 2D Game Development and Game Design Research.
Define validation for campaign-first, batch-first, exception-based prototype including volume simulation and cold-read UX.
```
