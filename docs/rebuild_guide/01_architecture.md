# 01 — Architecture

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLI (argparse)                           │
│  fastjobcrawler <domain> <command> [options]                    │
└──────────────┬──────────────────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────────┐
│                     Worker / Autopilot                           │
│  Boucle de 9 étapes exécutées séquentiellement par cycle        │
│  Mode --once (un cycle) ou --loop (continu avec pause)          │
└──────────────┬──────────────────────────────────────────────────┘
               │
  ┌────────────┼────────────┬──────────────┬──────────────┐
  ▼            ▼            ▼              ▼              ▼
┌──────┐  ┌────────┐  ┌─────────┐  ┌───────────┐  ┌──────────┐
│Source│  │Crawler │  │Enrichis-│  │ LLM Local │  │  Sync    │
│Disco-│  │(Crawl  │  │sement & │  │ (Ollama)  │  │ (Google  │
│very  │  │ 4AI)   │  │Scoring  │  │           │  │  Sheets) │
└──┬───┘  └───┬────┘  └────┬────┘  └─────┬─────┘  └────┬─────┘
   │          │            │              │              │
   └──────────┴────────────┴──────┬───────┘              │
                                  ▼                      │
                        ┌─────────────────┐              │
                        │  SQLite (source  │◄─────────────┘
                        │   de vérité)     │
                        └─────────────────┘
```

## Les 7 couches

### 1. Source Discovery — Trouver où chercher

**But** : Construire et enrichir une base de sources d'offres d'emploi (job boards, pages carrières, ESN, agrégateurs).

**Flux** :
```
Sources seed (connues)
        │
        ▼
Harvest (extraction de liens depuis les sources connues)
        │
        ▼
Active Discovery (LLM génère des requêtes → recherche web → LLM classifie les résultats)
        │
        ▼
source_candidates (table SQLite — candidats non encore validés)
        │
        ▼
Promotion (candidats à haute confiance → sources_registry)
```

**Tables** : `sources_registry` (sources actives), `source_candidates` (candidats en attente)

**Composants clés** :
- `discovery.py` — sources seed curées manuellement
- `active_discovery.py` — pipeline LLM + recherche web
- `query_generator.py` — LLM génère des requêtes de recherche ciblées
- `llm_classifier.py` — LLM classifie chaque URL trouvée (type de site, pertinence, géographie)
- `harvest.py` — extraction de liens + scoring heuristique
- `expand_registry.py` — promotion batch des candidats vers le registre

### 2. Crawler — Collecter les offres

**But** : Parcourir les sources enregistrées et extraire les offres d'emploi.

**Flux** :
```
sources_registry (sources actives, triées par priorité)
        │
        ▼
Crawl4AI (crawl des pages, extraction du contenu)
        │
        ▼
Parsers (site-spécifiques ou LLM générique)
        │
        ▼
