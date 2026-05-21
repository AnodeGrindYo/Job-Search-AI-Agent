# INIT-0103 - RPG Maker MZ product interface blueprint — industrial agentic correction

## Metadata

- Status: CURRENT / REWORK FROM AGENTIC CORRECTION
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0102
- Commits: 79d6ec2, e637dcb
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

- Consolider le blueprint produit corrigé.
- Définir l'interface comme command center d'agents autonomes.
- Remplacer les unités centrales offre/candidature par campagne/lot/règle/exception/agent/pipeline.
- Définir la boucle produit : doctrine -> campagne -> pipeline -> exceptions batch -> apprentissage -> preuves.

## Out of scope

- Pas de prototype jouable dans cet item.
- Pas d'écran centré sur une liste d'offres comme boucle principale.
- Pas de validation candidature par candidature.

## Acceptance criteria

- [ ] Le blueprint explique que FastJobCrawler traite des centaines de candidatures par campagne.
- [ ] Toutes les salles principales sont command-center oriented.
- [ ] La validation humaine est batch/exception/policy-driven.
- [ ] INIT-0104 et INIT-0109 reçoivent des consignes d'implémentation corrigées.

## Correction notes

- INIT-0103 reste l'item historique deja execute, mais son autorite de conception doit etre reprise depuis la correction agentique.
- La suite ne doit pas sauter directement a `INIT-0109-A` tant que la nouvelle version de `INIT-0103` n'a pas ete consolidee et cloturee proprement.



## Prompt executable

```markdown
ITEM: INIT-0103-A — consolidate industrial agentic campaign-first product interface blueprint
BRANCH: dev
Use RPG Maker MZ MCP server, Game Mechanics Designer, Game Design Architect, Game Design Framework, Game Design Research.
Replace manual quest/job/application framing with agentic campaign-first command-center framing. Docs/tracking only. No code.
```
