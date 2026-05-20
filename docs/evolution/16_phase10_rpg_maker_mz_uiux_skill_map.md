# 16 - Phase 10 RPG Maker MZ UI/UX skill map

## 1. Role du document

Ce document ajoute une voie de production bornee pour realiser l'interface jouable FastJobCrawler avec RPG Maker MZ et Codex, sans effacer les contrats historiques du client Godot ni modifier l'architecture backend.

Il sert a indiquer, item par item, quelles skills Codex doit charger et pourquoi.

## 2. Source de verite produit

La source de verite reste le backend Python FastJobCrawler et la couche game :

- `GET /api/v1/game/session`
- `PUT /api/v1/game/session`
- `GET /api/v1/game/consent`
- `PUT /api/v1/game/consent`
- `GET /api/v1/game/state`
- `POST /api/v1/game/commands/scan`
- `POST /api/v1/game/commands/qualify`
- `POST /api/v1/game/commands/build-drafts`
- `POST /api/v1/game/commands/pause`
- `POST /api/v1/game/commands/resume`

Le prototype RPG Maker MZ ne doit jamais inventer un etat metier qui n'existe pas dans l'API. Les placeholders sont autorises uniquement s'ils sont explicitement marques comme demo, stub, degraded ou non connecte.

## 3. Pack MCP / skills obligatoire

| Outil | Role exact dans ce projet |
|---|---|
| RPG Maker MZ MCP server | Creer/modifier le projet RPG Maker MZ, maps, events, database, actors, skills, items, classes, assets et scenarios de maniere programmatique. |
| 2D Game Development | Garantir tilemaps, collisions, sprites, animations, camera, layering, transitions de salle, pixel-art crisp. |
| Game Mechanics Designer | Transformer les concepts FastJobCrawler en mecaniques de jeu : boucle scan -> qualifier -> forger -> candidater -> relancer -> apprendre. |
| Game Design Framework | Auditer chaque interaction selon Clarity, Motivation, Response, Satisfaction, Fit, et eviter le gameplay mou ou decoratif. |
| Game Design Architect | Garder une architecture de progression coherente : MDA, flow, progression, reward scheduling, maitrise, autonomie reelle. |
| Game Design Research | Lire les docs/tracking existants, extraire seulement les contraintes pertinentes, eviter les contradictions et les inventions. |

### 3.1 References exactes a conserver

| Outil | Reference stable |
|---|---|
| RPG Maker MZ MCP server | `https://mcpmarket.com/server/rpg-maker-mz` |
| 2D Game Development | `https://mcpmarket.com/tools/skills/2d-game-development` |
| Game Mechanics Designer | `https://mcpmarket.com/tools/skills/game-mechanics-designer` |
| Game Design Framework | `https://mcpmarket.com/tools/skills/game-design-framework` |
| Game Design Architect | `https://mcpmarket.com/tools/skills/game-design-architect` |
| Game Design Research | `https://mcpmarket.com/tools/skills/game-design-research` |

Ces references sont des contraintes de tracking et de prompt. Elles ne remplacent pas les durable project docs du repo, ne creent pas de dependance runtime, et n'autorisent pas d'implementation si `EVO-MASTER.md` ne pointe pas explicitement vers un item implementation.

### 3.2 Difference MCP server / skills

| Type | Ce que cela autorise | Ce que cela n'autorise pas |
|---|---|---|
| MCP server RPG Maker MZ | Modifier un projet RPG Maker MZ, sa database, ses maps, ses events, ses assets et ses common events quand un item implementation l'autorise. | Decider seul du game design, bypasser `/api/v1/game/*`, inventer un etat metier, ou declencher une action externe. |
| Skill de design | Produire des contrats, matrices, prompts, checklists, decisions et analyses. | Modifier un projet RPG Maker MZ, ajouter du code produit, ou remplacer la validation repo-native. |
| Docs repo-native | Porter l'autorite durable et inspectable du projet. | Servir de preuve de runtime si aucun code/test/capture n'existe. |

## 4. Regle de selection des skills

