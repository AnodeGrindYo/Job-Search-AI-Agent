# 03 — Spécification UI

## Design System

- **Framework** : shadcn/ui (composants Radix UI + Tailwind)
- **Palette** : grays neutres + accent blue #3B82F6, success green #22C55E, warning amber #F59E0B, danger red #EF4444
- **Typographie** : Inter (sans-serif), JetBrains Mono (code/données)
- **Mode** : Dark par défaut, toggle light/dark
- **Responsive** : Mobile-first, breakpoints sm:640 md:768 lg:1024 xl:1280

---

## Navigation

Sidebar fixe à gauche (collapsible sur mobile → bottom navbar).

```
┌──────────┬───────────────────────────────────────────┐
│          │                                           │
│ ◉ Dash   │                                           │
│ ◎ Pipeline│                                          │
│ ◎ Sources │           Page Content                   │
│ ◎ Entrep. │                                          │
│ ◎ Offres  │                                          │
│ ◎ Candid. │                                          │
│ ◎ Analytiq│                                          │
│           │                                           │
│ ── ── ── │                                           │
│ ⚙ Params │                                           │
│          │                                           │
└──────────┴───────────────────────────────────────────┘
```

Sur mobile (< 640px) :
```
┌───────────────────────────────────────┐
│           Page Content                │
│                                       │
│                                       │
│                                       │
├─────┬─────┬─────┬─────┬──────────────┤
│Dash │Pipe │Entr │Offr │  ⋯ More      │
└─────┴─────┴─────┴─────┴──────────────┘
```

---

## Pages

### 1. Dashboard

Vue d'ensemble en temps réel.

```
┌─────────────────────────────────────────────────────────────┐
│  DASHBOARD                                                   │
│                                                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 296      │ │ 847      │ │ 34       │ │ 12       │       │
│  │Entreprises│ │ Offres   │ │ Candid.  │ │ Lettres  │       │
│  │ +3 ↑     │ │ +22 ↑    │ │ +5 ↑     │ │ +2 ↑     │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│                                                               │
│  ┌──────────────────────────┐ ┌──────────────────────────┐  │
│  │  PIPELINE EN COURS       │ │  DERNIER CYCLE            │  │
│  │                           │ │                            │  │
│  │  Cycle #47                │ │  Durée: 8m 32s            │  │
│  │  ● Crawl offres [██▓░░]  │ │  Sources: 12 crawlées     │  │
│  │    23/45 sources          │ │  Offres: +22 nouvelles     │  │
│  │  ○ Intelligence           │ │  Intelligence: 4 fiches    │  │
│  │  ○ Lettres motivation     │ │  Lettres: 2 générées       │  │
│  │  ○ Tracker                │ │  Erreurs: 0                │  │
│  │  ○ Sync Sheets            │ │                            │  │
│  └──────────────────────────┘ └──────────────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  ACTIVITÉ RÉCENTE (live feed)                         │    │
│  │                                                        │    │
│  │  14:32:05  ✓ Crawlé remoterocketship.com (8 offres)   │    │
│  │  14:31:42  ✓ Intelligence bâtie: Capgemini             │    │
│  │  14:31:18  ✓ Source promue: technicatome.com           │    │
│  │  14:30:55  ● Crawl en cours: aijobs.com               │    │
│  │  14:30:22  ✓ 3 candidats découverts                    │    │
│  │  ...                                                    │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**Composants** :
- `StatCards` : 4 cartes chiffres-clés avec delta depuis dernier cycle
- `PipelineStatus` : Étape courante, barre de progression non-linéaire
- `CycleSummary` : Résultats du dernier cycle complété
- `ActivityFeed` : Flux en temps réel via WebSocket (auto-scroll, pause on hover)

### 2. Pipeline

Contrôle détaillé de l'agent autopilot.

```
┌─────────────────────────────────────────────────────────────┐
│  PIPELINE CONTROL                    [▶ Démarrer] [⏸ Pause] │
│                                                               │
│  Mode: ◉ Autopilot  ○ Étape par étape  ○ Arrêté             │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  seed_discovery        ✅ 0.8s   3 sources seed         │ │
│  │  source_expansion      ✅ 2.1s   12 expansions           │ │
│  │  candidate_promotion   ✅ 1.5s   5 promus                │ │
│  │  crawl_openings        🔄 45s    23/45 sources...        │ │
│  │  evidence_harvest      ⏳ —      —                        │ │
│  │  company_intelligence  ⏳ —      —                        │ │
│  │  motivation_letters    ⏳ —      —                        │ │
│  │  master_tracker        ⏳ —      —                        │ │
│  │  sheets_sync           ⏳ —      —                        │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  LOGS DÉTAILLÉS                   [Filtre: tous ▾]      │ │
│  │                                                           │ │
│  │  14:32:05 [crawl] GET remoterocketship.com/jobs 200 OK  │ │
│  │  14:32:03 [crawl] Parsing 8 offres from HTML            │ │
│  │  14:32:01 [crawl] GET remoterocketship.com/jobs...      │ │
│  │  ...                                                      │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Actions** :
- Démarrer / Pauser / Arrêter l'autopilot
- Mode étape-par-étape : exécuter une seule étape, attendre validation avant la suivante
- Relancer une étape spécifique manuellement
- Forcer le skip d'une étape
- Voir les logs détaillés filtrable par étape