job_openings (table SQLite — une ligne par offre)
```

**Parsers disponibles** :
| Type | Exemple | Avantage |
|------|---------|----------|
| CSS/Regex site-spécifique | `aijobs_com.py`, `weworkremotely.py` | Rapide, fiable sur sites connus |
| LLM générique | `llm_job_extractor.py` | Fonctionne sur tout site inconnu |
| LLM carrières | `llm_careers.py` | Spécialisé pages carrières entreprises |

**Le parser LLM générique fonctionne en 2 étapes** :
1. **Classification** : le LLM détermine le type de page (listing, single_job, careers_hub, irrelevant)
2. **Extraction** : selon le type, un prompt adapté extrait les offres en JSON structuré

### 3. Scoring & Normalisation — Trier et qualifier

**But** : Scorer chaque offre par pertinence, normaliser les données brutes.

**Scoring (déterministe, pas de LLM)** :
```python
score = 0.0
# Signaux positifs titre : +0.35 (Python Dev, ML Engineer, Data Scientist...)
# Signaux positifs location : +0.20 (Toulouse, full-remote)
# Absence de rejet : +0.45
# Signaux négatifs : hard-cap à 0.25 (Sales, HR, Marketing, stage...)
```

**Normalisation** :
- `normalize_title()` — supprime H/F, espaces, artefacts
- `infer_seniority()` — junior, mid, senior, lead, staff
- `normalize_location()` — Toulouse, Paris, Remote...
- `infer_remote_type()` — full, hybrid, onsite

### 4. Enrichissement & Intelligence — Comprendre les entreprises

**But** : Construire un profil riche de chaque entreprise pour qualifier les candidatures.

**2 niveaux** :
1. **Heuristiques déterministes** (~60 patterns regex) :
   - Signaux AI/ML (mots-clés dans les pages)
   - Signaux remote-friendly
   - Présence Toulouse / France
   - Signaux de recrutement actif

2. **Analyse LLM** (optionnelle, enrichit) :
   - Résumé d'activité
   - Stack technique probable
   - Culture d'entreprise
   - Meilleur angle de positionnement pour le candidat
   - Score de fit (0.0-1.0) avec justification
   - Signaux faibles (opportunités, red flags)

**Table** : `company_intelligence`

### 5. LLM Local — Le moteur d'intelligence

**Backend** : Ollama (serveur local, API REST `http://localhost:11434`)

**Modèle principal** : `qwen3:8b` (bon ratio qualité/vitesse pour 8B paramètres)
**Modèle secondaire** : `nemotron-cascade-2-30b-a3b` (30B, pour analyses plus lourdes)

**Client** :
```python
def generate(
    prompt: str,
    *,
    model: str = "qwen3:8b",
    system: str | None = None,
    base_url: str = "http://localhost:11434",
    timeout: int = 300,
    temperature: float = 0.1,  # 0.7 pour la rédaction créative
) -> str:
```

**Usages du LLM dans le système** :

| Module | Usage | Température |
|--------|-------|-------------|
| `llm_job_extractor.py` | Classification + extraction d'offres | 0.1 |
| `llm_classifier.py` | Classification de sites web | 0.1 |
| `query_generator.py` | Génération de requêtes de recherche | 0.1 |
| `company_analyst.py` | Analyse d'entreprise + fit score | 0.1 |
| `careers_discovery.py` | Détection d'URL carrières | 0.1 |
| `motivation_writer.py` | Lettres de motivation + emails | 0.7 |

**Pattern systématique** : tous les prompts demandent du JSON uniquement, pas de markdown ni d'explication. Un parsing défensif gère les réponses mal formatées.

### 6. Génération de contenu — Lettres et emails

**But** : Générer des lettres de motivation et emails de candidature personnalisés.

**Entrées** :
- Profil utilisateur (extrait du CV — voir [04_cv_integration.md](04_cv_integration.md))
- Contexte entreprise (données + intelligence)
- Contexte poste (si candidature ciblée) ou candidature spontanée

**Sorties** :
- Lettre de motivation (FR ou EN)
- Email de candidature (FR ou EN)
- Export PDF optionnel (via fpdf2)

### 7. Sync — Projection opérationnelle

**But** : Exporter les données vers Google Sheets pour un suivi visuel.

**Principe** :
- SQLite reste la **source de vérité**
- Google Sheets est une **projection** en lecture (dashboard opérationnel)
- La sync est idempotente : full-refresh ou incrémentale
- Les modifications manuelles dans Sheets ne remontent PAS dans la DB

**Librairie** : `gspread` + auth Google API

---

## Pipeline Autopilot — Les 9 étapes d'un cycle

