# 05 — Roadmap d'implémentation

## Principes

- Chaque phase produit un livrable testable et déployable
- Chaque phase a un tracking item `EVO-XXXX`
- Une phase est DONE quand : code écrit + tests passent + `python dev.py validate` vert + commité + poussé
- Pas de phase > 3 prompts de travail
- Le CLI existant continue de fonctionner tout au long de l'implémentation

---

## Phase 0 — Fondations serveur

### EVO-0001 : FastAPI skeleton + commande `serve`

**Scope** :
- Créer `src/app/server/__init__.py`, `app.py`, `config.py`, `dependencies.py`
- Créer `src/app/cli/serve.py` avec commande `fastjobcrawler serve`
- `GET /api/v1/health` → `{"status": "ok"}`
- Ajouter `fastapi`, `uvicorn[standard]` à `pyproject.toml`
- Tests unitaires pour l'app factory et le endpoint health

**Vérification** : `curl http://localhost:8420/api/v1/health` retourne 200

### EVO-0002 : Event Bus interne

**Scope** :
- Créer `src/app/server/services/event_bus.py`
- Pub/sub asyncio simple avec types d'événements
- Tests unitaires pour subscribe/emit/unsubscribe

---

## Phase 1 — API lecture seule

### EVO-0003 : API Companies (read)

**Scope** :
- `GET /api/v1/companies` — liste paginée avec filtres
- `GET /api/v1/companies/:id` — détail
- `GET /api/v1/companies/:id/intelligence` — fiche intelligence
- Route file : `src/app/server/routes/companies.py`
- Tests avec DB in-memory

### EVO-0004 : API Openings (read)

**Scope** :
- `GET /api/v1/openings` — liste paginée avec filtres
- `GET /api/v1/openings/:id` — détail
- Route file : `src/app/server/routes/openings.py`
- Tests avec DB in-memory

### EVO-0005 : API Applications (read)

**Scope** :
- `GET /api/v1/applications` — liste avec filtres
- `GET /api/v1/applications/:id` — détail
- Route file : `src/app/server/routes/applications.py`
- Tests avec DB in-memory

### EVO-0006 : API Sources + Candidates (read)

**Scope** :
- `GET /api/v1/sources` — liste sources
- `GET /api/v1/sources/:id` — détail
- `GET /api/v1/candidates` — liste candidats
- Route files : `src/app/server/routes/sources.py`
- Tests avec DB in-memory

### EVO-0007 : API Dashboard + Analytics (read)

**Scope** :
- `GET /api/v1/dashboard` — stats agrégées
- `GET /api/v1/analytics/funnel` — funnel candidatures
- `GET /api/v1/analytics/sources` — rendement sources
- Route files : `src/app/server/routes/dashboard.py`, `analytics.py`
- Tests

### EVO-0008 : API Workflow (read)

**Scope** :
- `GET /api/v1/workflow/status` — statut worker
- `GET /api/v1/workflow/runs` — historique cycles
- `GET /api/v1/workflow/runs/:id` — détail cycle + étapes
- Route file : `src/app/server/routes/workflow.py`

---

## Phase 2 — API écriture + WebSocket

### EVO-0009 : API mutations Companies

**Scope** :
- `PUT /api/v1/companies/:id` — update partiel
- `POST /api/v1/companies/:id/recrawl` — forcer re-crawl

### EVO-0010 : API mutations Applications

**Scope** :
- `POST /api/v1/applications` — créer candidature
- `PATCH /api/v1/applications/:id` — update statut/notes
- `PUT /api/v1/applications/:id/letter` — éditer lettre

### EVO-0011 : API mutations Sources + Candidates

**Scope** :
- `POST /api/v1/sources` — ajouter source
- `PATCH /api/v1/sources/:id/status` — activer/désactiver
- `POST /api/v1/sources/:id/crawl` — forcer crawl
- `POST /api/v1/candidates/:id/promote` — promouvoir

### EVO-0012 : API Workflow control

**Scope** :
- `POST /api/v1/workflow/start` — démarrer autopilot
- `POST /api/v1/workflow/stop` — arrêter
- `POST /api/v1/workflow/step` — exécuter une seule étape
- WorkflowService avec thread management

### EVO-0013 : WebSocket endpoint

**Scope** :
- `ws://localhost:8420/ws` — connexion WebSocket
- Manager de connexions (multi-client)
- Souscription par canal
- Intégration LiveReporter → EventBus → WebSocket
- Tests avec `websockets` client

---

## Phase 3 — Frontend scaffold

### EVO-0014 : React project setup

