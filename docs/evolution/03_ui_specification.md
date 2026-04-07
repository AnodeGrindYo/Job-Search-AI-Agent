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
│ ◎ Machine│                                           │
│ ◎ Sources │           Page Content                   │
│ ◎ Entrep. │                                          │
│ ◎ Offres  │                                          │
│ ◎ Candid. │                                          │
│ ◎ Analytiq│                                          │
│           │                                           │
│ ── ── ── │                                           │
│ ◎ Profil  │                                          │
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
│  │ 847      │ │ 312      │ │ 278      │ │ 14       │       │
│  │ Offres   │ │ Qualifiées│ │ Postulées│ │ Réponses │       │
│  │ +22 ↑    │ │ +18 ↑    │ │ +15 auto │ │ +2 ↑     │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│                                                               │
│  ┌──────────────────────────┐ ┌──────────────────────────┐  │
│  │  MACHINE DE CANDIDATURE  │ │  DERNIER CYCLE            │  │
│  │                           │ │                            │  │
│  │  Cycle #47                │ │  Durée: 23m 12s           │  │
│  │  ● Crawl mondial [██▓░]  │ │  Sources: 89 crawlées     │  │
│  │    67/89 sources          │ │  Offres: +22 nouvelles     │  │
│  │  ○ Qualification          │ │  Qualifiées: 18 matchs     │  │
│  │  ○ Candidatures auto      │ │  Candidatures: 15 envoyées│  │
│  │  ○ Relances               │ │  Relances: 4 planifiées   │  │
│  │  ○ Sync                   │ │  Erreurs: 1 formulaire    │  │
│  └──────────────────────────┘ └──────────────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  ACTIVITÉ RÉCENTE (live feed)                         │    │
│  │                                                        │    │
│  │  14:32:05  ✓ Candidature envoyée: ML Eng @ Mistral AI │    │
│  │  14:31:42  ✓ 3 offres qualifiées: Airbus (remote OK)  │    │
│  │  14:31:18  ✓ Relance auto #2: DevOps @ Thales         │    │
│  │  14:30:55  ● Crawl en cours: linkedin.com/jobs        │    │
│  │  14:30:22  ✓ Lettre générée: Python Senior @ OVH     │    │
│  │  14:29:48  ⚠ Formulaire non supporté: sap.com/careers │    │
│  │  ...                                                    │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  COUVERTURE GÉOGRAPHIQUE                               │    │
│  │                                                        │    │
│  │  Toulouse & TC : 96 offres actives, 82 postulées       │    │
│  │  Full-remote monde : 216 offres actives, 196 postulées │    │
│  │  Taux de couverture global : 89%                       │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**Composants** :
- `StatCards` : 4 cartes — Offres totales, Qualifiées, Postulées (auto), Réponses reçues
- `ApplicationMachine` : État du pipeline de candidature massive, barre de progression
- `CycleSummary` : Résultats du dernier cycle (incluant candidatures auto-envoyées)
- `ActivityFeed` : Flux en temps réel via WebSocket (candidatures envoyées en live)
- `GeoCoverage` : Taux de couverture par zone (Toulouse TC, remote mondial)

### 2. Machine

Contrôle détaillé de la machine de candidature autonome.

```
┌─────────────────────────────────────────────────────────────┐
│  MACHINE DE CANDIDATURE              [▶ Démarrer] [⏸ Pause] │
│                                                               │
│  Mode: ◉ Autopilot  ○ Étape par étape  ○ Arrêté             │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  seed_discovery        ✅ 0.8s   3 sources seed         │ │
│  │  source_expansion      ✅ 2.1s   12 expansions           │ │
│  │  candidate_promotion   ✅ 1.5s   5 promus                │ │
│  │  crawl_openings        🔄 45s    67/89 sources...        │ │
│  │  qualification         ⏳ —      matching contraintes     │ │
│  │  evidence_harvest      ⏳ —      —                        │ │
│  │  company_intelligence  ⏳ —      —                        │ │
│  │  candidate_generation  ⏳ —      lettres sur mesure       │ │
│  │  auto_apply            ⏳ —      envoi automatisé         │ │
│  │  follow_up             ⏳ —      relances planifiées      │ │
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

Vue opérationnelle de la machine de candidature.

```
┌─────────────────────────────────────────────────────────────┐
│  CANDIDATURES (278 envoyées / 312 qualifiées)     [Filtres]  │
│                                                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │EN ATTENTE│  │ ENVOYÉE  │  │ RÉPONSE  │  │ ENTRETIEN│   │
│  │  AUTO     │  │  AUTO     │  │          │  │          │   │
│  │    34    │  │   244    │  │    14    │  │    3     │   │
│  ├──────────┤  ├──────────┤  ├──────────┤  ├──────────┤   │
│  │          │  │ ▼ triées │  │          │  │          │   │
│  │ OVH      │  │ par date │  │ Airbus   │  │ Sopra    │   │
│  │ Sr Python│  │ d'envoi  │  │ Entretien│  │ 15 avril │   │
│  │ ~65k€    │  │          │  │ proposé  │  │          │   │
│  │ Toulouse │  │ Mistral  │  │          │  │ Capgem.  │   │
│  │ lettre OK│  │ ML Eng   │  │ Indeed   │  │ 18 avril │   │
│  │ ⏳ envoi │  │ ~90k€    │  │ Refus    │  │          │   │
│  │ prévu 3m │  │ remote   │  │ poli     │  │          │   │
│  │          │  │ il y a 2j│  │          │  │          │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  MÉTRIQUES CANDIDATURE                                │    │
│  │  Taux de réponse : 5.0%  │  Délai moyen : 6.2j       │    │
│  │  Entretiens décrochés : 3  │  Candid. auto/cycle : 15 │    │
│  │  Offres non couvertes : 34  │  Relances en attente : 8 │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**Actions par carte** :
- Voir la lettre générée et le contexte de matching
- Bloquer l'envoi automatique pour une candidature spécifique
- Forcer une relance immédiate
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
- **Candidature auto** : Volume envoyé/jour, taux de réponse, taux d'entretien
- **Couverture** : % des offres qualifiées couvertes par une candidature
- **Salaire** : Distribution des fourchettes salariales visées vs. obtenues
- Tous les graphiques via Recharts (responsive, tooltips, légendes)

