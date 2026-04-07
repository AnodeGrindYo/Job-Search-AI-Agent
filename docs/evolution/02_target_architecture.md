# 02 — Architecture cible

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                         UTILISATEUR                             │
│                                                                 │
│   ┌──────────────┐    ┌──────────────┐    ┌───────────────┐    │
│   │   PC Browser  │    │ Android PWA  │    │     CLI       │    │
│   │  (React SPA)  │    │  (même app)  │    │  (existant)   │    │
│   └──────┬───────┘    └──────┬───────┘    └──────┬────────┘    │
│          │                    │                    │             │
└──────────┼────────────────────┼────────────────────┼─────────────┘
           │                    │                    │
     ┌─────▼────────────────────▼────────────────────▼──────┐
     │              FASTAPI SERVER (localhost:8420)          │
     │                                                       │
     │  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐ │
     │  │  REST API    │  │  WebSocket   │  │  Static     │ │
     │  │  /api/v1/*   │  │  /ws         │  │  /app/*     │ │
     │  └──────┬──────┘  └──────┬───────┘  └─────────────┘ │
     │         │                │                            │
     │  ┌──────▼────────────────▼───────────────────────┐   │
     │  │              SERVICE LAYER                     │   │
     │  │                                                │   │
     │  │  WorkflowService  │  DataService  │  EventBus  │   │
     │  └──────┬────────────┴───────┬───────┴─────┬─────┘   │
     │         │                    │              │          │
     └─────────┼────────────────────┼──────────────┼──────────┘
               │                    │              │
     ┌─────────▼────────────────────▼──────────────▼──────────┐
     │                    CORE ENGINE (existant)               │
     │                                                         │
     │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐│
     │  │ Workers  │  │ Crawlers │  │   LLM    │  │ Sync   ││
     │  │(autopilot│  │(crawl4ai)│  │(ollama)  │  │(sheets)││
     │  └──────────┘  └──────────┘  └──────────┘  └────────┘│
     │                                                         │
     │  ┌──────────────────────────────────────────────────┐  │
     │  │        MACHINE DE CANDIDATURE (Phase 6)          │  │
     │  │  Qualifier │ Applier │ FollowUp │ UserProfile    │  │
     │  └──────────────────────────────────────────────────┘  │
     │                                                         │
     │  ┌──────────────────────────────────────────────────┐  │
     │  │              SQLite Database                      │  │
     │  │  companies | openings | applications | sources    │  │
     │  │  intelligence | candidates | user_profile         │  │
     │  │  application_sends | followups | workflow_runs    │  │
     │  └──────────────────────────────────────────────────┘  │
     └─────────────────────────────────────────────────────────┘
```

## Composants nouveaux

### 1. FastAPI Server (`src/app/server/`)

Un serveur web intégré au package Python existant. Lancé via :
```bash
fastjobcrawler serve              # Port 8420 par défaut
fastjobcrawler serve --port 9000  # Port custom
```

Le serveur :
- Sert la SPA React (fichiers statiques buildés)
- Expose l'API REST sous `/api/v1/`
- Expose un endpoint WebSocket sous `/ws`
- Lance l'agent autopilot dans un thread background
- Partage la même connexion DB SQLite

#### Structure de fichiers
```
src/app/server/
├── __init__.py
├── app.py              # FastAPI app factory
├── config.py           # Configuration serveur
├── dependencies.py     # Injection de dépendances (DB, services)
├── routes/
│   ├── __init__.py
│   ├── dashboard.py    # GET /api/v1/dashboard
│   ├── companies.py    # CRUD /api/v1/companies
│   ├── openings.py     # CRUD /api/v1/openings
│   ├── applications.py # CRUD /api/v1/applications
│   ├── sources.py      # CRUD /api/v1/sources
│   ├── workflow.py     # Contrôle autopilot
│   ├── intelligence.py # Snapshots intelligence
│   ├── analytics.py    # Stats et recommandations
│   ├── profile.py      # CRUD profil utilisateur
│   ├── qualification.py # Qualification offres vs profil
│   ├── machine.py      # Contrôle machine candidature
│   └── followup.py     # Relances automatiques
├── websocket/
│   ├── __init__.py
│   ├── manager.py      # Gestionnaire de connections WS
│   └── events.py       # Types d'événements
└── services/
    ├── __init__.py
    ├── event_bus.py     # Bus d'événements interne
    ├── workflow_svc.py  # Contrôle du worker autopilot
    └── analytics_svc.py # Calculs analytiques
```

### 2. Event Bus (`src/app/server/services/event_bus.py`)

Bus d'événements interne (simple pub/sub asyncio) qui :
- Reçoit des événements du core engine (étape commencée, offre trouvée, etc.)
- Les pousse vers tous les clients WebSocket connectés
- Permet la réactivité temps réel sans polling

Types d'événements :
```python
class EventType(str, Enum):
    # Workflow
    CYCLE_STARTED = "cycle.started"
    CYCLE_COMPLETED = "cycle.completed"
    STEP_STARTED = "step.started"
    STEP_COMPLETED = "step.completed"
    STEP_FAILED = "step.failed"

    # Découverte
    SOURCE_DISCOVERED = "source.discovered"
    SOURCE_CRAWLED = "source.crawled"
    OPENING_FOUND = "opening.found"
    COMPANY_DISCOVERED = "company.discovered"

    # Intelligence
    LLM_CALL_STARTED = "llm.call.started"
    LLM_CALL_COMPLETED = "llm.call.completed"
    INTELLIGENCE_BUILT = "intelligence.built"
    LETTER_GENERATED = "letter.generated"

    # Machine de candidature
    OPENING_QUALIFIED = "opening.qualified"
    APPLICATION_GENERATED = "application.generated"
    APPLICATION_SENT = "application.sent"
    APPLICATION_RESPONSE = "application.response"
    FOLLOWUP_SENT = "followup.sent"

    # Actions utilisateur
    APPLICATION_UPDATED = "application.updated"
    PRIORITY_CHANGED = "priority.changed"
```

### 3. Frontend React (`ui/`)

Progressive Web App (PWA) construite avec Vite + React + TypeScript.

```
ui/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── public/
│   ├── manifest.json      # PWA manifest
│   ├── sw.js               # Service worker
│   └── icons/              # Icônes PWA (192x192, 512x512)
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   ├── client.ts       # HTTP client (fetch wrapper)
│   │   └── websocket.ts    # WebSocket manager
│   ├── hooks/
│   │   ├── useWebSocket.ts
│   │   ├── useDashboard.ts
│   │   └── useWorkflow.ts
│   ├── pages/
│   │   ├── Dashboard.tsx
│   │   ├── Companies.tsx
│   │   ├── Openings.tsx
│   │   ├── Applications.tsx
│   │   ├── Sources.tsx
│   │   ├── Machine.tsx       # Pipeline + machine candidature
│   │   ├── Profile.tsx       # Profil utilisateur + contraintes
│   │   └── Analytics.tsx
│   ├── components/
│   │   ├── layout/
│   │   ├── dashboard/
│   │   ├── pipeline/
│   │   ├── tables/
│   │   └── common/
│   └── lib/
│       ├── types.ts
│       └── utils.ts
└── dist/                   # Build output → servi par FastAPI
```

### 4. PWA pour Android

La même app React est installable sur Android via le manifest PWA :
- Ajout au home screen depuis Chrome
- Fonctionne en plein écran (standalone)
- Accès via le réseau local WiFi (même WiFi que le PC)
- Alternative : tunnel Tailscale pour accès hors réseau local

## Intégration avec le core existant

### Principe fondamental

**Le core ne change pas**. La nouvelle couche est purement additive :

```
[Core existant]  →  [Service Layer]  →  [API/WS]  →  [UI]
      ↓                    ↓
    [CLI]              [Event Bus]
   (inchangé)         (notifications)
```

### Points d'intégration

1. **Database** — Le serveur API lit/écrit la même DB SQLite que la CLI
2. **Worker** — Le serveur lance `run_worker()` dans un thread dédié
3. **Events** — Le `LiveReporter` est étendu pour pousser des événements vers l'EventBus
4. **Commands** — L'API appelle les mêmes fonctions que la CLI (ex: `upsert_company`)

### Modification du LiveReporter

Le `LiveReporter` existant sera étendu (pas remplacé) pour envoyer les événements
au bus quand un serveur est actif :

```python
class LiveReporter:
    def __init__(self, *, enabled=True, event_bus=None):
        self._event_bus = event_bus  # Nouveau: optionnel
        # ... reste inchangé

    def step_ok(self, step_idx, total, step_name, elapsed, result):
        # Affichage console existant (inchangé)
        super().step_ok(...)
        # Nouveau: push vers l'event bus
        if self._event_bus:
            self._event_bus.emit(EventType.STEP_COMPLETED, {
                "step": step_name, "elapsed": elapsed, "result": result
            })
```

## Sécurité

- Pas d'authentification (usage personnel, réseau local)
- Le serveur écoute sur `127.0.0.1` par défaut (PC uniquement)
- Flag `--host 0.0.0.0` pour accès réseau local (mobile)
- Pas d'exposition Internet directe
- SQLite en mode WAL pour lectures concurrentes API + agent

## Composants Phase 6 : Machine de candidature

### 5. Moteur de qualification (`src/app/qualification/`)

Filtre automatique des offres crawlées contre le profil utilisateur :

```
src/app/qualification/
├── __init__.py
├── profile.py          # Modèle de profil utilisateur (DB + logique)
├── geo_filter.py       # Matching géographique (TC Toulouse, remote mondial)
├── salary_filter.py    # Filtre fourchette salariale
├── skill_matcher.py    # Matching compétences offre ↔ profil
├── blacklist.py        # Exclusion entreprise/secteur/mots-clés
└── qualifier.py        # Orchestrateur : tous les filtres → qualification
```

Le qualifier s'intègre comme nouvelle étape pipeline entre `crawl_openings` et
`evidence_harvest`.

### 6. Moteur de candidature (`src/app/applier/`)

Génération et envoi automatisé de candidatures :

```
src/app/applier/
├── __init__.py
├── letter_engine.py    # Génération LLM de lettre sur mesure (profil + offre)
├── portfolio.py        # Intégration du projet comme preuve de compétence
├── adapters/
│   ├── __init__.py
│   ├── email.py        # Envoi par email (SMTP)
│   ├── webform.py      # Remplissage de formulaire web (Crawl4AI)
│   └── api.py          # API plateformes (quand disponible)
├── dispatcher.py       # Sélection du canal optimal par offre
├── queue.py            # File d'envoi avec rate limiting
└── tracker.py          # Suivi envoi + détection réponse
```

### 7. Suivi automatique (`src/app/followup/`)

```
src/app/followup/
├── __init__.py
├── response_detector.py  # Détection de réponse (email, plateforme)
├── scheduler.py          # Planification des relances
├── generator.py          # Génération LLM de messages de relance
└── escalator.py          # Notification utilisateur si entretien proposé
```

### Pipeline étendu (12 étapes)

```
1. seed_discovery          ← existant
2. source_expansion        ← existant
3. candidate_promotion     ← existant
4. crawl_openings          ← existant
5. qualification           ← NOUVEAU : filtre offres vs profil
6. evidence_harvest        ← existant
7. company_intelligence    ← existant
8. candidate_generation    ← NOUVEAU : remplace motivation_letters
9. auto_apply              ← NOUVEAU : envoi automatisé
10. follow_up              ← NOUVEAU : relances + détection réponse
11. master_tracker         ← existant
12. sheets_sync            ← existant
```