| Type de tache | Skills a utiliser |
|---|---|
| Lire le tracking et produire un contrat | Game Design Research, Game Design Architect |
| Definir les mecaniques | Game Mechanics Designer, Game Design Framework, Game Design Architect |
| Definir une map ou une piece | RPG Maker MZ MCP server, 2D Game Development, Game Design Framework |
| Definir des PNJ/personnages | Game Mechanics Designer, Game Design Framework, RPG Maker MZ MCP server |
| Definir HUD/menu/overlay | Game Design Framework, 2D Game Development, Game Design Research |
| Implementer maps/events/database RPG Maker | RPG Maker MZ MCP server, 2D Game Development |
| Valider le gameplay visible | Game Design Framework, 2D Game Development, Game Design Research |

## 5. Mapping item -> skills -> resultat attendu

| Item | Skills obligatoires | Resultat attendu | Validation minimale |
|---|---|---|---|
| `INIT-0102` | Game Design Research, Game Design Architect, Game Mechanics Designer, Game Design Framework, 2D Game Development, RPG Maker MZ MCP server comme reference seulement | Skill map repo-native, difference MCP/skills, anti-patterns, checklist d'usage | Docs/tracking seulement; gouvernance tracking; aucun code jeu |
| `INIT-0103` | Game Mechanics Designer, Game Design Framework, Game Design Architect, Game Design Research | Blueprint d'interface jouable : espace, temps, objets, actions, regles, competence, chance, boucle d'interaction | Chaque mecanique pointe vers un etat UI ou une famille API existante/projetee |
| `INIT-0104` | RPG Maker MZ MCP server, 2D Game Development, Game Design Framework, Game Design Research | Contrat maps/scenes/pieces/portes/collisions/interactables du batiment | Plan compact, transitions, collision/interactions separees, aucune salle Tier 2 non autorisee |
| `INIT-0105` | Game Mechanics Designer, Game Design Framework, RPG Maker MZ MCP server, Game Design Research | Contrat personnages, PNJ, portraits, sprites et micro-dialogues | Chaque personnage sert une action, un etat, une erreur ou une orientation |
| `INIT-0106` | Game Design Framework, 2D Game Development, Game Design Research | Contrat HUD, menus, overlays, notifications, consentements, etats transversaux | Etats loading/empty/partial/ready/running/blocked/error/degraded/success/cancelled couverts |
| `INIT-0107` | RPG Maker MZ MCP server, 2D Game Development, Game Design Research | Mapping API -> RPG Maker MZ database/events/switches/variables/plugin JS | Aucun hardcode durable; demo/stub/degraded/connected separes |
| `INIT-0108` | 2D Game Development, RPG Maker MZ MCP server, Game Design Framework | Contrat spritesheets, tilesets, props, hitboxes, animations, import rules | Dimensions/grilles/animations/collisions/preview explicitement testables |
| `INIT-0109` | RPG Maker MZ MCP server, 2D Game Development, Game Design Framework, Game Mechanics Designer, Game Design Research | Vertical slice jouable QG -> Radar -> Quetes -> Forge -> Journal | Mouvement, collisions, interactions, feedback, connected/stub/degraded visibles; aucune action externe non confirmee |
| `INIT-0110` | Game Design Framework, 2D Game Development, Game Design Research | Contrat de validation humaine visible, regression et playtest | Parcours, captures, resize, erreurs, consentements, checklist par piece |
| `INIT-0111` | Game Design Research, Game Design Architect, Game Design Framework | Decision prototype-only / tool lane / engine pivot | Decision fondee sur evidence, impact tracking documente, aucune suppression historique implicite |

## 6. Mapping par type de livrable

| Livrable | Skills | Sortie attendue | Fichiers cibles probables |
|---|---|---|---|
| Contrat de mecaniques | Game Mechanics Designer, Game Design Framework, Game Design Architect | Tables de mecanique, verbes, etats, risques, feedback | `docs/evolution/`, `tracking/items/` |
| Contrat de map | RPG Maker MZ MCP server, 2D Game Development, Game Design Framework | Floor plan, room contract, doors, collisions, interactables | `docs/evolution/`, puis projet RPG Maker seulement quand autorise |
| Contrat PNJ/dialogue | Game Mechanics Designer, Game Design Framework, RPG Maker MZ MCP server | Roster, role UX, sprite/portrait needs, dialogue rules | `docs/evolution/`, asset backlog |
| Contrat HUD/menus | Game Design Framework, 2D Game Development, Game Design Research | HUD inventory, overlays, state matrix, notification priority | `docs/evolution/`, validation docs |
| Mapping API/RPG Maker | RPG Maker MZ MCP server, Game Design Research, 2D Game Development | Stable variables, switches, common events, adapter boundary | `docs/evolution/`, future plugin docs |
| Implementation RPG Maker | RPG Maker MZ MCP server, 2D Game Development | Project files, maps, events, database, plugin bridge | Future item only, never during docs-only contracts |
| Validation visible | Game Design Framework, 2D Game Development, Game Design Research | Playtest protocol, screenshots, replay checklist, human-readable report | `docs/evolution/`, validation artifacts if intentionally versioned |
| Cutover decision | Game Design Research, Game Design Architect, Game Design Framework | Decision record and next tracking chain | `docs/evolution/`, `tracking/items/EVO-MASTER.md` |

