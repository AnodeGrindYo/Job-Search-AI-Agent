# 02 — Roadmap d'implémentation

## Principe

Ce guide est découpé en **8 phases** progressives. Chaque phase produit un sous-système testable indépendamment. Les phases sont ordonnées pour qu'à chaque étape tu aies un système fonctionnel (même partiel).

> **Règle fondamentale** : construire chaque phase comme un module borné (un fichier, un domaine, un test). Ne jamais "tout faire d'un coup".

---

## Phase 0 — Fondations (1 session)

**Objectif** : Un squelette Python prêt à recevoir du code.

### Étapes
1. Créer le repo + `.gitignore` + `pyproject.toml`
2. Créer la structure de dossiers :
   ```
   src/app/
   ├── cli/                # Commandes CLI
   ├── crawl/              # Crawler + parsers
   ├── db/                 # Schéma + requêtes SQLite
   ├── llm/                # Client LLM + prompts
   ├── scoring/            # Scoring + normalisation
   ├── sources/            # Registre de sources
   ├── sync/               # Google Sheets
   └── workers/            # Pipeline autopilot
   tests/
   docs/
   tracking/
   ```
3. Configurer le point d'entrée CLI (`src/app/cli/__init__.py`)
4. Écrire un `dev.py` avec les commandes `install`, `test`, `validate`
5. Installer dans un virtualenv : `python dev.py install`

### Livrable
```bash
fastjobcrawler --help  # Affiche les commandes disponibles
python dev.py test     # 0 tests, 0 erreurs
```

---

## Phase 1 — Profil utilisateur via CV (1-2 sessions)

**Objectif** : Charger un CV (PDF, DOCX, texte) et le convertir en contexte Markdown exploitable par le LLM.

### Étapes
1. Installer `markitdown` dans les dépendances
2. Créer `src/app/llm/user_profile.py` :
   - `load_cv(path: Path) -> str` — charge via markitdown, retourne du Markdown
   - `build_user_context(cv_markdown: str) -> str` — formate le contexte utilisateur pour les prompts
3. Créer un dossier `user_data/` (dans `.gitignore`) pour les CV
4. Commande CLI : `fastjobcrawler profile load <chemin_cv>`
5. Tests unitaires avec un CV fixture en texte brut

### Livrable
```bash
fastjobcrawler profile load user_data/mon_cv.pdf
# → Affiche le markdown extrait
```

> Voir [04_cv_integration.md](04_cv_integration.md) pour le guide technique détaillé.

---

## Phase 2 — Base de données (1 session)

**Objectif** : Schéma SQLite avec toutes les tables nécessaires, bootstrap automatique.

### Étapes
1. Écrire `src/app/db/schema.sql` avec les tables :
   - `companies` — entreprises
   - `sources_registry` — sources d'offres
   - `source_candidates` — candidats de source (pas encore validés)
   - `job_openings` — offres d'emploi
   - `applications` — candidatures
   - `company_intelligence` — analyse d'entreprise
   - `execution_logs` — traces d'exécution
2. Écrire `src/app/db/bootstrap.py` — crée la DB si absente, applique le schéma
3. Écrire `src/app/db/persistence.py` — fonctions CRUD génériques (upsert, list, inspect)
4. Commande CLI : `fastjobcrawler db bootstrap`
5. Tests : bootstrap crée les tables, upsert ne duplique pas, list/inspect retournent les bonnes données

### Livrable
```bash
fastjobcrawler db bootstrap
# → Crée var/fastjobcrawler.db avec toutes les tables
```

### Schéma minimal recommandé
```sql
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    domain TEXT,
    careers_url TEXT,
    fit_score REAL DEFAULT 0.0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sources_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    root_url TEXT UNIQUE NOT NULL,
    source_type TEXT DEFAULT 'unknown',
    geography TEXT,
    status TEXT DEFAULT 'active',
    yield_score REAL DEFAULT 0.0,
    last_crawled_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS job_openings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    source_id INTEGER REFERENCES sources_registry(id),
    raw_title TEXT NOT NULL,
    normalized_title TEXT,
    posting_url TEXT UNIQUE,
    location TEXT,
    remote_type TEXT,
    contract_type TEXT,
    seniority TEXT,
    relevance_score REAL DEFAULT 0.0,
    first_seen_at TEXT DEFAULT (datetime('now')),
    last_seen_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    opening_id INTEGER REFERENCES job_openings(id),
    status TEXT DEFAULT 'draft',
    applied_at TEXT,
    cv_version TEXT,
    cover_letter TEXT,
    email_body TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
```

