# 04 — Couche API

## Convention générale

- Base URL : `http://localhost:8420/api/v1`
- Format : JSON
- Pagination : `?limit=50&offset=0` (défaut limit=50, max 500)
- Filtres : query params
- Réponses : `{ "data": [...] }` ou `{ "data": {...} }`
- Erreurs : `{ "error": "message", "code": "ERROR_CODE" }`
- WebSocket : `ws://localhost:8420/ws`

---

## Endpoints REST

### Dashboard

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/dashboard` | Stats globales + dernier cycle | Requêtes COUNT + workflow_runs |

**Réponse** :
```json
{
  "data": {
    "counts": {
      "openings": 847,
      "qualified": 312,
      "applied": 278,
      "responses": 14,
      "companies": 296,
      "sources": 58,
      "candidates": 124
    },
    "machine_status": {
      "state": "running",
      "auto_send_rate": 0.89,
      "response_rate": 0.05,
      "coverage_remote": 12,
      "coverage_onsite": 18,
      "coverage_countries": 7
    },
    "deltas_since_last_cycle": {
      "openings": 22,
      "qualified": 15,
      "applied": 12,
      "responses": 2
    },
    "last_cycle": {
      "workflow_run_id": 47,
      "status": "completed",
      "started_at": "2025-01-15T14:30:00",
      "duration_seconds": 512,
      "steps": [
        {"step_name": "seed_discovery", "status": "completed", "duration_seconds": 0.8},
        {"step_name": "qualification", "status": "completed", "duration_seconds": 3.2},
        {"step_name": "auto_apply", "status": "completed", "duration_seconds": 45.1}
      ]
    },
    "worker_status": "running"
  }
}
```

---

### Companies

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/companies` | Liste paginée | `list_companies()` via SQL |
| `GET` | `/companies/:id` | Détail une entreprise | `get_company_by_id()` |
| `PUT` | `/companies/:id` | Mise à jour partielle | `upsert_company()` |
| `GET` | `/companies/:id/intelligence` | Intelligence LLM | `get_company_intelligence_by_company_id()` |
| `GET` | `/companies/:id/openings` | Offres de l'entreprise | SQL filtre company_id |
| `GET` | `/companies/:id/applications` | Candidatures | `list_applications_for_company()` |
| `POST` | `/companies/:id/recrawl` | Forcer re-crawl | crawl ciblé + evidence harvest |

**Query params `/companies`** : `?search=&min_score=&has_intelligence=true&sort=score&order=desc&limit=50&offset=0`

---

### Openings

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/openings` | Liste paginée | SQL avec filtres |
| `GET` | `/openings/:id` | Détail une offre | `get_job_opening_by_id()` |
| `PUT` | `/openings/:id` | Mise à jour partielle | `upsert_job_opening()` |
| `POST` | `/openings/:id/apply` | Créer candidature | `create_application()` |

**Query params `/openings`** : `?company_id=&remote_type=&contract_type=&min_relevance=&status=&search=&sort=relevance_score&order=desc`

---

### Applications

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/applications` | Liste paginée | `list_applications()` |
| `GET` | `/applications/:id` | Détail candidature | `inspect_application()` |
| `POST` | `/applications` | Créer candidature | `create_application()` |
| `PATCH` | `/applications/:id` | Mise à jour statut/notes | `update_application_partial()` |
| `PUT` | `/applications/:id/letter` | Éditer lettre motivation | DB update |
| `POST` | `/applications/:id/followup` | Planifier relance | update next_followup_at |

**Query params `/applications`** : `?status=&company_id=&opening_id=&sort=applied_at&order=desc`

**Réponse PATCH** (body partiel) :
```json
{
  "status": "applied",
  "notes": "Envoyé via email RH"
}
```

---

### Sources

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/sources` | Liste sources actives | `list_sources()` |
| `GET` | `/sources/:id` | Détail source | `get_source_by_id()` + yield |
| `POST` | `/sources` | Ajouter source manuellement | `create_source()` |
| `PUT` | `/sources/:id` | Mise à jour | `upsert_source()` |
| `PATCH` | `/sources/:id/status` | Activer/désactiver | SQL update status |
| `POST` | `/sources/:id/crawl` | Forcer crawl immédiat | appel crawl direct |
| `PUT` | `/sources/:id/planning` | Crawler planning overrides | `upsert_source_crawl_planning_override()` |
| `DELETE` | `/sources/:id/planning` | Supprimer override | `delete_source_crawl_planning_override()` |

---

### Source Candidates

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/candidates` | Liste candidats | `list_source_candidates()` |
| `GET` | `/candidates/:id` | Détail candidat | `get_source_candidate_by_id()` |
| `POST` | `/candidates/:id/promote` | Promouvoir en source | `promote_candidate_to_source()` |
| `POST` | `/candidates/bulk-promote` | Promotion en lot | `bulk_promote_candidates()` |

