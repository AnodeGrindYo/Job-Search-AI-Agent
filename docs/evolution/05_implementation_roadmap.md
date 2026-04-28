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

## Phase 6 — Machine de candidature autonome

### EVO-0024 : Profil de prospection + qualification automatique

**Scope** :
- Table DB `user_profile` : géographie, remote policy, salaire, compétences, blacklists, canaux préférés
- API CRUD profil : `GET/PUT /api/v1/profile`
- Moteur de qualification : pour chaque offre crawlée, matching automatique contre le profil
  - Filtre géographique (Toulouse TC ou full-remote)
  - Filtre salaire (fourchette min/cible)
  - Filtre contrat (CDI, freelance, exclusion CDD/stage)
  - Filtre blacklist (entreprises, secteurs, mots-clés)
- Nouvelle colonne `qualification_status` sur `job_openings`
- Nouvelle étape pipeline : `qualification` après `crawl_openings`
- Tests unitaires pour chaque filtre + combinaison

**Vérification** : Les offres crawlées sont automatiquement qualifiées ou rejetées selon le profil

### EVO-0025 : Génération de candidature sur mesure

**Scope** :
- Le LLM génère une lettre **spécifique à chaque offre**, pas un template générique
- Intégration du profil utilisateur dans le prompt (compétences, projet portfolio)
- Le projet FastJobCrawler lui-même est inclus comme preuve de compétence
- Analyse LLM du matching offre ↔ profil : points forts à mettre en avant
- Scoring salarial : les offres mieux payées sont traitées en priorité
- Nouvelle étape pipeline : `candidate_generation` (remplace `motivation_letters`)

**Vérification** : Chaque lettre est unique et mentionne des éléments spécifiques de l'offre + le projet

### EVO-0026 : Envoi automatisé de candidatures

**Scope** :
- Adaptateurs d'envoi par canal :
  - Email direct (SMTP, template HTML)
  - Formulaire web (Crawl4AI form filling)
  - API plateforme (Indeed, LinkedIn apply si API disponible)
- Détection automatique du canal optimal par offre
- File d'attente d'envoi avec rate limiting (pas de spam)
- Log de chaque envoi (timestamp, canal, statut, réponse)
- Retry automatique sur erreur transitoire
- Nouvelle étape pipeline : `auto_apply` après `candidate_generation`

**Vérification** : Candidatures envoyées automatiquement, logs complets, pas de doublon

### EVO-0027 : Suivi et relances automatiques

**Scope** :
- Détection automatique de réponse (email parsing, page check)
- Planification de relances (configurable : délai, max relances)
- Génération LLM de message de relance contextuel
- Envoi automatique de la relance au bon moment
- Escalade vers l'utilisateur uniquement si entretien proposé
- Nouvelle étape pipeline : `follow_up`
- Notifications push (WebSocket) quand une réponse arrive

**Vérification** : Relances envoyées automatiquement après délai configuré

### EVO-0028 : Page UI Profil de prospection

**Scope** :
- Page complète de configuration du profil (voir spec UI page 8)
- Géographie, compétences, salaire, préférences de processus
- Portfolio / preuves à inclure dans les candidatures
- Blacklists éditables
- Effet immédiat sur le prochain cycle de la machine

### EVO-0029 : Couverture mondiale de sources

**Scope** :
- Expansion massive des sources : job boards internationaux (remote-first)
- Agrégateurs mondiaux : LinkedIn Jobs, Indeed mondial, Glassdoor, RemoteOK, WeWorkRemotely, etc.
- Adaptateurs de parsing pour chaque plateforme majeure
- Discovery LLM de nouvelles sources spécialisées par domaine
- Monitoring de couverture : % des offres pertinentes mondiales couvertes

**Vérification** : Le système crawle des sources sur 3+ continents

---

## Phase 7 — Moteur de CV intelligent

### EVO-0030 : Profil CV et construction guidée

**Scope** :
- Table DB `user_profiles` étendue : expériences détaillées, formations, langues, certifications
- Onboarding guidé par questions/réponses pour construire le profil même sans savoir écrire un CV
- L'IA reformule et professionnalise les réponses brutes de l'utilisateur
- API : `GET/PUT /api/v1/cv/profile`
- Tests unitaires profil + reformulation

**Vérification** : Un utilisateur non-technique peut construire un profil complet via Q&A

### EVO-0031 : Génération CV par offre

**Scope** :
- Pour chaque offre qualifiée, génération d'un CV sur mesure par le LLM
- Réordonnancement des compétences selon l'offre
- Intégration des mots-clés de l'annonce (optimisation ATS)
- Templates multiples (modern, classic, minimal)
- Score ATS calculé pour chaque CV
- Nouvelle étape pipeline : `cv_generation` avant `candidate_generation`
- API : `POST /api/v1/cv/generate`, `GET /api/v1/cv/documents`

**Vérification** : Deux offres différentes produisent deux CV différents, score ATS > 80

### EVO-0032 : Rendu PDF professionnel