---

## Phase 3 — Client LLM + Scoring (1-2 sessions)

**Objectif** : Pouvoir interroger un LLM local et scorer les offres.

### Étapes
1. Écrire `src/app/llm/ollama_client.py` :
   - `generate(prompt, *, model, system, temperature, timeout) -> str`
   - Appel HTTP vers `http://localhost:11434/api/generate`
   - Gestion timeout + erreurs réseau
2. Écrire `src/app/scoring/scorer.py` :
   - `score_opening(title, location, description) -> float`
   - Patterns positifs titre : `python`, `data`, `ml`, `backend`, `developer`...
   - Patterns positifs location : `toulouse`, `remote`, `télétravail`
   - Patterns négatifs : `stage`, `internship`, `sales`, `marketing`...
   - Pondérations : titre 0.35, location 0.20, no-rejection bonus 0.45
3. Écrire `src/app/scoring/normalizer.py` :
   - `normalize_title()` — nettoie les titres d'offre
   - `infer_seniority()` — junior/mid/senior/lead/staff
   - `normalize_location()`, `infer_remote_type()`
4. Tests : scorer retourne des scores cohérents, normalizer produit des données propres

### Livrable
```python
from app.llm.ollama_client import generate
from app.scoring.scorer import score_opening

# LLM fonctionne
result = generate("Dis bonjour en JSON", temperature=0.1)

# Scoring fonctionne
score = score_opening("Senior Python Developer", "Toulouse", "Machine learning")
assert score > 0.8
```

---

## Phase 4 — Crawler + Parsers (2-3 sessions)

**Objectif** : Crawler les sources et extraire les offres.

### Étapes
1. Écrire `src/app/crawl/crawl4ai_execute.py` :
   - `crawl_url(url, *, timeout) -> CrawlResult`
   - Wrapper autour de Crawl4AI
2. Écrire le parser LLM générique (`src/app/crawl/llm_job_extractor.py`) :
   - Étape 1 : classifier la page (listing, single_job, careers_hub, irrelevant)
   - Étape 2 : extraire les offres selon le type détecté
   - Voir les prompts dans [03_prompts.md](03_prompts.md)
3. Écrire 1-2 parsers site-spécifiques pour des sites que tu cibles
4. Écrire `src/app/crawl/crawl_runner.py` — orchestre crawl + parsing + persistence
5. Commande CLI : `fastjobcrawler crawl run`
6. Tests avec des fixtures HTML

### Livrable
```bash
# Insérer une source manuellement dans la DB
fastjobcrawler sources upsert --name "RemoteOK" --url "https://remoteok.com/remote-python-jobs"

# Crawler cette source
fastjobcrawler crawl run
# → Offres insérées dans job_openings
```

---

## Phase 5 — Source Discovery (2-3 sessions)

**Objectif** : Le système trouve lui-même de nouvelles sources d'offres.

### Étapes
1. Écrire les sources seed (`src/app/sources/discovery.py`) :
   - Liste curatée de sites connus (RemoteOK, WeWorkRemotely, LinkedIn, etc.)
2. Écrire le générateur de requêtes LLM (`src/app/sources/query_generator.py`) :
   - Le LLM génère des requêtes de recherche ciblées géographie + métier
3. Écrire le classificateur LLM (`src/app/sources/llm_classifier.py`) :
   - Classifie chaque URL trouvée : type de site, pertinence, confiance
4. Écrire le pipeline actif (`src/app/sources/active_discovery.py`) :
   - Requête LLM → recherche DuckDuckGo → classification → persistence
5. Écrire le système de promotion (`src/app/sources/expand_registry.py`) :
   - Candidats haute confiance → sources_registry actives
6. Commandes CLI : `sources discover`, `sources list`, `sources expand`
7. Tests de chaque étape isolément

### Livrable
```bash
fastjobcrawler sources discover --max-queries 5
# → Trouve de nouvelles sources, les stocke dans source_candidates

fastjobcrawler sources expand
# → Promeut les meilleures dans sources_registry
```

