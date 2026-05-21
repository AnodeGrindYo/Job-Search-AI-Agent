# 17 - Phase 10 RPG Maker MZ interface implementation contract

> Superseded by `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`.
> This document is retained only as historical context. It must not be used as execution authority for
> the RPG Maker MZ lane because it predates the campaign-first, batch-first, exception-based correction.

## 1. Intention

Le prototype RPG Maker MZ doit rendre FastJobCrawler jouable sous forme de batiment top-down. Le joueur marche dans un espace fonctionnel ou chaque piece correspond a une partie de l'automatisation reelle.

Le resultat attendu n'est pas un dashboard deguise en pixel art. C'est une interface spatialisee, lisible, actionnable, honnete, et reliee aux donnees/metiers FastJobCrawler.

## 2. Pieces du batiment

| Piece | Fonction produit | API principale | Interaction principale |
|---|---|---|---|
| Hall / QG | Etat global, readiness, machine | `/game/state`, `/game/session` | Comprendre l'etat et choisir la prochaine action |
| Salle de controle | Worker, pause, resume, erreurs | `/game/state`, `/game/commands/pause`, `/game/commands/resume` | Controler la machine sans la casser |
| Radar | Sources et scan | `/game/commands/scan`, `/game/state` | Scanner le marche |
| Scanner | Candidates sources | `/candidates`, puis futur facade game | Examiner/promouvoir les signaux |
| Tableau des quetes | Offres qualifiees | `/game/state`, `/openings` | Choisir une opportunite |
| Forge | CV, lettres, brouillons | `/game/commands/build-drafts`, `/cv/*` | Produire des artefacts de candidature |
| Bureau campagnes | Candidatures, dry-run, envoi | `/applications/*`, `/game/consent` | Preparer/envoyer sous controle explicite |
| Journal | Relances, reponses, feedback | `/learning/*`, `/applications/*`, `/followup` | Lire les signaux et apprendre |
| Salle entretien | Simulations/preparation | `/interview/*` | S'entrainer pour les entretiens |
| Archives | preuves, exports, Sheets | `/admin/reporting/*`, `/admin/exports/*` | Produire des preuves et exports controles |
| Parametres / consentements | Mode demo/reel, permissions | `/game/session`, `/game/consent` | Gouverner ce que la machine a le droit de faire |

## 3. Personnages

| Personnage | Role UX | Scene principale | Fonction |
|---|---|---|---|
| Player | Avatar du joueur | Toutes | Explorer et agir |
| L'Operateur Machine | Guide salle controle | QG / controle | Explique l'etat worker sans jargon |
| La Radariste | Guide sources | Radar | Explique couverture, scan, erreurs reseau |
| L'Archiviste | Guide preuves | Journal / archives | Explique preuves, exports, historique |
| Le Forgeron Papier | Guide CV/lettres | Forge | Transforme opportunites en documents |
| La Strategiste Campagnes | Guide candidatures | Bureau campagnes | Explique dry-run, envoi, consentement |
| Le Coach Entretien | Guide preparation | Salle entretien | Transforme une opportunite en entrainement |
| Bud, CEO poulpe | Mascotte non bloquante | QG | Feedback emotionnel court, pas de tutoriel long |

Les personnages doivent etre des employes de bureau stylises, pas des personnages fantasy. Leur role est de rendre les modules comprehensibles et de diminuer la violence administrative ressentie, pas de masquer les enjeux reels.

## 4. Menus / UI

### HUD permanent

- mode : demo / reel ;
- etat backend : connected / degraded / stub ;
- etat machine : idle / running / stopping ;
- readiness joueur ;
- opportunites qualifiees ;
- brouillons ;
- candidatures envoyees ;
- relances dues ;
- dernier evenement.

### Menus principaux

| Menu | But | Contraintes |
|---|---|---|
| Pause / systeme | Quitter, options, reset preferences | Ne pas declencher de workflows |
| Journal | Lire notifications et historique | Severite claire, pas de bruit |
| Carte batiment | Rejoindre une piece | Tier 1 d'abord, pas de fausses portes |
| Inspecteur objet | Lire details d'un objet | Texte lisible, pas de table brute |
| Consentement | Valider action sensible | Ton clair, non ludifie a outrance |

## 5. Etats obligatoires par ecran

Chaque ecran ou piece doit avoir :

- loading ;
- empty ;
- partial ;
- ready ;
- running ;
- blocked ;
- error ;
- degraded ;
- success ;
- cancelled.

## 6. Boucle d'interaction

```text
Observer -> se deplacer -> interagir -> comprendre -> agir -> feedback -> notification -> nouvel etat
```

## 7. Definition de done UX

Une piece n'est pas terminee si elle se contente d'exister graphiquement. Elle est terminee seulement si :

- son role est compris en moins de 5 secondes ;
- l'action principale est visible ;
- les etats vides/erreur/bloques sont honnetes ;
- le retour apres action est visible ;
- un humain peut dire ce qui a change sans lire le code ;
- les effets reels sont explicites.
