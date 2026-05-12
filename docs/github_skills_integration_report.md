# Rapport d'intégration — GitHub Skills Extractor dans FastJobCrawler

> Document de travail préparé à partir de l'analyse de trois projets existants :
> - `A JOB CRAWLER` (`crawler/github_skills/` — version intégrée dans FastAPI)
> - `Github-User-Skills-Extractor-For-All-Repos` (outil CLI autonome, version la plus propre)
> - `A JOB Crawford` (fragment UI — `skills_graph.html`)
>
> Objectif : définir comment intégrer l'extraction de compétences GitHub dans
> FastJobCrawler, avec token utilisateur, analyse exhaustive de tous les repos,
> graphe de compétences, résumés de projets, et classement des projets par
> compétence.

---

## 1. Ce qui existe dans les anciens projets

### 1.1 `Github-User-Skills-Extractor-For-All-Repos`

Outil CLI Python autonome, propre et bien testé. Architecture en 5 modules :

| Fichier | Rôle |
|---|---|
| `cli.py` | Point d'entrée : charge `.env`, parse `--username`/`--token`, instancie `PortfolioMiner` |
| `miner.py` | `PortfolioMiner.run()` — liste les repos, analyse chacun, agrège, écrit `cv_skills.md` + `skills.json` |
| `analyzer.py` | `RepoAnalyzer.analyze()` — analyse d'un seul repo via 8 canaux en parallèle (`asyncio.gather`) |
| `evidence.py` | `Evidence` dataclass + `SkillIndex` — accumulation, déduplification, plafonnement, agrégation |
| `github_http.py` | Client HTTP minimaliste (`urllib`) — auth Basic, liste repos, arbre de fichiers, contenu fichiers, langages |
| `rules.py` | `SkillRules` — taxonomie (~400 compétences, 8 catégories), mappings `PY_DEP→skill`, `JS_DEP→skill`, `FILE_HINTS→skill` |
| `utils.py` | `compile_repo_patterns_from_env()` — patterns d'exclusion depuis variable d'env |

**8 canaux d'extraction** (tous asynchrones, lancés en parallèle) :

| Canal | Source | Ce qu'il extrait |
|---|---|---|
| `_canal_languages` | API GitHub `/languages` | Langages (pondérés par octets) |
| `_canal_file_hints` | Arbre de fichiers (1 requête) | Docker, K8s, Terraform, CI/CD, frameworks via regex |
| `_canal_py_deps` | `requirements.txt`, `pyproject.toml` | ~100 packages Python → compétences nommées |
| `_canal_js_deps` | `package.json` | ~50 packages JS/TS → compétences nommées |
| `_canal_topics` | Topics du repo (sans coût API) | Topics GitHub → compétences directes |
| `_canal_name_desc` | Nom + description du repo | Mots-clés dans le titre/description |
| `_canal_notebooks` | Fichiers `.ipynb` | Imports Python dans les notebooks Jupyter |
| `_canal_readme` | Fichier README | Analyse du contenu textuel |

**Scoring** par compétence :
- Poids de base par canal (0.3 à 2.0 selon la force de la preuve)
- Multiplicateur de récence : ×1.5 si <30j, ×1.3 si <180j, ×1.1 si <365j
- Multiplicateur de popularité : `1.0 + min(0.5, log10(1 + stars + 0.5×forks) / 4)`
- Plafond par compétence par repo : 5.0 pts (2.0 pour Jupyter)
- Déduplication stricte : `(skill, repo, why)` — la même preuve ne compte qu'une fois

**Sorties actuelles** (fichiers sur disque) :
- `cv_skills.md` : résumé par catégorie + détail complet des preuves
- `skills.json` : liste JSON de `{skill, score, repo_count, evidence[]}`

### 1.2 `A JOB CRAWLER` — version intégrée

Même logique que ci-dessus, mais intégrée dans une application FastAPI avec :
- Endpoint `GET /api/profile/skills` qui renvoie les skills JSON
- Page `GET /profile/skills` avec `skills_graph.html`
- Score de matching emploi utilisant les compétences GitHub (40% du score total)
- Pondération niveau de confiance : 1.0× pour "confirmed", 0.7× pour "detected", 0.4× pour "weak"
- Client GitHub via classe `GitHubHTTP` avec fallback `public → private` sur 401/403

### 1.3 `A JOB Crawford`

Fragment UI uniquement : `skills_graph.html` — visualisation interactive de compétences avec preuves par repo.

---

## 2. État actuel de FastJobCrawler