**Query params `/candidates`** : `?is_promotable=true&source_type=&rejected=false&promoted=false`

---

### Workflow (Pipeline Control)

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/workflow/status` | Statut du worker | `read_lock()` + `is_stop_requested()` |
| `POST` | `/workflow/start` | Démarrer autopilot | Lancer `run_worker()` thread |
| `POST` | `/workflow/pause` | Pauser gracieusement autopilot | `request_stop()` via contrôle dédié |
| `POST` | `/workflow/resume` | Reprendre autopilot | Relancer `run_worker()` thread |
| `POST` | `/workflow/stop` | Arrêter gracieusement | `request_stop()` |
| `POST` | `/workflow/step` | Exécuter une seule étape | Appel step function ciblé |
| `GET` | `/workflow/runs` | Historique des cycles | `list_workflow_runs()` |
| `GET` | `/workflow/runs/:id` | Détail d'un cycle | `get_workflow_run_by_id()` + steps |
| `GET` | `/workflow/runs/latest` | Dernier cycle complet | SQL ORDER BY + LIMIT 1 |

**Réponse `/workflow/status`** :
```json
{
  "data": {
    "running": true,
    "pid": 12345,
    "started_at": "2025-01-15T14:00:00",
    "stop_requested": false,
    "current_cycle": 47,
    "current_step": "crawl_openings",
    "uptime_seconds": 1830
  }
}
```

---

### Intelligence

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/intelligence` | Liste fiches intelligence | SQL JOIN companies + intelligence |
| `GET` | `/intelligence/:company_id` | Fiche intelligence complète | `get_company_intelligence_by_company_id()` |
| `POST` | `/intelligence/:company_id/rebuild` | Reconstruire intelligence | `handle_companies_build_intelligence()` |

---

### Analytics

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/analytics/discovery` | Stats découverte par jour | SQL agrégats |
| `GET` | `/analytics/pipeline` | Temps moyen par étape | SQL agrégats workflow_run_steps |
| `GET` | `/analytics/sources` | Rendement par source | `compute_source_yield()` all |
| `GET` | `/analytics/funnel` | Funnel candidatures | SQL GROUP BY status |
| `GET` | `/analytics/machine` | Métriques machine candidature | taux envoi, réponse, couverture |

---

### Profil utilisateur

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/profile` | Profil complet de l'utilisateur | `get_user_profile()` |
| `PUT` | `/profile` | Mise à jour du profil | `upsert_user_profile()` |
| `GET` | `/profile/geography` | Zones géographiques configurées | Section géo du profil |
| `PUT` | `/profile/geography` | Mise à jour des zones | Merge partiel profil |
| `GET` | `/profile/skills` | Compétences et domaines | Section compétences |
| `PUT` | `/profile/skills` | Mise à jour compétences | Merge partiel profil |
| `GET` | `/profile/salary` | Contraintes salariales | Section salaire |
| `PUT` | `/profile/salary` | Mise à jour salaire | Merge partiel profil |
| `GET` | `/profile/blacklist` | Entreprises/secteurs exclus | Section blacklist |
| `PUT` | `/profile/blacklist` | Mise à jour blacklist | Merge partiel profil |
| `GET` | `/profile/portfolio` | Projets portfolio (dont ce système) | Section portfolio |
| `PUT` | `/profile/portfolio` | Mise à jour portfolio | Merge partiel profil |

**Réponse `GET /profile`** :
```json
{
  "data": {
    "geography": {
      "onsite_zones": [
        {"center": "Toulouse", "mode": "public_transport", "max_minutes": 45}
      ],
      "remote_policy": "full_remote_worldwide"
    },
    "skills": ["Python", "AI/ML", "Data Engineering", "System Architecture"],
    "salary": {
      "minimum_annual_gross": 55000,
      "target_annual_gross": 70000,
      "currency": "EUR",
      "negotiate_up": true
    },
    "process_preferences": {
      "minimize_human_contact": true,
      "prefer_async_communication": true,
      "auto_apply_enabled": true,
      "auto_followup_enabled": true
    },
    "portfolio": [
      {
        "name": "FastJobCrawler",
        "description": "Système autonome de prospection emploi par IA",
        "url": "https://github.com/user/fastjobcrawler",
        "is_proof_of_competence": true
      }
    ],
    "blacklist": {
      "companies": ["CompanyX"],
      "sectors": [],
      "keywords": []
    }
  }
}
```

---