### 3. Sources

Gestion complète des sources de crawl.

```
┌─────────────────────────────────────────────────────────────┐
│  SOURCES                         [+ Ajouter] [🔍 Chercher]  │
│                                                               │
│  ┌─────┬─────────────────────────┬──────┬────────┬─────────┐│
│  │ Stat│ Domaine                  │ Type │ Offres │ Dernier ││
│  ├─────┼─────────────────────────┼──────┼────────┼─────────┤│
│  │ ✅  │ remoterocketship.com    │ board│   47   │ 2m ago  ││
│  │ ✅  │ aijobs.com              │ board│   23   │ 5m ago  ││
│  │ ⚠️  │ welcometothejungle.com  │ aggr │    8   │ 1h ago  ││
│  │ ❌  │ broken-site.com         │ corp │    0   │ 3d ago  ││
│  │ 🆕  │ candidate.newsite.io    │ cand │    —   │ jamais  ││
│  └─────┴─────────────────────────┴──────┴────────┴─────────┘│
│                                                               │
│  [candidates: 24 en attente de promotion]                     │
└─────────────────────────────────────────────────────────────┘
```

**Actions** :
- Ajouter une source manuellement (URL + type)
- Promouvoir un candidat en source active
- Désactiver / réactiver une source
- Voir l'historique de crawl d'une source
- Changer la priorité / fréquence de crawl
- Voir les offres associées à une source

### 4. Entreprises

Vue des entreprises avec détail riche.

```
┌─────────────────────────────────────────────────────────────┐
│  ENTREPRISES (296)              [🔍] [Filtres ▾] [Export]    │
│                                                               │
│  Filtres: [Tous ▾] [Score ≥ ▾] [Avec intelligence ▾]       │
│                                                               │
│  ┌──────────────────────┬───────┬────────┬────────┬────────┐│
│  │ Nom                   │ Score │ Offres │ Intel  │ Status ││
│  ├──────────────────────┼───────┼────────┼────────┼────────┤│
│  │ Airbus Defence        │  92   │   12   │  ✅   │ active ││
│  │ Capgemini Toulouse    │  87   │    8   │  ✅   │ active ││
│  │ Continental Digital   │  78   │    5   │  ✅   │ active ││
│  │ NewCo SAS             │  —    │    2   │  ⏳   │ pending││
│  └──────────────────────┴───────┴────────┴────────┴────────┘│
└─────────────────────────────────────────────────────────────┘
```

**Vue détail entreprise** (panneau latéral ou page dédiée) :
- Fiche intelligence complète (résumé LLM, stack technique, taille, secteur)
- Liste des offres associées
- Candidatures en cours
- Historique des crawls
- Score avec décomposition
- Actions : forcer re-crawl, éditer notes, créer candidature

### 5. Offres

```
┌─────────────────────────────────────────────────────────────┐
│  OFFRES (847)                   [🔍] [Filtres ▾] [Export]    │
│                                                               │
│  Filtres: [Remote ▾] [CDI/CDD ▾] [Tech ▾] [Fraîcheur ▾]   │
│                                                               │
│  ┌───────────────────────┬──────────┬────────┬──────┬──────┐│
│  │ Titre                  │ Entrep.  │ Remote │ Tech │ Date ││
│  ├───────────────────────┼──────────┼────────┼──────┼──────┤│
│  │ Senior Python Dev      │ Airbus   │ hybrid │ py   │ 2h   ││
│  │ ML Engineer            │ Capgemini│ full   │ ml   │ 1j   ││
│  │ Fullstack React/Node   │ NewCo    │ onsite │ js   │ 3j   ││
│  └───────────────────────┴──────────┴────────┴──────┴──────┘│
└─────────────────────────────────────────────────────────────┘
```

