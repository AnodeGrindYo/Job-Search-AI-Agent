# 16 - Phase 10 RPG Maker MZ UI/UX skill map — agentic correction


## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## 1. Rôle du document

Ce document remplace le cadrage initial trop orienté recherche d'emploi manuelle.
Il verrouille l'usage de RPG Maker MZ et des skills MCPMarket pour construire un prototype de command center agentique.

## 2. Source de vérité produit

Source de vérité : backend Python FastJobCrawler + couche game/workflow.

Endpoints/concepts clés :

- `/api/v1/game/session`
- `/api/v1/game/consent`
- `/api/v1/game/state`
- `/api/v1/game/commands/scan`
- `/api/v1/game/commands/qualify`
- `/api/v1/game/commands/build-drafts`
- `/api/v1/game/commands/pause`
- `/api/v1/game/commands/resume`
- `/api/v1/workflow/start`
- `/api/v1/workflow/step`
- `/api/v1/workflow/status`
- workflow budgets : `max_sources_expand`, `max_candidate_promotions`, `max_sources_crawl`, `max_cv_generations`, `max_motivation_letters`
- workflow steps : `auto_apply`, `followup_dispatch`, `response_detection`, `sheets_sync`

## 3. Pack obligatoire


## MCP / skills exacts à utiliser

- RPG Maker MZ MCP server — `https://mcpmarket.com/server/rpg-maker-mz`
- 2D Game Development — `https://mcpmarket.com/tools/skills/2d-game-development`
- Game Mechanics Designer — `https://mcpmarket.com/tools/skills/game-mechanics-designer`
- Game Design Framework — `https://mcpmarket.com/tools/skills/game-design-framework`
- Game Design Architect — `https://mcpmarket.com/tools/skills/game-design-architect`
- Game Design Research — `https://mcpmarket.com/tools/skills/game-design-research`


## 4. Usage exact des skills

| Skill | Usage corrigé |
|---|---|
| RPG Maker MZ MCP server | créer maps/events/database placeholders pour un command center, pas un RPG de quêtes manuelles |
| 2D Game Development | garantir map compacte, collisions, lisibilité pipeline, sprites agents et consoles |
| Game Mechanics Designer | concevoir campagnes, lots, règles, seuils, exceptions, agents, débit |
| Game Design Framework | vérifier clarté, motivation, feedback, satisfaction et fit industriel |
| Game Design Architect | maintenir l'architecture gameplay campagne-first et progression d'autonomie |
| Game Design Research | relire docs API/UI/tracking pour éviter de réinventer une recherche manuelle |

## 5. Règle d'exécution par item

- INIT-0102 : verrouiller cette correction et les skills.
- INIT-0103 : blueprint produit command center agentique.
- INIT-0104 : plan compact du bâtiment command center.
- INIT-0105 : agents, rôles et dialogues système.
- INIT-0106 : HUD/menus batch/campagne/exception.
- INIT-0107 : mapping API/workflow vers variables/switches/events.
- INIT-0108 : assets command center, pipeline, agents, consoles.
- INIT-0109 : verticale jouable command center.
- INIT-0110 : validation volume/batch/exception/playtest.
- INIT-0111 : décision moteur après preuve jouable.

## 6. Interdits

- concevoir un flux one-application-at-a-time ;
- faire de la quest board l'écran principal ;
- faire de la forge CV la boucle centrale ;
- imposer des validations unitaires ;
- cacher les consentements réels ;
- présenter des données fictives comme connectées.