### Qualification

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/qualification/queue` | Offres en attente de qualification | SQL where qualified_at IS NULL |
| `GET` | `/qualification/matched` | Offres qualifiées (match profil) | SQL where qualified = true |
| `GET` | `/qualification/rejected` | Offres rejetées par qualification | SQL where qualified = false |
| `POST` | `/qualification/run` | Lancer une passe de qualification | `qualify_openings()` |
| `GET` | `/qualification/stats` | Taux de qualification, répartition | SQL agrégats |

---

### Machine de candidature

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/machine/status` | État de la machine (en marche, file, stats) | `get_machine_status()` |
| `POST` | `/machine/start` | Démarrer la machine auto-apply | Lancer thread machine |
| `POST` | `/machine/stop` | Arrêter la machine | `request_machine_stop()` |
| `GET` | `/machine/queue` | File d'envoi en attente | SQL where send_status = pending |
| `GET` | `/machine/sent` | Candidatures envoyées | SQL where send_status = sent |
| `GET` | `/machine/failed` | Envois échoués | SQL where send_status = failed |
| `POST` | `/machine/retry/:id` | Retenter un envoi échoué | Re-queue candidature |
| `GET` | `/machine/metrics` | Métriques détaillées envoi | Taux, canal, temps moyen |

---

### Relances (Follow-up)

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/followup/pending` | Relances planifiées | SQL where followup_at <= now |
| `GET` | `/followup/sent` | Relances envoyées | SQL where followup_sent = true |
| `POST` | `/followup/run` | Lancer une passe de relance | `run_followups()` |
| `GET` | `/followup/:application_id` | Historique relances d'une candidature | SQL by application_id |
| `POST` | `/followup/:application_id/skip` | Ne pas relancer cette candidature | update skip_followup |

---

### CV — Génération et gestion

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/cv/profile` | Profil de base pour CV (expériences, compétences) | `get_cv_profile()` |
| `PUT` | `/cv/profile` | Mise à jour profil CV | `upsert_cv_profile()` |
| `GET` | `/cv/documents` | Liste des CV générés | SQL cv_documents |
| `GET` | `/cv/documents/:id` | Détail d'un CV | `get_cv_document_by_id()` |
| `POST` | `/cv/generate` | Générer un CV pour une offre | `generate_cv(opening_id, template, lang)` |
| `GET` | `/cv/documents/:id/pdf` | Télécharger le PDF du CV | Serve PDF file |
| `PUT` | `/cv/documents/:id` | Éditer un CV manuellement | DB update |
| `POST` | `/cv/documents/:id/regenerate` | Regénérer un CV | `regenerate_cv()` |
| `GET` | `/cv/templates` | Templates CV disponibles | Liste templates |
| `GET` | `/cv/stats` | Stats CV (taux réponse par template, etc.) | SQL agrégats |

**Réponse `POST /cv/generate`** :
```json
{
  "data": {
    "cv_id": 42,
    "opening_id": 156,
    "template": "modern",
    "language": "fr",
    "ats_score": 92,
    "pdf_url": "/api/v1/cv/documents/42/pdf",
    "highlights": ["Python +8 ans", "Architecture système", "LLM/IA"],
    "generated_at": "2025-01-15T14:35:00"
  }
}
```

---

### Coaching entretien

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/interview/upcoming` | Entretiens à venir | SQL where interview_date >= now |
| `POST` | `/interview/schedule` | Programmer un entretien | `create_interview_session()` |
| `GET` | `/interview/:id` | Détail session entretien | `get_interview_session()` |
| `GET` | `/interview/:id/company-brief` | Fiche entreprise pour l'entretien | `generate_company_brief()` |
| `POST` | `/interview/:id/simulate` | Lancer une simulation d'entretien | `start_interview_simulation()` |
| `POST` | `/interview/:id/simulate/respond` | Répondre à une question simulation | `submit_simulation_response()` |
| `GET` | `/interview/:id/simulate/feedback` | Feedback post-simulation | `get_simulation_feedback()` |
| `GET` | `/interview/techniques` | Bibliothèque de techniques | `list_techniques()` |
| `GET` | `/interview/techniques/:id` | Détail d'une technique | `get_technique()` |
| `POST` | `/interview/:id/salary-prep` | Préparation négociation salariale | `prepare_salary_negotiation()` |

**Réponse `POST /interview/:id/simulate`** :
```json
{
  "data": {
    "simulation_id": 7,
    "interviewer_persona": "RH puis technique",
    "first_question": "Pouvez-vous vous présenter en 2 minutes ?",
    "company_context": "Sopra Steria, DSI, équipe Python ML",
    "tips": ["Mentionner l'expérience LLM", "Parler du projet FastJobCrawler"]
  }
}
```

---

### Remplissage de formulaires

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/forms/known` | Formulaires appris (plateformes connues) | SQL form_templates |
| `GET` | `/forms/unknown` | Formulaires non supportés rencontrés | SQL where learned = false |
| `POST` | `/forms/analyze` | Analyser un formulaire inconnu | `analyze_form_structure()` |
| `GET` | `/forms/:id` | Détail d'un template de formulaire | `get_form_template()` |
| `GET` | `/forms/stats` | Stats remplissage (succès, échecs) | SQL agrégats |