**Vue détail offre** :
- Description complète
- Analyse LLM (matching score, keywords, recommandation)
- Lien vers l'entreprise et sa fiche intelligence
- Actions : candidater, shortlist, ignorer, ouvrir URL source

### 6. Candidatures

Vue kanban-style des candidatures par statut.

```
┌─────────────────────────────────────────────────────────────┐
│  CANDIDATURES (34)                         [+ Nouvelle]      │
│                                                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ PROSPECT │  │ APPLIED  │  │ RELANCÉ  │  │ ENTRETIEN│   │
│  │    12    │  │    8     │  │    6     │  │    3     │   │
│  ├──────────┤  ├──────────┤  ├──────────┤  ├──────────┤   │
│  │          │  │          │  │          │  │          │   │
│  │ Airbus   │  │ Capgem.  │  │ Thales   │  │ Sopra    │   │
│  │ Sr Python│  │ ML Eng   │  │ DevOps   │  │ Fullstack│   │
│  │ Score 92 │  │ 3j ago   │  │ Relance 2│  │ 15 mars  │   │
│  │          │  │          │  │          │  │          │   │
│  │ Conti.   │  │ Ubisoft  │  │          │  │          │   │
│  │ Backend  │  │ GameDev  │  │          │  │          │   │
│  │ Score 78 │  │ 1sem ago │  │          │  │          │   │
│  │          │  │          │  │          │  │          │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                               │
│          ┌──────────┐  ┌──────────┐                          │
│          │ ACCEPTÉ  │  │ REFUSÉ   │                          │
│          │    2     │  │    3     │                          │
│          └──────────┘  └──────────┘                          │
└─────────────────────────────────────────────────────────────┘
```

**Actions par carte** :
- Drag & drop pour changer le statut
- Ouvrir le détail (lettre, notes, timeline)
- Éditer la lettre de motivation générée
- Planifier une relance
- Ajouter des notes

### 7. Analytics

Graphiques et tendances.

- **Découverte** : Nouvelles offres/jour, nouvelles sources/semaine
- **Pipeline** : Temps moyen par étape, taux d'erreur par étape
- **Candidatures** : Funnel (prospect → applied → entretien → accepté)
- **Sources** : Rendement par source (offres/crawl), fiabilité
- **LLM** : Temps de réponse moyen, taux de fallback
- Tous les graphiques via Recharts (responsive, tooltips, légendes)

---

## Interactions temps réel

### WebSocket Events → UI Updates

| Événement | Update UI |
|-----------|-----------|
| `cycle.started` | Badge "en cours" sur Dashboard + Pipeline |
| `step.started` | Spinner sur l'étape dans Pipeline, ligne dans feed |
| `step.completed` | Check vert + résultat, stat cards update |
| `opening.found` | +1 compteur offres, nouvelle ligne dans table |
| `llm.call.started` | Indicateur "LLM actif" avec modèle et prompt type |
| `letter.generated` | Notification toast, update candidature |
| `application.updated` | Carte kanban se déplace |

### Actions utilisateur → API → Core

| Action UI | API Call | Core Function |
|-----------|----------|---------------|
| Pause autopilot | `POST /api/v1/workflow/pause` | `stop_file.touch()` |
| Reprendre | `POST /api/v1/workflow/resume` | `run_worker()` restart |
| Force crawl | `POST /api/v1/sources/{id}/crawl` | Direct crawl call |
| Éditer lettre | `PUT /api/v1/applications/{id}/letter` | DB update |
| Promouvoir source | `POST /api/v1/candidates/{id}/promote` | `promote_candidates()` |
| Changer statut | `PATCH /api/v1/applications/{id}` | `update_application()` |

---

## Responsive Design

### Adaptations mobile (< 640px)

- Navigation : bottom tab bar au lieu de sidebar
- Tables : passage en mode carte (card list) au lieu de colonnes
- Kanban : scroll horizontal avec un statut visible à la fois
- Pipeline logs : collapsés par défaut, tap pour ouvrir
- Dashboard : cards empilées verticalement
- Graphiques : pleine largeur, pinch-to-zoom

### Adaptations tablet (640-1024px)

- Sidebar collapsible (icônes uniquement)
- Tables : colonnes essentielles, drawer pour détails
- Kanban : 3 colonnes visibles