### Ce qui existe déjà

| Élément | Localisation | Pertinence |
|---|---|---|
| `user_profile` (table) | `src/app/db/schema.sql:355` | `skills_required`, `skills_nice_to_have`, `portfolio_url` — pas de skills GitHub |
| `cv_profile` (table) | `src/app/db/schema.sql:380` | `core_skills` (liste strings) — pas de skills GitHub |
| `UserProfileRecord` | `src/app/qualification/profile.py` | Persistance profil utilisateur |
| `CVProfileRecord` | `src/app/cv_profile.py` | Persistance profil CV |
| `GET/PUT /api/v1/profile` | `src/app/server/routes/profile.py` | API profil, pas de route GitHub |
| `letter_engine.py` | `src/app/applier/letter_engine.py` | Lit `skills_required` et `core_skills` pour le prompt LLM |
| `scorer.py` | `src/app/scoring/scorer.py` | Scoring déterministe titre/localisation — pas de matching compétences |
| `_KNOWN_ATS_TERMS` | `src/app/cv_generation.py` | Liste fixe de termes ATS hardcodés |

### Ce qui manque

- Aucun client GitHub API
- Aucun extracteur de compétences depuis les repos
- Aucune table `github_skills` ni `github_repos`
- Aucun endpoint `/api/v1/github/*`
- Aucune page UI pour le graphe de compétences
- Aucune saisie du token GitHub par l'utilisateur
- Aucune utilisation des projets GitHub dans les lettres de motivation
- Scoring basé uniquement sur le titre/lieu, pas sur les compétences

---

## 3. Architecture d'intégration recommandée

### Couches à créer ou modifier