---

### Onboarding (nouveaux utilisateurs)

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/onboarding/status` | Étape courante du wizard | `get_onboarding_status()` |
| `POST` | `/onboarding/step/:n` | Soumettre une étape du wizard | `submit_onboarding_step()` |
| `GET` | `/onboarding/preview` | Preview du profil construit | `preview_onboarding_profile()` |
| `POST` | `/onboarding/complete` | Finaliser l'onboarding | `complete_onboarding()` |

---

### Abonnement et monétisation (futur)

| Méthode | Endpoint | Description | Backend |
|---------|----------|-------------|---------|
| `GET` | `/subscription` | État de l'abonnement | `get_subscription()` |
| `POST` | `/subscription/upgrade` | Passer en premium | `upgrade_subscription()` |
| `GET` | `/subscription/usage` | Usage courant (candidatures restantes) | SQL compteurs |
| `GET` | `/subscription/plans` | Plans disponibles | Config statique |

---

## WebSocket

### Connexion

```javascript
const ws = new WebSocket("ws://localhost:8420/ws");
```

### Format des messages

Serveur → Client :
```json
{
  "type": "step.completed",
  "timestamp": "2025-01-15T14:32:05.123Z",
  "data": {
    "step": "crawl_openings",
    "elapsed": 45.2,
    "result": {"sources_crawled": 12, "openings_found": 22}
  }
}
```

Client → Serveur :
```json
{
  "type": "subscribe",
  "channels": ["workflow", "discovery", "applications"]
}
```

### Canaux d'événements

| Canal | Événements |
|-------|-----------|
| `workflow` | `cycle.started`, `cycle.completed`, `step.started`, `step.completed`, `step.failed` |
| `discovery` | `source.discovered`, `source.crawled`, `opening.found`, `company.discovered` |
| `intelligence` | `llm.call.started`, `llm.call.completed`, `intelligence.built`, `letter.generated` |
| `qualification` | `opening.qualified`, `opening.rejected` |
| `machine` | `application.generated`, `application.sent`, `application.failed`, `application.response` |
| `followup` | `followup.sent`, `followup.response`, `interview.proposed` |
| `cv` | `cv.generated`, `cv.feedback.received` |
| `interview` | `interview.scheduled`, `interview.simulation.started`, `interview.feedback.ready` |
| `learning` | `learning.feedback.recorded`, `learning.form.learned` |
| `applications` | `application.updated`, `priority.changed` |

### Reconnexion

Le client frontend implémente un reconnect automatique avec backoff exponentiel :
- Délai initial : 1s
- Max : 30s
- Heartbeat ping/pong toutes les 30s

---

## Mapping API → Core

Chaque endpoint appelle directement des fonctions existantes du core. 
Aucune duplication de logique. Le service layer est une fine couche de coordination :

```python
# Exemple: route companies
@router.get("/companies")
async def list_companies(
    search: str | None = None,
    min_score: int | None = None,
    has_intelligence: bool | None = None,
    sort: str = "canonical_name",
    order: str = "asc",
    limit: int = 50,
    offset: int = 0,
    db: sqlite3.Connection = Depends(get_db),
):
    # Appel direct à la persistence existante
    rows = persistence.list_companies(
        db, search=search, min_score=min_score, limit=limit, offset=offset
    )
    total = persistence.count_companies(db, search=search, min_score=min_score)
    return {"data": rows, "total": total, "limit": limit, "offset": offset}
```

```python
# Exemple: contrôle workflow
@router.post("/workflow/start")
async def start_workflow(workflow_svc: WorkflowService = Depends(get_workflow_svc)):
    workflow_svc.start()  # Lance run_worker() dans un thread
    return {"data": {"status": "starting"}}
```

---

## Dépendances Python ajoutées

```
fastapi>=0.115
uvicorn[standard]>=0.34
websockets>=14.0
```

Le serveur tourne via `uvicorn` embarqué, lancé depuis le CLI :
```python
# src/app/cli/serve.py
def handle_serve(args):
    import uvicorn
    from app.server.app import create_app
    app = create_app(db_path=args.db)
    uvicorn.run(app, host=args.host, port=args.port)
```