---

## Phase 6 — Intelligence entreprise + Lettres de motivation (2-3 sessions)

**Objectif** : Analyser les entreprises et générer du contenu personnalisé.

### Étapes
1. Écrire le collecteur de signaux (`src/app/llm/company_evidence.py`) :
   - ~60 patterns regex : signaux AI, remote, géographie, recrutement
2. Écrire l'analyste LLM (`src/app/llm/company_analyst.py`) :
   - Prompt structuré → JSON avec résumé, stack, culture, fit_score, positionnement
3. Écrire le rédacteur (`src/app/llm/motivation_writer.py`) :
   - Prend le contexte CV (Phase 1) + contexte entreprise + contexte poste
   - Génère lettre de motivation + email en FR et EN
   - Voir les prompts dans [03_prompts.md](03_prompts.md)
4. Commandes CLI : `companies analyze`, `applications generate-letter`
5. Tests avec des données d'entreprise fixture

### Livrable
```bash
fastjobcrawler companies analyze --name "TechCorp"
# → Affiche l'analyse LLM : résumé, stack, fit_score, positionnement

fastjobcrawler applications generate-letter --company "TechCorp"
# → Génère une lettre de motivation personnalisée
```

---

## Phase 7 — Autopilot (1-2 sessions)

**Objectif** : Orchestrer les 9 étapes en un pipeline automatique.

### Étapes
1. Écrire `src/app/workers/continuous.py` :
   - `run_cycle(config)` — exécute les 9 étapes séquentiellement
   - `WorkerConfig` — budgets par étape (max sources, max crawls, etc.)
   - Fichiers de contrôle : `worker.lock` (exclusion mutuelle), `worker.stop` (arrêt propre)
2. Commande CLI : `fastjobcrawler autopilot --once` ou `--loop`
3. Logging structuré de chaque étape dans `workflow_runs` et `workflow_run_steps`
4. Tests : un cycle complet avec des mocks sur le crawler et le LLM

### Livrable
```bash
# Un cycle complet
fastjobcrawler autopilot --once --verbose
# → Exécute les 9 étapes, affiche la progression

# Mode continu (arrêt avec worker.stop)
fastjobcrawler autopilot --loop --sleep 300
```

---

## Phase 8 — Sync Google Sheets (1 session)

**Objectif** : Exporter les données vers Google Sheets pour un dashboard.

### Étapes
1. Configurer les credentials Google API (`gspread` + service account ou OAuth)
2. Écrire `src/app/sync/sheets_sync.py` :
   - Sync des offres, entreprises, candidatures vers des onglets séparés
   - Full-refresh ou incrémental
   - Idempotent (ne casse rien si relancé)
3. Commande CLI : `fastjobcrawler sync sheets`
4. Tests avec un mock de l'API Google

### Livrable
```bash
fastjobcrawler sync sheets
# → Données exportées vers le Google Sheet configuré
```

---

## Résumé des dépendances entre phases

```
Phase 0 (fondations)
    │
    ├── Phase 1 (profil CV)         ── prérequis Phase 6
    ├── Phase 2 (base de données)   ── prérequis tout le reste
    └── Phase 3 (LLM + scoring)     ── prérequis Phase 4, 5, 6
            │
            ├── Phase 4 (crawler)   ── prérequis Phase 7
            ├── Phase 5 (discovery) ── prérequis Phase 7
            └── Phase 6 (intel + lettres)
                    │
                    └── Phase 7 (autopilot) ── prérequis Phase 8
                            │
                            └── Phase 8 (sync)
```

## Estimation de complexité

| Phase | Effort relatif | Modules | Tests attendus |
|-------|---------------|---------|----------------|
| 0 — Fondations | ★ | 3-4 | ~5 |
| 1 — Profil CV | ★ | 2 | ~10 |
| 2 — Database | ★★ | 3-4 | ~30 |
| 3 — LLM + Scoring | ★★ | 3-4 | ~40 |
| 4 — Crawler | ★★★ | 5-6 | ~50 |
| 5 — Source Discovery | ★★★ | 5-6 | ~60 |
| 6 — Intel + Lettres | ★★★ | 4-5 | ~40 |
| 7 — Autopilot | ★★ | 2-3 | ~30 |
| 8 — Sync | ★ | 2-3 | ~15 |
