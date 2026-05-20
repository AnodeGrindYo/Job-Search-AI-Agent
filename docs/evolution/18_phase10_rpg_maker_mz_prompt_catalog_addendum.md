# 18 - Phase 10 RPG Maker MZ prompt catalog addendum

## Usage

Ce document contient les prompts a integrer dans `docs/evolution/08_prompt_catalog.md` pour la voie RPG Maker MZ UI/UX. Il ne remplace pas le catalogue existant ; il ajoute une section a la fin.

## Guardrails globaux

Avant tout item `INIT-0102` a `INIT-0111`, Codex doit :

- lire `tracking/items/EVO-MASTER.md` ;
- lire `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md` ;
- lire `docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md` ;
- lire `docs/evolution/15_phase10_fastjobcrawler_building_interaction_spec.md` si present ;
- lire `docs/api_reference.md` ou `api_reference.md` pour verifier les endpoints ;
- ne pas modifier le code produit avant un item explicitement implementation ;
- rester sur `dev` ;
- ne pas modifier `.github/copilot-instructions.md`.

## Prompts resumés

### INIT-0102

```markdown
Travaille uniquement sur INIT-0102-A, puis INIT-0102-B, puis INIT-0102-C. Utilise Game Design Research, Game Design Architect, Game Mechanics Designer et le RPG Maker MZ MCP server comme contexte d'execution. Objectif : verrouiller le choix des skills et du MCP pour la voie RPG Maker MZ, sans implementer de jeu. Produis un skill map repo-native, un tableau item -> skills, et une liste d'interdictions anti-derapage.
```

### INIT-0103

```markdown
Travaille uniquement sur INIT-0103-A, puis INIT-0103-B, puis INIT-0103-C. Utilise Game Mechanics Designer, Game Design Framework et Game Design Architect. Objectif : transformer les specs FastJobCrawler en blueprint d'interface jouable : mecanique espace/temps/objets/actions/regles/competence/chance, boucle centrale, canaux d'information et definition of done UX.
```

### INIT-0104

```markdown
Travaille uniquement sur INIT-0104-A, puis INIT-0104-B, puis INIT-0104-C. Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Framework. Objectif : definir maps, scenes, pieces, decors, disposition, collisions, transitions et objets interactifs du batiment FastJobCrawler.
```

### INIT-0105

```markdown
Travaille uniquement sur INIT-0105-A, puis INIT-0105-B, puis INIT-0105-C. Utilise Game Mechanics Designer, Game Design Framework et RPG Maker MZ MCP server. Objectif : definir personnages, PNJ, portraits, sprites, roles UX, micro-dialogues et contraintes anti-bavardage.
```

### INIT-0106

```markdown
Travaille uniquement sur INIT-0106-A, puis INIT-0106-B, puis INIT-0106-C. Utilise Game Design Framework, 2D Game Development et Game Design Research. Objectif : definir HUD, menus, overlays, journal, notifications, consentements, erreurs, empty states et mobile/desktop readability.
```

### INIT-0107

```markdown
Travaille uniquement sur INIT-0107-A, puis INIT-0107-B, puis INIT-0107-C. Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Research. Objectif : mapper les concepts API FastJobCrawler vers database RPG Maker MZ, switches, variables, common events, events maps et plugin JS sans hardcoder de faux etats.
```

### INIT-0108

```markdown
Travaille uniquement sur INIT-0108-A, puis INIT-0108-B, puis INIT-0108-C. Utilise 2D Game Development et RPG Maker MZ MCP server. Objectif : verrouiller spritesheets, tilesets, collisions, hitboxes, animations, atlas, import rules et preview validation pour les employes de bureau et pieces FastJobCrawler.
```

### INIT-0109

```markdown
Travaille uniquement sur INIT-0109-A, puis INIT-0109-B, puis INIT-0109-C, puis INIT-0109-D. Utilise RPG Maker MZ MCP server, 2D Game Development, Game Design Framework et Game Mechanics Designer. Objectif : implementer une verticale jouable QG -> Radar -> Quetes -> Forge -> Journal avec placeholders honnetes et bridge API stub/adaptateur, sans action externe non confirmee.
```

### INIT-0110

```markdown
Travaille uniquement sur INIT-0110-A, puis INIT-0110-B, puis INIT-0110-C. Utilise Game Design Framework, 2D Game Development et Game Design Research. Objectif : creer validation visible : parcours testables, captures, checklist humaine, replay de navigation, erreurs, consentements, resize et lisibilite.
```

### INIT-0111

```markdown
Travaille uniquement sur INIT-0111-A, puis INIT-0111-B, puis INIT-0111-C. Utilise Game Design Research et Game Design Architect. Objectif : comparer la voie RPG Maker MZ avec les contrats Godot existants, decider prototype-only ou engine pivot, documenter le cutover sans casser l'historique.
```