### 8. Profil de prospection

Configuration du profil utilisateur qui pilote toute la machine.

```
┌─────────────────────────────────────────────────────────────┐
│  PROFIL DE PROSPECTION                        [Sauvegarder]  │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  GÉOGRAPHIE                                              ││
│  │  Ville de référence : [Toulouse                       ]  ││
│  │  Rayon transports en commun : [45 min              ]     ││
│  │  Full-remote mondial : [✅ activé]                       ││
│  │  Hybride acceptable : [si compatible TC Toulouse  ]      ││
│  └─────────────────────────────────────────────────────────┘│
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  COMPÉTENCES & CIBLES                                    ││
│  │  Stack : [Python, ML, FastAPI, React, LLM, crawling   ] ││
│  │  Séniorité : [Senior / Lead                           ]  ││
│  │  Salaire min : [55 000 €                              ]  ││
│  │  Salaire cible : [75 000 €                            ]  ││
│  │  Types contrat : [✅ CDI] [✅ Freelance] [☐ CDD]       ││
│  └─────────────────────────────────────────────────────────┘│
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  PRÉFÉRENCES DE PROCESSUS                                ││
│  │  Minimiser contact humain : [✅ activé]                  ││
│  │  Canaux préférés : [✅ Email] [✅ Formulaire] [☐ Tel]   ││
│  │  Relances automatiques : [✅ activé, max 2 par candid.] ││
│  │  Délai entre relances : [7 jours                      ]  ││
│  └─────────────────────────────────────────────────────────┘│
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  PORTFOLIO / PREUVES                                     ││
│  │  Repo GitHub : [github.com/user/fastjobcrawler       ]  ││
│  │  Description projet : [Système IA de prospection auto.] ││
│  │  Inclure dans les lettres : [✅ activé]                  ││
│  │  Points forts à mettre en avant :                        ││
│  │    [✅ Architecture système]  [✅ LLM / IA]              ││
│  │    [✅ Automatisation]        [✅ Test discipline]        ││
│  └─────────────────────────────────────────────────────────┘│
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  BLACKLISTS                                              ││
│  │  Entreprises : [ESN-spam-corp, ...              ] [+]    ││
│  │  Secteurs : [Défense, Gambling               ]    [+]    ││
│  │  Mots-clés excl. : [stage, alternance, junior ]   [+]    ││
│  └─────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

Ce profil alimente directement :
- Le filtre de qualification des offres (géo, remote, salaire, contrat)
- Le générateur de lettres (compétences, portfolio, ton)
- Le moteur d'envoi (canaux préférés, évitement contact)
- Le scoring de priorité (salaire cible, matching tech)

---

## Interactions temps réel

### WebSocket Events → UI Updates

| Événement | Update UI |
|-----------|-----------|
| `cycle.started` | Badge "en cours" sur Dashboard + Machine |
| `step.started` | Spinner sur l'étape dans Machine, ligne dans feed |
| `step.completed` | Check vert + résultat, stat cards update |
| `opening.found` | +1 compteur offres, nouvelle ligne dans table |
| `opening.qualified` | +1 compteur qualifiées, offre marquée éligible |
| `llm.call.started` | Indicateur "LLM actif" avec modèle et prompt type |
| `letter.generated` | Notification toast, candidature prête à envoyer |
| `application.sent` | +1 compteur postulées, notification live feed |
| `application.response` | Badge sur candidature, notification push |
| `followup.sent` | Relance auto envoyée, log dans feed |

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
