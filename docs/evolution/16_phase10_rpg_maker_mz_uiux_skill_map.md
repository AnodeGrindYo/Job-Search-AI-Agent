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

## 5. Interdictions

- Ne pas utiliser les related skills generiques de la page RPG Maker MZ comme pack par defaut : `GH Issues Auto-Fixer`, `Discord Integration`, `React Code Fix & Linter` ne sont pas les bons outils pour ce prototype RPG Maker MZ.
- Ne pas appeler cela un serious game.
- Ne pas remplacer le backend par du JSON hardcode dans RPG Maker MZ.
- Ne pas utiliser le MCP RPG Maker MZ pour generer une fantasy RPG de zero.
- Ne pas creer de combat, inventaire ou classes fantasy sans mapping direct a FastJobCrawler.
- Ne pas faire de PNJ bavards qui ralentissent les actions.
- Ne pas masquer les consentements derriere du lore.

## 6. Resultat attendu

La chaine `INIT-0102` a `INIT-0111` doit aboutir a un prototype jouable top-down, avec :

- un batiment compact FastJobCrawler ;
- un personnage joueur ;
- des employes de bureau stylises ;
- des pieces clairement identifiables ;
- des menus lisibles ;
- des notifications hierarchisees ;
- des interactions branchees ou branchables sur `/api/v1/game/*` ;
- une validation humaine visible de chaque ecran important.
