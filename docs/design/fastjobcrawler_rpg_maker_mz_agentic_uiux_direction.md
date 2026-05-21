# FastJobCrawler — RPG Maker MZ agentic UI/UX direction


## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## 1. Direction visuelle

Vue top-down pixel-art, ambiance command center industriel low-cost mais intelligent : bureaux, écrans, consoles, serveurs, tapis de pipeline, panneaux de métriques, agents logiciels représentés comme employés/robots de bureau stylisés.

Le lieu ne doit pas ressembler à une agence de recrutement. Il doit ressembler à une salle de contrôle d'usine logicielle.

## 2. Décor global

- Sol technique sombre avec lignes de circulation.
- Câbles, racks, terminaux, écrans muraux.
- Couloirs courts, pièces compactes, forte lisibilité.
- Objets interactifs plus lumineux que le décor.
- Aucune surcharge de texte directement sur la map : les détails passent par panneaux.

## 3. Personnages

### Player Operator

Le joueur est l'opérateur principal : il ne fait pas les tâches répétitives, il donne des ordres, règle des politiques, arbitre des exceptions.

### Agents visuels

Les agents peuvent être des employés de bureau stylisés, robots/avatars sur écrans, ou petits sprites semi-abstraits.
Ils doivent représenter des fonctions, pas des collègues à gérer manuellement.

| Sprite | Rôle | Animation |
|---|---|---|
| Source Scout | découvre sources | balayage radar |
| Qualifier | trie offres | tampon/tri rapide |
| Analyst | lit entreprises | pages/écrans |
| Tailor | adapte CV | machine à documents |
| Sender | envoie campagnes | enveloppes en file |
| Watcher | surveille réponses | antenne/boîte mail |
| Archivist | preuve/export | classeur/ coffre |

## 4. Salles et disposition

Plan compact recommandé :

```text
+---------------------------------------------------+
| Strategy | Campaign Control | Agent Operations    |
|----------+------------------+---------------------|
| Consent  | Lobby / Status   | Pipeline Floor      |
|----------+------------------+---------------------|
| Proof    | Exception Review | Observability       |
+---------------------------------------------------+
```

Le Lobby donne accès à tout, mais chaque salle a une fonction claire.

## 5. UI principale

### Top bar

- Campagne active
- Machine state
- Mode demo/réel
- Consent status
- Exceptions count
- Throughput count

### Side panel

- Objet sélectionné
- Action principale
- Préconditions
- Effet attendu
- Risque/consentement

### Bottom ticker

Journal d'événements court :

```text
12:04 — Dry-run campaign queued: 300 target opportunities.
12:05 — 842 openings discovered in stub pipeline.
12:06 — 31 exceptions require batch rule.
```

## 6. Menus indispensables

### Campaign Console

- New campaign
- Dry run
- Real run
- Pause/resume
- Stop emergency
- Set budgets
- Set cadence
- Set thresholds

### Doctrine Editor

- Target roles
- Zones
- Remote policy
- Salary floor
- Skills priorities
- Company exclusions
- Risk tolerance
- Auto-send policy
- Human review thresholds

### Exception Queue

- Group by reason
- Select batch
- Apply rule
- Rerun preflight
- Escalate to human detail
- Mark resolved

### Agent Board

- Agent status
- Queue size
- Last action
- Error count
- Throughput
- Assigned campaign

### Observability Dashboard

- Funnel counts
- Source performance
- Bottlenecks
- Response rate
- Campaign comparison
- Next best action

## 7. Jutosité adaptée

La jutosité doit valoriser le débit et la maîtrise :

- pipeline qui s'allume étape par étape ;
- lots qui avancent comme des paquets de données ;
- agents qui s'activent quand leur queue se remplit ;
- alertes sobres pour exceptions ;
- effets forts réservés aux réponses/entretiens/offres/proof pack critique.

## 8. Anti-patterns interdits

- liste d'offres comme écran principal ;
- bouton "valider cette candidature" répété 300 fois ;
- forge CV comme boucle centrale ;
- quête individuelle comme unité principale ;
- PNJ qui donnent des missions de recherche d'emploi classique ;
- gamification superficielle du dashboard.

## 9. Première scène jouable

La première scène doit prouver :

- le joueur pilote une campagne ;
- la machine travaille en lot ;
- les agents ont des états ;
- les exceptions se traitent en batch ;
- les consentements protègent les actions réelles ;
- le proof archive transforme l'activité en preuves.
