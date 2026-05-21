# FastJobCrawler — Agentic command center gameplay specification


## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## 1. Product fantasy

FastJobCrawler est un centre de commandement d'autonomie professionnelle.
Le joueur ne fait pas de la recherche d'emploi : il pilote une infrastructure d'agents qui découvre, qualifie, prépare, envoie, relance, suit, apprend et archive à grande échelle.

La fantasy correcte est :

> Je ne remplis pas des candidatures. Je déploie une machine agentique qui mène des campagnes industrielles sous mes règles.

## 2. Unité primaire de gameplay

L'unité primaire n'est pas l'offre ni la candidature individuelle.

Unités primaires :

| Unité | Rôle gameplay | Effet UX |
|---|---|---|
| Doctrine | règle stratégique durable | définit ce que la machine a le droit de faire |
| Campagne | opération industrielle bornée | traite des centaines d'opportunités/candidatures |
| Lot | paquet d'objets traités ensemble | permet action batch, pas un par un |
| Agent | capacité autonome spécialisée | rend le système vivant et supervisable |
| Pipeline | chaîne de transformation | rend visible le débit et les goulots |
| Exception | cas nécessitant humain | concentre l'attention où elle vaut quelque chose |
| Preuve | sortie administrative/exploitable | protège l'utilisateur et documente le réel |
| Feedback | apprentissage | améliore les prochaines campagnes |

## 3. Core loop corrigée

```text
Définir doctrine
  -> Lancer campagne dry-run
  -> Lire estimation volume/risque
  -> Lancer campagne réelle si consentements OK
  -> Superviser pipeline et agents
  -> Traiter exceptions en batch
  -> Ajuster règles/seuils
  -> Exploiter réponses/entretiens/preuves
  -> Réinjecter feedback dans la campagne suivante
```

## 4. Règle anti-recherche-d'emploi-de-mamie

Le flux normal ne doit jamais être :

```text
Lire une offre -> générer un CV -> valider une lettre -> envoyer -> recommencer
```

Ce flux peut exister seulement comme mode inspection/débogage/exception.
Le mode principal doit être campagne-first et batch-first.

## 5. Niveaux de contrôle

| Niveau | Exemple | UX attendue |
|---|---|---|
| Stratégique | cibler IA/Data/MLOps remote France/Europe | écrans doctrine et campagne |
| Tactique | seuil score >= 0.78, volume max 300, cadence max 40/jour | règles, sliders, presets |
| Opérationnel | relancer les erreurs SMTP, repasser un batch en preflight | batch actions |
| Exception | 12 cas ambigus à revoir | file d'exceptions groupée |
| Individuel | inspecter une candidature précise | détail accessible mais non obligatoire |

## 6. Pièces principales du bâtiment

| Pièce | Fonction | Interaction primaire |
|---|---|---|
| Lobby / Status Hall | statut global machine/profil/campagnes | choisir où intervenir |
| Strategy Room | doctrine, marchés, règles, seuils | configurer stratégie |
| Campaign Control Room | créer/lancer/pause/reprendre campagnes | piloter opérations industrielles |
| Agent Operations Room | agents, queues, erreurs, débit | superviser capacités autonomes |
| Pipeline Floor | flux sources -> réponses | voir goulots et avancement |
| Exception Review Room | anomalies, risques, ambiguïtés | traiter en batch |
| Observability Room | métriques, rendements, source performance | optimiser le système |
| Proof Archive | exports, proof packs, Sheets | produire preuves et trackers |
| Consent and Safety Room | réseau, LLM, envoi, données | contrôler frontières réelles |

## 7. Campagnes

Une campagne contient :

- nom ;
- cible métier ;
- marché/zone ;
- sources autorisées ;
- volume cible ;
- budgets : sources, crawl, CV, lettres, envois ;
- seuils : qualification, risque, preflight, auto-send ;
- cadence d'envoi ;
- règles de relance ;
- mode : dry-run, réel, pause, terminé ;
- métriques : découvert, qualifié, généré, prêt, envoyé, bloqué, réponse, entretien.

## 8. Agents

Agents visuels recommandés :

| Agent | Travail réel | File d'attente |
|---|---|---|
| Source Scout | expand/harvest/discover sources | URLs/sources |
| Market Harvester | crawl openings | sources actives |
| Opening Qualifier | score et filtre | openings discovered |
| Company Analyst | intelligence entreprise | companies |
| CV Tailor | CV adaptés | qualified openings |
| Letter Writer | messages/candidatures | draft queue |
| Preflight Inspector | vérifie risques/blocages | ready candidates |
| Campaign Sender | envoi/cadence | send queue |
| Follow-up Clerk | relances | sent applications |
| Response Watcher | détection réponses | inbox/events |
| Learning Analyst | feedback | outcomes |
| Proof Archivist | preuves/exports | tracker rows |

## 9. Exceptions

Types d'exceptions :

- score limite ;
- doublon probable ;
- entreprise sensible/blacklist partielle ;
- destinataire incertain ;
- formulaire inconnu ;
- lettre trop générique ;
- salaire ambigu ;
- consentement manquant ;
- action externe bloquée ;
- source suspecte ;
- échec réseau/SMTP/Sheets/LLM.

Actions sur exceptions :

- accepter le lot ;
- rejeter le lot ;
- appliquer une règle aux cas similaires ;
- renvoyer à un agent ;
- inspecter un cas ;
- créer une blacklist/whitelist ;
- convertir en règle permanente.

## 10. Écran principal attendu

Le HUD doit répondre à ces questions :

- quelle campagne tourne ?
- combien d'objets sont dans chaque étape du pipeline ?
- quels agents sont bloqués ?
- combien d'exceptions attendent ?
- quel risque empêche l'automatisation ?
- quelles preuves ont été produites ?
- quelle action humaine a le meilleur rendement maintenant ?

## 11. Relation API

Le frontend RPG Maker MZ peut d'abord stubber les données, mais chaque interaction doit être explicitement mappée aux concepts API existants :

- `/game/session`
- `/game/consent`
- `/game/state`
- `/game/commands/scan`
- `/game/commands/qualify`
- `/game/commands/build-drafts`
- `/game/commands/pause`
- `/game/commands/resume`
- `/workflow/start`
- `/workflow/step`
- `/workflow/status`
- `/dashboard`
- `/analytics/pipeline`
- `/analytics/discovery`
- `/applications`
- `/admin/reporting/proof-pack`
- `/admin/sheets/*`

## 12. MVP jouable corrigé

Première verticale :

1. entrer dans le command center ;
2. ouvrir Strategy Room ;
3. choisir une doctrine préconfigurée ;
4. lancer une campagne dry-run depuis Campaign Control ;
5. voir le Pipeline Floor se remplir avec des compteurs stub ;
6. ouvrir Agent Operations ;
7. voir un agent bloqué ;
8. ouvrir Exception Review ;
9. appliquer une règle batch ;
10. ouvrir Observability ;
11. générer un proof pack stub ;
12. revenir au Lobby avec journal mis à jour.