**Scope** :
- `ui/` directory avec Vite + React + TypeScript
- shadcn/ui + Tailwind CSS installés et configurés
- Layout de base : sidebar + main content
- Routing : react-router avec 7 pages placeholder
- API client (`ui/src/api/client.ts`)
- WebSocket hook (`ui/src/hooks/useWebSocket.ts`)
- Build output → `ui/dist/` servi par FastAPI en static

### EVO-0015 : Dashboard page

**Scope** :
- StatCards avec compteurs
- PipelineStatus live (via WebSocket)
- CycleSummary du dernier cycle
- ActivityFeed temps réel

### EVO-0016 : Pipeline page

**Scope** :
- Vue timeline 9 étapes avec statut live
- Boutons Start / Pause / Stop
- Logs détaillés filtrables
- Mode étape par étape

---

## Phase 4 — Pages entités

### EVO-0017 : Companies page

**Scope** :
- Table triable/filtrable avec recherche
- Vue détail en panneau latéral
- Intelligence LLM intégrée
- Actions : re-crawl, éditer notes

### EVO-0018 : Openings page

**Scope** :
- Table avec filtres (remote, contrat, tech, fraîcheur)
- Vue détail avec description complète
- Action : candidater rapidement

### EVO-0019 : Applications page (kanban)

**Scope** :
- Vue kanban par statut (prospect, applied, relancé, entretien, accepté, refusé)
- Drag & drop pour changer statut
- Détail carte : lettre, notes, timeline
- Éditeur de lettre de motivation

### EVO-0020 : Sources page

**Scope** :
- Table sources avec statut, rendement, fraîcheur
- Section candidats en attente
- Actions : promouvoir, désactiver, forcer crawl

---

## Phase 5 — Analytics + polish

### EVO-0021 : Analytics page

**Scope** :
- Graphiques Recharts : découverte/jour, funnel, rendement sources
- Tendances sur 7/30 jours

### EVO-0022 : Dark mode + responsive

**Scope** :
- Toggle dark/light
- Bottom navbar mobile
- Cards view mobile pour tables
- PWA manifest + service worker
- Test sur Android Chrome

### EVO-0023 : Settings page

**Scope** :
- Configuration : intervalle autopilot, seuils scoring
- Export Sheets toggle
- Statut Ollama (modèle chargé, VRAM)
- Version + liens documentation

---

## Phase 6 — Recommandations IA

### EVO-0024 : Moteur de recommandations

**Scope** :
- Analyse LLM des offres pertinentes non encore candidatées
- Score de matching offre ↔ profil
- Suggestions priorisées dans le dashboard
- Insights : "Capgemini a 3 nouvelles offres ML cette semaine"

### EVO-0025 : Intervention intelligente

**Scope** :
- Pop-up de recommandation quand une offre très pertinente apparaît
- Suggestion de relance quand un candidature stagne
- Auto-complétion de notes basée sur le contexte

---

## Résumé des phases

| Phase | Items | Estimé | Livrable |
|-------|-------|--------|----------|
| 0 — Fondations | EVO-0001 à 0002 | 2 items | Serveur qui répond |
| 1 — API read | EVO-0003 à 0008 | 6 items | API lecture complète |
| 2 — API write + WS | EVO-0009 à 0013 | 5 items | API complète + temps réel |
| 3 — Frontend scaffold | EVO-0014 à 0016 | 3 items | Dashboard + pipeline live |
| 4 — Pages entités | EVO-0017 à 0020 | 4 items | Toutes les pages fonctionnelles |
| 5 — Polish | EVO-0021 à 0023 | 3 items | Analytics + mobile + dark mode |
| 6 — IA avancée | EVO-0024 à 0025 | 2 items | Recommandations intelligentes |
| **TOTAL** | **25 items** | | **App complète** |

---

## Ordre d'exécution recommandé

```
Phase 0 (EVO-0001, 0002)
    │
    ▼
Phase 1 (EVO-0003..0008) ← API read-only, testable immédiatement
    │
    ├─── Phase 2 (EVO-0009..0013) ← mutations + WebSocket
    │          │
    │          ▼
    └──► Phase 3 (EVO-0014..0016) ← Frontend scaffold + dashboard
                │
                ▼
         Phase 4 (EVO-0017..0020) ← Pages entités
                │
                ▼
         Phase 5 (EVO-0021..0023) ← Polish + mobile
                │
                ▼
         Phase 6 (EVO-0024..0025) ← IA avancée
```

Les phases 2 et 3 peuvent partiellement se chevaucher : le frontend scaffold peut
commencer dès que l'API read est en place, tandis que l'API write s'ajoute en parallèle.