```
┌─────────────────────────────────────────────────────────────────┐
│  Interface : jeu Godot (phase 10) + CLI fastjobcrawler           │
│  CLI  → github-skills extract/show/sync-profile                 │
│  Jeu  → données exposées via API REST locale                    │
└───────────────────────┬─────────────────────────────────────────┘
                        │ API REST
┌───────────────────────▼─────────────────────────────────────────┐
│  API FastAPI                                                      │
│  POST /api/v1/github/extract     → déclenche l'analyse           │
│  GET  /api/v1/github/skills      → liste compétences extraites   │
│  GET  /api/v1/github/repos       → résumés repos                 │
│  POST /api/v1/github/sync-to-profile → copie vers cv_profile     │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│  Module Python : src/app/github_skills/                          │
│  ├── github_http.py   (client HTTP GitHub, auth token)           │
│  ├── analyzer.py      (RepoAnalyzer — 8 canaux async)            │
│  ├── evidence.py      (Evidence dataclass + SkillIndex)           │
│  ├── miner.py         (PortfolioMiner — orchestration)           │
│  ├── rules.py         (SkillRules — taxonomie, mappings)         │
│  └── persistence.py   (sauvegarde SQLite + lecture)              │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│  Base de données SQLite                                           │
│  github_skills (skill, score, repo_count, evidence_json, at)    │
│  github_repos  (name, description, stars, forks, langs, topics) │
│  user_profile  → ajout github_username, github_token_enc        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Plan détaillé par composant

### 4.1 Stockage du token GitHub

**Problème** : le token GitHub est sensible. Il ne doit pas être stocké en clair.

**Solution recommandée** :
- Ajouter `github_username TEXT` et `github_token_enc TEXT` à `user_profile`
- `github_token_enc` : chiffrement symétrique AES/Fernet côté serveur (clé dans `.env`)
- Exposer `github_username` dans `GET /api/v1/profile` mais **jamais** le token
- Endpoint dédié `PUT /api/v1/github/token` (token saisi uniquement, non retourné)

**Alternativement (plus simple pour un outil local-first)** :
- Stocker le token en clair dans `user_profile.github_token` avec un warning UI
- Acceptable pour un outil local non exposé sur internet (démon local uniquement)

### 4.2 Nouveau module `src/app/github_skills/`

**À porter depuis `Github-User-Skills-Extractor-For-All-Repos` avec les adaptations suivantes :**

#### `github_http.py` (portage quasi direct)
- Reprendre la classe `GitHubHTTP` telle quelle
- Adapter : injecter le token et username depuis `user_profile` au lieu de `.env`
- Garder le fallback `/user/repos` → `/users/{username}/repos` sur 401/403
- Ajouter gestion rate-limit (header `X-RateLimit-Remaining`, attente si 0)

#### `evidence.py` (portage direct — pas de modification)
- Reprendre `Evidence` dataclass et `SkillIndex` tels quels
- Aucune dépendance externe

#### `rules.py` (portage direct — enrichissement possible)
- Reprendre `SkillRules` tel quel
- Optionnel : enrichir avec les compétences typiques des offres ESN françaises

#### `analyzer.py` (portage quasi direct)
- Reprendre `RepoAnalyzer` tel quel
- Adapter : passer le client `GithubHTTP` en paramètre (déjà le cas dans la version standalone)
- Ajouter `_canal_repo_summary()` : description courte du projet générée par LLM local (Ollama) via le `ModelClient` existant dans FastJobCrawler (optionnel, peut être désactivé)

#### `miner.py` (adapter les sorties)
- Reprendre `PortfolioMiner.run()` mais ne plus écrire sur disque
- Retourner les données structurées
- La persistence est déléguée à `persistence.py`

#### `persistence.py` (nouveau — adapté à FastJobCrawler)
```python
# Tables : github_skills et github_repos
# Fonctions : upsert_github_skills(conn, skills), get_github_skills(conn)
#             upsert_github_repos(conn, repos), get_github_repos(conn)
#             get_github_extraction_status(conn) -> {last_run, skill_count, repo_count}
```

### 4.3 Schéma SQLite — nouvelles tables

```sql
-- Compétences extraites depuis GitHub
CREATE TABLE IF NOT EXISTS github_skills (
    id INTEGER PRIMARY KEY,
    skill TEXT NOT NULL UNIQUE,
    score REAL NOT NULL,
    repo_count INTEGER NOT NULL DEFAULT 0,
    evidence_json TEXT,          -- JSON array of {repo, weight, why} objects
    category TEXT,               -- From SkillRules.CATEGORIES
    extracted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Résumé des repos analysés
CREATE TABLE IF NOT EXISTS github_repos (
    id INTEGER PRIMARY KEY,
    repo_name TEXT NOT NULL UNIQUE,
    full_name TEXT,              -- owner/repo
    description TEXT,
    stars INTEGER DEFAULT 0,
    forks INTEGER DEFAULT 0,
    languages_json TEXT,         -- {lang: bytes_count}
    topics_json TEXT,            -- ["topic1", "topic2"]
    skills_json TEXT,            -- skills extracted from this repo specifically
    summary TEXT,                -- LLM-generated summary (optional)
    last_pushed_at TEXT,
    is_fork INTEGER DEFAULT 0,
    analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Extension de user_profile (migration)
ALTER TABLE user_profile ADD COLUMN github_username TEXT;
ALTER TABLE user_profile ADD COLUMN github_token TEXT;
-- NOTE: pour un outil local-first, le token en clair est acceptable
-- Pour une version multi-utilisateur, remplacer par github_token_enc TEXT
```

### 4.4 CLI — nouvelle commande

```
fastjobcrawler github-skills extract [--username NAME] [--token ghp_xxx]
fastjobcrawler github-skills show
fastjobcrawler github-skills sync-profile
```

**Implémentation** :
- Fichier : `src/app/cli/github_skills_cmd.py`
- `extract` : lit username/token depuis profil si non fournis, lance `PortfolioMiner`, sauvegarde en DB
- `show` : affiche un tableau des top compétences avec scores
- `sync-profile` : copie les top N compétences vers `cv_profile.core_skills` et les repos significatifs vers `cv_profile.projects`

### 4.5 API — nouvelles routes

Fichier : `src/app/server/routes/github_skills.py`

```
POST /api/v1/github/extract
  Body: {username?: str, token?: str}  -- si absents, lit depuis user_profile
  → déclenche l'extraction (peut être long : ~30-60s pour 50 repos)
  → retourne {status: "started", job_id: ...} ou résultat direct si sync
  
GET /api/v1/github/skills
  Query: category?, limit?
  → retourne [{skill, score, repo_count, evidence, category}]
  
GET /api/v1/github/repos
  Query: limit?, sort_by?
  → retourne [{repo_name, description, stars, forks, languages, topics, skills, summary}]
  
GET /api/v1/github/status
  → retourne {last_extracted_at, skill_count, repo_count, top_skills[]}
  
POST /api/v1/github/sync-profile
  Body: {skills_limit?: int, projects_limit?: int}
  → copie top skills → cv_profile.core_skills
  → copie top repos  → cv_profile.projects
  → retourne le cv_profile mis à jour
  
PUT /api/v1/github/token
  Body: {github_username: str, github_token: str}
  → sauvegarde credentials (remplace route profile pour ce champ sensible)
```

**Note sur l'asynchronisme** : l'extraction peut durer 30 à 120 secondes pour un portfolio de 50+ repos (limite de rate de l'API GitHub). Deux approches :
1. **Simple** : endpoint synchrone avec timeout 120s (acceptable pour outil local)
2. **Robuste** : background task FastAPI (`BackgroundTasks`) avec endpoint de poll `/status`

Pour FastJobCrawler (outil local-first), l'approche synchrone est préférable pour commencer.

### 4.6 Intégration dans le scoring

**Situation actuelle** : `scorer.py` fait du matching titre/localisation uniquement.

**Apport des skills GitHub** : comparer les compétences extraites du portfolio avec le contenu de l'annonce.

**Comment intégrer** :
```python
# Dans src/app/scoring/scorer.py
# Nouvelle fonction (appelée si github_skills disponibles) :

def _skill_overlap_score(
    github_skills: list[str],   # depuis get_github_skills(conn)
    posting_text: str,          # description_text du job opening
) -> tuple[float, list[str]]:
    """Calcule le taux de recouvrement entre skills GitHub et l'annonce."""
    posting_lower = posting_text.lower()
    matched = [s for s in github_skills if s.lower() in posting_lower]
    if not github_skills:
        return 0.0, []
    ratio = len(matched) / min(len(github_skills), 10)  # cap à 10 skills
    return min(1.0, ratio), matched
```

- Ajouter comme signal optionnel (si skills disponibles) : +0.15 sur le score total
- Inclure les matched_skills dans `relevance_reasons` de l'opening
- Modifier `qualify_openings()` pour lire les skills si disponibles

### 4.7 Intégration dans `letter_engine.py`

**Situation actuelle** : le moteur lit `skills_required` et `core_skills` pour le prompt.

**Apport** : auto-référencer les projets GitHub les plus pertinents dans la lettre.

**Comment intégrer** :
```python
# Dans src/app/applier/letter_engine.py
# Enrichir _build_profile_text() :

github_repos = get_github_repos(connection)  # top 3 repos
if github_repos:
    parts.append("Projets GitHub représentatifs :")
    for repo in github_repos[:3]:
        skills_str = ", ".join(repo.get("skills", [])[:5])
        parts.append(f"  - {repo['repo_name']}: {repo['description'] or ''} [{skills_str}]")
```

- Ne pas forcer le LLM à mentionner tous les projets — juste les mettre dans le contexte
- Le LLM choisira les plus pertinents pour l'annonce ciblée

### 4.8 Intégration dans `cv_generation.py`

**Situation actuelle** : `_KNOWN_ATS_TERMS` est une liste fixe hardcodée (~25 termes).

**Apport** : enrichir dynamiquement les termes ATS avec les compétences GitHub de l'utilisateur.

**Comment intégrer** :
```python
# Dans src/app/cv_generation.py
# Modifier extract_ats_keywords() pour inclure github skills :

def extract_ats_keywords(
    opening: JobOpeningRecord,
    *,
    limit: int = 12,
    github_skills: list[str] | None = None,  # nouveau paramètre
) -> list[str]:
    text = _opening_text(opening).lower()
    terms = [term for term in _KNOWN_ATS_TERMS if term in text]
    if github_skills:
        # Ajouter les skills GitHub qui apparaissent dans l'annonce
        github_matches = [s.lower() for s in github_skills if s.lower() in text]
        terms = _unique([*github_matches, *terms])
    # ...reste identique
```

---

## 5. Ce qu'il faut réécrire vs réutiliser

| Composant | Action | Raison |
|---|---|---|
| `evidence.py` | **Porter tel quel** | 0 dépendances externes, logique pure |
| `rules.py` | **Porter tel quel** | Table de mapping pure, complète et testée |
| `github_http.py` | **Porter avec adaptation mineure** | Remplacer lecture `.env` par paramètres injectés |
| `analyzer.py` | **Porter avec adaptation mineure** | Rendre `GithubHTTP` injectable, ajouter canal optionnel LLM |
| `miner.py` | **Porter avec adaptation** | Remplacer écriture sur disque par retour de données structurées |
| `cli.py` | **Réécrire** | S'intégrer dans le CLI `fastjobcrawler` existant |
| `persistence.py` | **Créer** | N'existe pas dans le standalone — nouveau module pour SQLite |
| Route API | **Créer** | N'existe pas dans FastJobCrawler |
| Scoring integration | **Modifier** | Ajouter signal optionnel dans `scorer.py` |
| Letter engine | **Modifier** | Ajouter context repos dans `_build_profile_text()` |
| CV generation | **Modifier** | Enrichir `extract_ats_keywords()` |

---

## 6. Dépendances à ajouter

Le module standalone n'utilise que `urllib` (stdlib) et `python-dotenv`. Dans FastJobCrawler :

```
# Aucune dépendance externe nouvelle requise pour le core
# Le code utilise uniquement :
# - urllib (stdlib) — client HTTP GitHub
# - asyncio (stdlib) — parallélisation des canaux
# - base64, json, re (stdlib) — parsing des réponses GitHub
# - sqlite3 (stdlib) — déjà utilisé dans FastJobCrawler
```

Si on ajoute la génération de résumé LLM par repo : utiliser le `ModelClient` / `OllamaClient` déjà présent dans FastJobCrawler — pas de nouvelle dépendance.

---

## 7. Tracking — items à créer

Cette intégration représente un travail conséquent. Il doit être découpé en items trackés :

| ID suggéré | Titre | Scope |
|---|---|---|
| `EVO-0066` | GitHub skills — DB schema + persistence | Tables, migration, `persistence.py` |
| `EVO-0067` | GitHub skills — module extraction | Port de `github_http`, `analyzer`, `miner`, `evidence`, `rules` |
| `EVO-0068` | GitHub skills — API routes | `/api/v1/github/*` |
| `EVO-0069` | GitHub skills — CLI commands | `github-skills extract/show/sync-profile` |
| `EVO-0070` | GitHub skills — scoring integration | Signal optionnel dans `scorer.py` et `qualify_openings()` |
| `EVO-0071` | GitHub skills — letter engine integration | Context repos dans `letter_engine.py` |
| `EVO-0072` | GitHub skills — LLM repo summaries | Canal optionnel Ollama dans `analyzer.py` |

**Item initial recommandé pour démarrer** : `EVO-0066` (schéma + persistence) — le plus petit, le plus fondateur, débloque tous les autres.

---

## 8. Ordre d'implémentation recommandé

```
EVO-0066 → EVO-0067 → EVO-0068 → EVO-0069
                          ↓
              EVO-0070 (scoring, optionnel)
              EVO-0071 (lettre, optionnel)
              EVO-0072 (LLM summaries, optionnel)
```

Chemin critique minimal pour une démo fonctionnelle :
1. **EVO-0066** : tables SQLite
2. **EVO-0067** : extraction Python en mémoire
3. **EVO-0068** : endpoint `POST /api/v1/github/extract` + `GET /api/v1/github/skills`
4. **EVO-0069** : commande CLI `github-skills show`

Les intégrations scoring/lettre/LLM (EVO-0070/0071/0072) peuvent venir après sans bloquer la valeur principale. Pas d'UI React — l'interface sera le jeu Godot.

---

## 9. Sécurité

- Le token GitHub ne doit **jamais** apparaître dans les logs, les réponses API, ou les snapshots
- `PUT /api/v1/github/token` : écriture seule, aucun endpoint de lecture du token brut
- Pour un outil purement local (localhost uniquement) : stockage en clair acceptable mais à documenter explicitement
- Pour une version partagée ou exposée sur réseau : chiffrement Fernet recommandé (la clé dans `.env`)
- Rate limiting côté client : respecter les headers `X-RateLimit-Remaining` de l'API GitHub
- Ne pas crawler les repos privés sans confirmation explicite de l'utilisateur

---

## 10. Résumé — valeur ajoutée pour FastJobCrawler

| Avant intégration | Après intégration |
|---|---|
| Skills = liste manuelle dans le profil | Skills = extraites automatiquement depuis tous les repos GitHub |
| Scoring basé titre/localisation uniquement | Scoring enrichi : matching compétences démontrées vs offre |
| Lettres sans référence aux projets | Lettres avec contexte des projets GitHub les plus pertinents |
| CV avec compétences saisies à la main | CV avec compétences auto-découvertes + preuves objectives |
| Profil statique | Profil vivant : "resync depuis GitHub" en 1 clic |
| Aucune preuve de compétences | Graphe de compétences avec preuves par repo |

Cette fonctionnalité est un **différenciateur fort** pour l'incubateur : elle transforme FastJobCrawler d'un outil de recherche d'offres en un **agent de valorisation automatique du profil technique**, unique dans le paysage des job search tools.