**Scope** :
- Templates PDF avec typographie soignée (WeasyPrint ou fpdf2)
- Mise en page optimisée lecture humaine ET parsers ATS
- Multi-langue : FR, EN, ES (au minimum)
- API : `GET /api/v1/cv/documents/:id/pdf`
- Preview inline dans l'UI

**Vérification** : PDFs produits passent les tests de parsers ATS populaires

### EVO-0033 : Page UI CV Builder

**Scope** :
- Page CV Builder (voir spec UI page 7)
- Galerie CV générés avec score ATS et stats
- Preview PDF inline avec sélection template/langue
- Édition manuelle avant envoi
- Statistiques : quel template obtient le meilleur taux de réponse

---

## Phase 8 — Coaching entretien IA

### EVO-0034 : Moteur de simulation d'entretien

**Scope** :
- Le LLM joue le rôle du recruteur, pose des questions basées sur l'offre et l'entreprise
- Questions techniques + comportementales + pièges
- Analyse des réponses de l'utilisateur avec feedback structuré
- Score de performance par simulation
- Tables DB : `interview_sessions`, `simulation_responses`
- API : `POST /api/v1/interview/:id/simulate`

**Vérification** : Simulation complète (5+ questions), feedback pertinent

### EVO-0035 : Recherche entreprise et techniques

**Scope** :
- Génération automatique de fiches entreprise (culture, valeurs, questions probables)
- Bibliothèque de techniques : STAR, storytelling, mirroring, gestion du stress
- Préparation négociation salariale : benchmarks, scripts, tactiques
- API : `GET /api/v1/interview/:id/company-brief`, `GET /api/v1/interview/techniques`

### EVO-0036 : Page UI Coaching entretien

**Scope** :
- Page Interview Prep (voir spec UI page 8)
- Liste des entretiens à venir
- Chat de simulation avec le recruteur IA
- Fiches entreprise consultables
- Bibliothèque de techniques

---

## Phase 9 — Auto-apprentissage et formulaires intelligents

### EVO-0037 : Apprentissage par retour d'expérience

**Scope** :
- Collecte automatique des résultats : réponse, silence, refus, entretien, offre
- Corrélation résultats ↔ CV utilisé, lettre utilisée, template, canal d'envoi
- Ajustement automatique : favoriser les templates/styles qui fonctionnent
- Table DB : `learning_feedback`
- Rapports auto-apprentissage consultables dans Analytics

**Vérification** : Après 50+ candidatures, le système favorise les patterns gagnants

### EVO-0038 : Remplisseur de formulaires adaptatif

**Scope** :
- Analyse automatique de la structure d'un formulaire web inconnu
- Mapping champs formulaire ↔ profil utilisateur (LLM)
- Remplissage automatique via Playwright/Crawl4AI
- Si un formulaire échoue, le système apprend sa structure pour la prochaine fois
- Table DB : `form_templates`
- API : `GET /api/v1/forms/known`, `POST /api/v1/forms/analyze`

**Vérification** : Le système remplit correctement des formulaires de 3+ plateformes différentes

### EVO-0039 : Adaptation automatique à de nouvelles plateformes

**Scope** :
- Quand un nouveau job board est découvert, le système analyse sa structure
- Apprentissage automatique du parsing de ce site
- Enrichissement continu de la base de connaissances du crawleur
- Monitoring de la qualité du parsing par site

---

## Phase 10 — Applications natives, control room, et multi-device

### EVO-0040 : Application Android native

**Scope** :
- Projet React Native avec navigation, écrans principaux
- Dashboard, candidatures, CV, coaching entretien
- Notifications push natives (entretien décroché, réponse reçue)
- Communication avec le backend FastAPI
- Publication Google Play Store

### EVO-0041 : Application iPhone native

**Scope** :
- Même base React Native que Android
- Adaptation iOS (navigation, design, guidelines Apple)
- Notifications push APNs
- Publication App Store

### EVO-0042 : Onboarding universel

**Scope** :
- Wizard d'inscription pour tout type d'utilisateur (voir spec UI page 9)
- Questions en langage naturel, pas de jargon
- L'IA construit un profil complet à partir de réponses brutes
- Multilingue (FR, EN, ES minimum)
- API : `POST /api/v1/onboarding/step/:n`

### EVO-0043 : Architecture multi-utilisateur

**Scope** :
- Migration SQLite → PostgreSQL
- Authentification JWT / OAuth2
- Isolation des données par utilisateur
- Rate limiting par utilisateur
- Backend déployable en cloud (Docker)

### EVO-0046 : Poste de commandement desktop

**Scope** :
- Renforcer l'UI desktop existante en vrai control room dense et orienté opérations
- Revoir le shell desktop : raccourcis clavier, panneaux redimensionnables, vues split-pane, feed live unifié, actions contextuelles plus rapides
- Ajouter des points d'entrée explicites pour le centre de modèles et les appareils distants
- Ajouter un chemin de lancement local plus simple pour ouvrir rapidement l'UI desktop et l'API hôte sans une longue séquence manuelle
- Garder SQLite comme source de vérité, l'UI comme couche de projection + contrôle

### EVO-0047 : Centre de modèles Ollama