## 7. Documents a lire avant chaque item

| Item range | Documents obligatoires |
|---|---|
| Tous `INIT-0102` a `INIT-0111` | `tracking/items/EVO-MASTER.md`, item courant, `memories/session/evo-progress.md`, `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`, `docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md`, `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md` |
| Interface et gameplay | `docs/design/fastjobcrawler_gameplay_interface_spec.md`, `docs/design/fastjobcrawler_rpg_maker_mz_uiux_direction.md`, `docs/design/production/workbook_exports/all_sheets.md` |
| API ou consentements | `docs/reference/fastjobcrawler_api_reference_v1.md`, `docs/api_reference.md` si present |
| Building / room / collision | `docs/evolution/15_phase10_fastjobcrawler_building_interaction_spec.md` si present, plus docs phase 10 historiques pertinentes |

## 8. Checklist d'usage avant appel MCP ou implementation

- Verifier que `EVO-MASTER.md` pointe vers un item implementation, pas seulement un contrat.
- Verifier que le scope autorise explicitement des fichiers RPG Maker MZ ou un repertoire de projet.
- Verifier que l'action ne modifie pas `src/`, `tests/`, workflows, requirements ou code produit sauf demande explicite du tracker.
- Verifier que les etats demo, stub, degraded et connected sont distincts.
- Verifier qu'aucune action externe n'est possible sans consentement, dry-run ou preview.
- Verifier que la validation attendue contient une preuve humaine visible, pas seulement l'absence d'exception.
- Verifier que les artifacts temporaires ne sont pas ajoutes au commit sans intention explicite.

## 9. Interdictions

- Ne pas utiliser les related skills generiques de la page RPG Maker MZ comme pack par defaut : `GH Issues Auto-Fixer`, `Discord Integration`, `React Code Fix & Linter` ne sont pas les bons outils pour ce prototype RPG Maker MZ.
- Ne pas appeler cela un serious game.
- Ne pas remplacer le backend par du JSON hardcode dans RPG Maker MZ.
- Ne pas utiliser le MCP RPG Maker MZ pour generer une fantasy RPG de zero.
- Ne pas creer de combat, inventaire ou classes fantasy sans mapping direct a FastJobCrawler.
- Ne pas faire de PNJ bavards qui ralentissent les actions.
- Ne pas masquer les consentements derriere du lore.
- Ne pas faire du MCP RPG Maker MZ une source de verite metier.
- Ne pas utiliser des tables API brutes comme UI finale.
- Ne pas annoncer un prototype jouable sans mouvement, collisions, interactions et feedback visibles.
- Ne pas presenter des donnees sample comme live backend.
- Ne pas supprimer ou superseder les contrats Godot historiques sans decision `INIT-0111`.

## 10. Resultat attendu

La chaine `INIT-0102` a `INIT-0111` doit aboutir a un prototype jouable top-down, avec :

- un batiment compact FastJobCrawler ;
- un personnage joueur ;
- des employes de bureau stylises ;
- des pieces clairement identifiables ;
- des menus lisibles ;
- des notifications hierarchisees ;
- des interactions branchees ou branchables sur `/api/v1/game/*` ;
- une validation humaine visible de chaque ecran important.

## 11. Statut INIT-0102

Ce document verrouille le pack MCP/skills initial et le mapping item -> skills de la voie RPG Maker MZ UIUX.

Les items suivants doivent utiliser cette cartographie comme point de depart. Toute modification du pack doit etre tracee dans l'item courant, `EVO-MASTER.md`, et la memoire de session.