```
┌─ Cycle N ──────────────────────────────────────────────────────────────┐
│                                                                        │
│  1. seed_discovery          Charger les sources seed curées            │
│  2. source_expansion        Harvest + scorer des candidats             │
│  3. candidate_promotion     Promouvoir les candidats haute confiance   │
│  4. crawl_openings          Crawler les sources actives → offres       │
│  5. company_evidence_harvest Collecter les signaux entreprise          │
│  6. company_intelligence    Analyse LLM des entreprises                │
│  7. motivation_letters      Générer lettres + emails                   │
│  8. master_tracker_refresh  Mettre à jour le suivi candidatures        │
│  9. sheets_sync             Synchroniser vers Google Sheets            │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
         │                                          │
         │ (mode boucle)    pause configurable       │
         └──────────────── sleep_seconds ────────────┘
```

**Contrôles de budget par cycle** : limites sur le nombre de sources expansées, candidats promus, crawls, lettres générées.

**Mécanismes de contrôle** :
- `worker.lock` — empêche l'exécution concurrente
- `worker.stop` — déclenche un arrêt propre entre les étapes

---

## Schéma de base de données

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│ sources_registry │────►│  job_openings     │────►│  applications   │
│                 │     │                  │     │                 │
│ id              │     │ id               │     │ id              │
│ source_name     │     │ company_id (FK)  │     │ company_id (FK) │
│ root_url        │     │ source_id (FK)   │     │ opening_id (FK) │
│ source_type     │     │ raw_title        │     │ status          │
│ status          │     │ relevance_score  │     │ applied_at      │
│ yield_score     │     │ remote_type      │     │ cv_version      │
└────────┬────────┘     │ contract_type    │     │ message_version │
         │              │ posting_url      │     └─────────────────┘
         │              └──────────────────┘
         │
┌────────▼────────┐     ┌──────────────────┐     ┌─────────────────┐
│source_candidates│     │  companies        │────►│company_         │
│                 │     │                  │     │intelligence     │
│ discovered_url  │     │ id               │     │                 │
│ confidence_score│     │ name             │     │ llm_fit_score   │
│ llm_score       │     │ domain           │     │ llm_positioning │
│ llm_site_type   │     │ careers_url      │     │ ai_signals      │
│ is_promotable   │     │ fit_score        │     │ remote_signals  │
└─────────────────┘     └──────────────────┘     └─────────────────┘
```

**Tables additionnelles** : `execution_logs`, `workflow_runs`, `workflow_run_steps`, `application_targets`, `source_crawl_planning_overrides`

---

## Stack technique

| Composant | Technologie | Rôle |
|-----------|------------|------|
| Langage | Python 3.11+ | Tout le code |
| LLM | Ollama + Qwen3:8b | Inférence locale |
| Crawler | Crawl4AI | Scraping web |
| BDD | SQLite | Stockage persistant |
| Recherche web | duckduckgo-search | Découverte de sources |
| HTML parsing | BeautifulSoup4 | Fallback parsing |
| PDF export | fpdf2 | Export lettres de motivation |
| Sync | gspread | Google Sheets API |
| CV parsing | markitdown | Extraction CV → Markdown |
| CLI | argparse (stdlib) | Interface utilisateur |
| Tests | unittest (stdlib) | Validation |

## Patterns architecturaux clés

### Injection de dépendances pour testabilité
```python
# Toutes les fonctions LLM acceptent un generate_fn injecté
def classify_page(content, *, generate_fn=ollama_client.generate):
    ...

# En test :
def fake_generate(prompt, **kw):
    return '{"page_type": "job_listing", "confidence": 0.9}'
classify_page(content, generate_fn=fake_generate)
```

### JSON-only LLM output
- Tous les prompts demandent UNIQUEMENT du JSON
- Fallback : extraction de JSON depuis des fences markdown
- Validation défensive : les valeurs inconnues sont normalisées en défauts sûrs

### Heuristiques + LLM en couches
- Les heuristiques déterministes tournent d'abord (rapides, explicables)
- Le LLM enrichit ensuite (contextualise, nuance, score de fit)
- Les décisions métier restent dans le code, jamais dans des prompts opaques

### Idempotence
- Les opérations upsert utilisent des clés de déduplication
- Les crawls fusionnent les résultats sans casse
- La sync est full-refresh ou incrémentale, jamais destructive