**Scope** :
- Inventaire local des modèles installés et chargés
- Récupération d'un catalogue distant de modèles compatibles avec provenance explicite
- Ingestion de benchmarks avec source, date, métriques et granularité explicites
- Profil matériel local de l'hôte (CPU, RAM, VRAM, stockage disponible, OS)
- Classement des modèles selon performance, compatibilité matérielle, usage, et coût local
- Orchestration d'installation/téléchargement pilotée depuis le backend hôte
- Politique de sélection de modèle par tâche sans prétendre qu'iPhone exécute Ollama localement

### EVO-0048 : Contrôle mobile du poste local

**Scope** :
- Définir les écrans Android/iPhone pour monitorer le poste hôte desktop
- Dashboard mobile, activité live, candidatures, CV, coaching entretien, centre de modèles distant, télécommande workflow
- Contrat de commandes bornées entre mobile et backend desktop via API/WebSocket
- Politique de lecture temps réel, files de commandes, ack, retry, et états offline
- Première tranche centrée sur monitoring + contrôles bornés, sans prétendre qu'un pairing sécurisé complet existe déjà

### EVO-0049 : Pairing appareil et sécurité des commandes distantes

**Scope** :
- Appairage appareil mobile ↔ poste desktop
- Authentification, autorisation, rotation/révocation, et audit des commandes distantes
- Politique de commandes sensibles, idempotence, replay protection, et traçabilité
- Validation des contraintes réseau local / accès distant / notifications
- Déverrouiller ensuite seulement les commandes écriture sensibles depuis mobile

---

## Phase 11 — Monétisation

### EVO-0044 : Modèle freemium

**Scope** :
- Tier gratuit : profil, recherche, quelques candidatures/mois, CV basique
- Tier premium : candidatures illimitées, CV sur mesure, coaching entretien, relances
- Tier enterprise : API pour cabinets, volume illimité, support
- Intégration paiement (Stripe)
- API : `GET /api/v1/subscription`, `POST /api/v1/subscription/upgrade`

### EVO-0045 : Quotas et métriques usage

**Scope** :
- Compteurs d'usage par utilisateur (candidatures/mois, CV générés, simulations)
- Gestion des limites par tier
- Dashboard admin : métriques globales, revenus, utilisateurs actifs

---

## Résumé des phases

| Phase | Items | Livrable |
|-------|-------|----------|
| 0 — Fondations | EVO-0001 à 0002 | Serveur qui répond |
| 1 — API read | EVO-0003 à 0008 | API lecture complète |
| 2 — API write + WS | EVO-0009 à 0013 | API complète + temps réel |
| 3 — Frontend scaffold | EVO-0014 à 0016 | Dashboard + pipeline live |
| 4 — Pages entités | EVO-0017 à 0020 | Toutes les pages fonctionnelles |
| 5 — Polish | EVO-0021 à 0023 | Analytics + mobile + dark mode |
| 6 — Machine candidature | EVO-0024 à 0029 | Candidature autonome mondiale |
| 7 — Moteur de CV | EVO-0030 à 0033 | CV sur mesure par offre |
| 8 — Coaching entretien | EVO-0034 à 0036 | Simulation + préparation IA |
| 9 — Auto-apprentissage | EVO-0037 à 0039 | Système qui apprend de lui-même |
| 10 — Natif + control room | EVO-0040 à 0043, EVO-0046 à 0049 | Apps Android/iPhone + desktop host + pilotage multi-device |
| 11 — Monétisation | EVO-0044 à 0045 | Freemium + Stripe |
| **TOTAL** | **49 items** | **Plateforme d'emploi complète** |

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
         Phase 5 (EVO-0021..0023) ← Polish + responsive
                │
                ▼
         Phase 6 (EVO-0024..0029) ← Machine de candidature autonome
                │
                ▼
         Phase 7 (EVO-0030..0033) ← Moteur de CV intelligent
                │
                ▼
         Phase 8 (EVO-0034..0036) ← Coaching entretien IA
                │
                ├─── Phase 9 (EVO-0037..0039) ← Auto-apprentissage
                │
                ▼
         Phase 10 (EVO-0040..0043, EVO-0046..0049) ← Apps natives + control room + multi-device
                │
                ▼
         Phase 11 (EVO-0044..0045) ← Monétisation
```

Les phases 2 et 3 peuvent partiellement se chevaucher : le frontend scaffold peut
commencer dès que l'API read est en place, tandis que l'API write s'ajoute en parallèle.

Les phases 7 et 8 peuvent se chevaucher : le moteur de CV est indépendant du
coaching entretien. La phase 9 (auto-apprentissage) commence dès que la phase 6
(machine de candidature) produit des données de résultats.

La phase 6 est le cœur stratégique du projet. Les phases 0-5 construisent
l'infrastructure nécessaire. La phase 7 (CV) est le deuxième pilier critique :
sans CV sur mesure, la candidature est incomplète. Les phases 8-9 amplifient
l'efficacité. Les phases 10-11 préparent le passage à l'échelle et la viabilité
économique.

L'ambition finale : une plateforme qui rend le pouvoir aux travailleurs,
accessible à tous, sur tous les appareils, dans tous les pays.
