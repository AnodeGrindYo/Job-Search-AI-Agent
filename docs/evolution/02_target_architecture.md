# 02 — Architecture cible

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────────┐
│                           UTILISATEURS                              │
│                                                                     │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌───────┐ │
│   │   PC Browser  │  │ Android App  │  │  iPhone App  │  │  CLI  │ │
│   │  (React SPA)  │  │(React Native)│  │(React Native)│  │(exist)│ │
│   └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └───┬───┘ │
│          │                  │                  │              │      │
└──────────┼──────────────────┼──────────────────┼──────────────┼──────┘
           │                  │                  │              │
     ┌─────▼──────────────────▼──────────────────▼──────────────▼───┐
     │              FASTAPI SERVER (localhost:8420)                  │
     │                                                               │
     │  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐         │
     │  │  REST API    │  │  WebSocket   │  │  Static     │         │
     │  │  /api/v1/*   │  │  /ws         │  │  /app/*     │         │
     │  └──────┬──────┘  └──────┬───────┘  └─────────────┘         │
     │         │                │                                    │
     │  ┌──────▼────────────────▼───────────────────────────────┐   │
     │  │                  SERVICE LAYER                         │   │
     │  │                                                        │   │
     │  │  WorkflowSvc │ DataSvc │ EventBus │ CVSvc │ CoachSvc  │   │
     │  └──────┬───────┴────┬────┴─────┬────┴───┬───┴─────┬────┘   │
     │         │            │          │        │         │          │
     └─────────┼────────────┼──────────┼────────┼─────────┼──────────┘
               │            │          │        │         │
     ┌─────────▼────────────▼──────────▼────────▼─────────▼──────────┐
     │                    CORE ENGINE (existant + étendu)              │
     │                                                                 │
     │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐        │
     │  │ Workers  │  │ Crawlers │  │   LLM    │  │ Sync   │        │
     │  │(autopilot│  │(crawl4ai)│  │(adaptive)│  │(sheets)│        │
     │  └──────────┘  └──────────┘  └──────────┘  └────────┘        │
     │                                                                 │
     │  ┌──────────────────────────────────────────────────────────┐  │
     │  │           INFÉRENCE ADAPTATIVE (LLM Router)              │  │
     │  │  DeviceBenchmark → local Gemma4/Qwen3/Nemotron           │  │
     │  │                  → cloud fallback (mutualisé)            │  │
     │  └──────────────────────────────────────────────────────────┘  │
     │                                                                 │
     │  ┌──────────────────────────────────────────────────────────┐  │
     │  │           MACHINE D'EMPLOI COMPLÈTE (Phase 6+)           │  │
     │  │  Qualifier │ CVEngine │ Applier │ FormFiller │ FollowUp  │  │
     │  │  InterviewCoach │ SelfLearner │ UserProfile              │  │
     │  └──────────────────────────────────────────────────────────┘  │
     │                                                                 │
     │  ┌──────────────────────────────────────────────────────────┐  │
     │  │              SQLite Database → PostgreSQL                 │  │
     │  │  companies | openings | applications | sources            │  │
     │  │  intelligence | candidates | user_profile                 │  │
     │  │  cv_documents | interview_sessions | form_templates       │  │
     │  │  application_sends | followups | workflow_runs            │  │
     │  │  learning_feedback | user_accounts | subscriptions        │  │
     │  └──────────────────────────────────────────────────────────┘  │
     └─────────────────────────────────────────────────────────────────┘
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
│   ├── followup.py     # Relances automatiques
│   ├── cv.py           # Génération / gestion CV
│   ├── interview.py    # Coaching entretien
│   ├── onboarding.py   # Onboarding nouveaux utilisateurs
│   └── subscription.py # Gestion abonnement / monétisation
├── websocket/
│   ├── __init__.py
│   ├── manager.py      # Gestionnaire de connections WS
│   └── events.py       # Types d'événements
└── services/
    ├── __init__.py
    ├── event_bus.py     # Bus d'événements interne
    ├── workflow_svc.py  # Contrôle du worker autopilot
    ├── analytics_svc.py # Calculs analytiques
    ├── cv_svc.py        # Service génération CV
    └── coach_svc.py     # Service coaching entretien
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
    CV_GENERATED = "cv.generated"
    APPLICATION_GENERATED = "application.generated"
    APPLICATION_SENT = "application.sent"
    APPLICATION_RESPONSE = "application.response"
    FOLLOWUP_SENT = "followup.sent"
    FORM_FILLED = "form.filled"
    FORM_FILL_FAILED = "form.fill.failed"

    # Coaching entretien
    INTERVIEW_SCHEDULED = "interview.scheduled"
    INTERVIEW_SIMULATION_STARTED = "interview.simulation.started"
    INTERVIEW_FEEDBACK_READY = "interview.feedback.ready"

    # Auto-apprentissage
    LEARNING_FEEDBACK_RECORDED = "learning.feedback.recorded"
    NEW_FORM_LEARNED = "learning.form.learned"

    # Actions utilisateur
    APPLICATION_UPDATED = "application.updated"
    PRIORITY_CHANGED = "priority.changed"
```

### 3. Frontend React (`ui/`)

Application web construite avec Vite + React + TypeScript.

```
ui/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── public/
│   └── icons/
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
│   │   ├── CVBuilder.tsx     # Construction + preview CV
│   │   ├── InterviewPrep.tsx # Coaching entretien + simulation
│   │   ├── Profile.tsx       # Profil utilisateur + contraintes
│   │   ├── Onboarding.tsx    # Wizard pour nouveaux utilisateurs
│   │   └── Analytics.tsx
│   ├── components/
│   │   ├── layout/
│   │   ├── dashboard/
│   │   ├── pipeline/
│   │   ├── cv/
│   │   ├── interview/
│   │   ├── tables/
│   │   └── common/
│   └── lib/
│       ├── types.ts
│       └── utils.ts
└── dist/                   # Build output → servi par FastAPI
```

### 4. Applications natives mobiles (`mobile/`)

Applications Android et iPhone construites avec React Native,
partageant la logique métier avec l'app web :

```
mobile/
├── package.json
├── app.json
├── src/
│   ├── screens/
│   │   ├── DashboardScreen.tsx
│   │   ├── ApplicationsScreen.tsx
│   │   ├── CVPreviewScreen.tsx
│   │   ├── InterviewPrepScreen.tsx
│   │   ├── ProfileScreen.tsx
│   │   └── OnboardingScreen.tsx
│   ├── components/
│   ├── api/
│   │   └── client.ts       # Même API que l'app web
│   ├── notifications/
│   │   └── push.ts          # Notifications push natives
│   └── shared/              # Logique partagée avec ui/
├── android/
└── ios/
```

Les apps natives communiquent avec le même backend FastAPI via l'API REST
et les WebSockets. Les notifications push natives remplacent les notifications
navigateur.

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

- Authentification requise pour le multi-utilisateur (JWT / sessions)
- Le serveur écoute sur `127.0.0.1` par défaut en mode local
- Mode cloud : HTTPS obligatoire, rate limiting, validation d'entrées
- SQLite en mode WAL pour lectures concurrentes API + agent
- Données utilisateur chiffrées (profils, CV, identifiants plateformes)

## Inférence adaptative (`src/app/llm/inference_router.py`)

Tous les utilisateurs n'ont pas un appareil capable de faire tourner un LLM.
Le système détecte automatiquement les capacités de l'appareil et route
l'inférence vers la meilleure option disponible :

```
┌─────────────────────────────────────────────────────────┐
│                    InferenceRouter                       │
│                                                         │
│  DeviceBenchmark ──→ capacité détectée                  │
│       │                                                 │
│       ├─ HIGH   → Ollama local (Gemma 4 12B / Qwen3:8b)│
│       ├─ MEDIUM → Ollama local (Gemma 4 4B / nano)      │
│       └─ LOW    → Cloud API (backend mutualisé)         │
│                                                         │
│  Fallback automatique : si local timeout → cloud        │
│  Cache de résultats : prompts identiques → réponse cachée│
└─────────────────────────────────────────────────────────┘
```

### Modèles supportés

| Modèle | Taille | Cible | Usage |
|--------|--------|-------|-------|
| Gemma 4 27B | ~16 GB RAM | PC puissant | Qualité maximale |
| Gemma 4 12B | ~8 GB RAM | PC standard | Qualité élevée |
| Gemma 4 4B | ~3 GB RAM | Smartphone haut de gamme | Bon compromis |
| Qwen3:8b | ~5 GB RAM | PC / serveur | Alternative Gemma |
| Nemotron | ~2 GB RAM | Appareil contraint | Tâches simples |
| Cloud mutualisé | 0 local | Appareil faible | Fallback universel |

### Structure fichiers

```
src/app/llm/
├── inference_router.py   # Routeur adaptatif (local vs cloud)
├── device_benchmark.py   # Détection capacités appareil
├── ollama_client.py      # Client Ollama local (existant)
├── cloud_client.py       # Client vers backend cloud mutualisé
├── model_selector.py     # Sélection automatique du meilleur modèle
└── cache.py              # Cache de réponses LLM
```

Le coût cloud est mutualisé : les utilisateurs premium financent l'inférence
cloud pour les utilisateurs gratuits sur appareils faibles. En phase de
démarrage (0 utilisateurs premium), le cloud n'est pas activé — tout est local.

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

### 6. Moteur de CV (`src/app/cv_engine/`)

Génération automatique de CV sur mesure pour chaque offre :

```
src/app/cv_engine/
├── __init__.py
├── profile_builder.py  # Construction profil à partir de Q&A guidées
├── cv_generator.py     # Génération CV adapté à l'offre (LLM)
├── ats_optimizer.py    # Optimisation mots-clés ATS
├── pdf_renderer.py     # Rendu PDF professionnel (templates multiples)
├── templates/          # Templates CV (modern, classic, minimal, etc.)
├── multi_lang.py       # Génération multi-langue (FR, EN, etc.)
└── feedback.py         # Apprentissage : quels CV obtiennent des réponses
```

Tables DB :
- `user_profiles` : profil complet utilisateur (expériences, compétences, formation)
- `cv_documents` : CV générés (par offre), avec score ATS et template utilisé
- `cv_feedback` : retour d'expérience (réponse obtenue, entretien décroché)

### 7. Moteur de candidature (`src/app/applier/`)

Génération et envoi automatisé de candidatures :

```
src/app/applier/
├── __init__.py
├── letter_engine.py    # Génération LLM de lettre sur mesure (profil + offre)
├── portfolio.py        # Intégration du projet comme preuve de compétence
├── adapters/
│   ├── __init__.py
│   ├── email.py        # Envoi par email (SMTP)
│   ├── webform.py      # Remplissage de formulaire web (Playwright)
│   ├── linkedin.py     # Candidature LinkedIn automatisée
│   ├── indeed.py       # Indeed Easy Apply
│   └── api.py          # API plateformes (quand disponible)
├── dispatcher.py       # Sélection du canal optimal par offre
├── queue.py            # File d'envoi avec rate limiting
└── tracker.py          # Suivi envoi + détection réponse
```

### 8. Coaching entretien (`src/app/interview_coach/`)

Préparation IA aux entretiens :

```
src/app/interview_coach/
├── __init__.py
├── simulator.py        # Simulation entretien (LLM joue le recruteur)
├── company_research.py # Fiches entreprise (culture, valeurs, questions)
├── star_method.py      # Générateur de réponses STAR
├── techniques.py       # Bibliothèque de techniques (mirroring, storytelling)
├── feedback.py         # Analyse des réponses + suggestions amélioration
└── salary_negotiation.py # Scripts et tactiques de négociation
```

Tables DB :
- `interview_sessions` : sessions de simulation (questions, réponses, feedback)
- `company_research_cache` : fiches entreprise (culture, valeurs, pièges)

### 9. Remplisseur de formulaires (`src/app/form_filler/`)

Automatisation du remplissage de formulaires de candidature :

```
src/app/form_filler/
├── __init__.py
├── analyzer.py         # Analyse structure d'un formulaire web
├── mapper.py           # Mapping champs formulaire ↔ profil utilisateur
├── filler.py           # Remplissage automatique (Playwright)
├── captcha.py          # Détection/contournement CAPTCHA basique
├── learned_forms/      # Templates de formulaires appris
└── learner.py          # Auto-apprentissage de nouveaux formulaires
```

### 10. Système d'auto-apprentissage (`src/app/self_learner/`)

Le système apprend de ses propres résultats :

```
src/app/self_learner/
├── __init__.py
├── feedback_loop.py    # Collecte résultats (réponse, entretien, refus, silence)
├── cv_optimizer.py     # Quels CV marchent mieux → ajustement templates
├── letter_optimizer.py # Quels styles de lettres obtiennent des réponses
├── form_learner.py     # Apprentissage de nouveaux formulaires
├── platform_adapter.py # Adaptation automatique à de nouvelles plateformes
└── knowledge_base.py   # Base de connaissances persistante et croissante
```

Tables DB :
- `learning_feedback` : résultats par candidature (taux de réponse, etc.)
- `form_templates` : structures de formulaires apprises
- `knowledge_entries` : connaissances acquises par le système

### 11. Suivi automatique (`src/app/followup/`)

```
src/app/followup/
├── __init__.py
├── response_detector.py  # Détection de réponse (email, plateforme)
├── scheduler.py          # Planification des relances
├── generator.py          # Génération LLM de messages de relance
└── escalator.py          # Notification utilisateur si entretien proposé
```

### Pipeline étendu (16 étapes)

```
1.  seed_discovery          ← existant
2.  source_expansion        ← existant
3.  candidate_promotion     ← existant
4.  crawl_openings          ← existant
5.  qualification           ← NOUVEAU : filtre offres vs profil
6.  evidence_harvest        ← existant
7.  company_intelligence    ← existant
8.  cv_generation           ← NOUVEAU : CV sur mesure par offre
9.  candidate_generation    ← NOUVEAU : lettre sur mesure par offre
10. form_filling            ← NOUVEAU : remplissage formulaires
11. auto_apply              ← NOUVEAU : envoi automatisé
12. follow_up               ← NOUVEAU : relances + détection réponse
13. interview_coaching      ← NOUVEAU : préparation entretiens
14. learning_feedback       ← NOUVEAU : retour d'expérience → optimisation
15. master_tracker          ← existant
16. sheets_sync             ← existant
```

## Évolution vers le multi-utilisateur

L'architecture est conçue pour évoluer d'un agent local single-user
vers un service multi-utilisateur :

### Phase locale (v1)
- SQLite, un seul utilisateur, réseau local
- CLI + interface web sur localhost

### Phase cloud (v2)
- Migration SQLite → PostgreSQL
- Authentification JWT / OAuth2
- API rate limiting par utilisateur
- Isolation des données par tenant
- Backend déployé (Docker sur VPS ou cloud)

### Phase scale (v3)
- Apps mobiles sur stores (Google Play, App Store)
- Queue de candidatures distribuée (Redis / Celery)
- Gestion des abonnements (Stripe)
- Monitoring et analytics utilisateurs
