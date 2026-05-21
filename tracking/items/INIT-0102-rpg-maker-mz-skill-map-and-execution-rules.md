# INIT-0102 - RPG Maker MZ skill map and execution rules — agentic correction

## Metadata

- Status: DONE / CORRECTED
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0101
- Commits: b10fb7d, pending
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

- Verrouiller le pack MCP/skills exact.
- Corriger explicitement le cadrage gameplay : campaign-first, batch-first, policy-first, exception-based.
- Interdire la validation manuelle candidature par candidature comme flux normal.
- Définir que les items suivants produisent une verticale command center, pas un dashboard gamifié.

## Correction notes

- INIT-0102 reste l'item historique deja commite.
- Cette correction remplace son cadrage UIUX par le cadrage agentique industriel.
- Le prochain travail executable ne doit pas rouvrir INIT-0102.

## Out of scope

- Pas d'implémentation runtime.
- Pas de nouvelle branche.
- Pas de modification code produit.

## Acceptance criteria

- [x] Les six skills exactes sont listées.
- [x] La règle anti one-by-one est explicite.
- [x] Le prochain item executable est corrige vers INIT-0109-A pour la verticale command-center.
- [x] Le fichier reste compatible avec le tracking existant même si INIT-0102 est déjà DONE.



## Prompt executable

```markdown
ITEM: INIT-0102 — RPG Maker MZ skill map and execution rules agentic correction
BRANCH: dev
Use Game Design Research and Game Design Architect.
Update only docs/tracking authority. Ensure the RPG Maker MZ track is campaign-first, batch-first, policy-first, exception-based. Do not implement runtime.
```
