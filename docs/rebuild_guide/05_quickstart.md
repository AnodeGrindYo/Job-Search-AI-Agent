# 05 — Guide de démarrage rapide

## Prérequis

| Composant | Version minimale | Installation |
|-----------|-----------------|-------------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Ollama | dernière | [ollama.com](https://ollama.com/download) |
| Git | 2.x | [git-scm.com](https://git-scm.com/) |

### Optionnel
| Composant | Usage |
|-----------|-------|
| Google API credentials | Pour la sync Google Sheets (Phase 8) |
| Chrome/Chromium | Requis par Crawl4AI pour certains sites |

---

## Étape 1 — Installer Ollama + modèle LLM

### Windows
```powershell
# Télécharger et installer depuis https://ollama.com/download
# Puis :
ollama pull qwen3:8b
```

### Linux / macOS
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen3:8b
```

### Vérification
```bash
ollama run qwen3:8b "Dis bonjour en JSON"
# Doit répondre quelque chose comme : {"greeting": "Bonjour"}
```

> **Modèle secondaire (optionnel, pour des analyses plus lourdes)** :
> ```bash
> ollama pull nemotron-cascade-2-30b-a3b
> ```

---

## Étape 2 — Créer le projet Python

```bash
# Créer le repo
mkdir mon-job-crawler
cd mon-job-crawler
git init

# Créer le virtualenv
python -m venv .venv

# Activer (Windows PowerShell)
.\.venv\Scripts\Activate.ps1
# OU si la politique d'exécution bloque :
.\.venv\Scripts\python.exe -m pip install --upgrade pip

# Activer (Linux/macOS)
source .venv/bin/activate
```

### Structure de base
```bash
mkdir -p src/app/{cli,crawl,db,llm,scoring,sources,sync,workers}
mkdir -p tests docs tracking user_data var
touch src/app/__init__.py
touch src/app/{cli,crawl,db,llm,scoring,sources,sync,workers}/__init__.py
```

### pyproject.toml minimal
```toml
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "mon-job-crawler"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "requests>=2.31.0",
    "beautifulsoup4>=4.12.0",
    "markitdown>=0.1.0",
    "duckduckgo-search>=4.0",
    "crawl4ai>=0.2.0",
    "fpdf2>=2.7.0",
]

[project.optional-dependencies]
sheets = ["gspread>=5.12.0"]

[project.scripts]
mon-job-crawler = "app.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
```

### Installation
```bash
pip install -e ".[sheets]"
```

---

## Étape 3 — Préparer le CV

Placer un CV au format PDF, DOCX ou texte dans `user_data/` :
```
user_data/
└── mon_cv.pdf
```

**Tester l'extraction** :
```python
from markitdown import MarkItDown

md = MarkItDown()
result = md.convert("user_data/mon_cv.pdf")
print(result.text_content[:1000])
```

Le markdown extrait doit contenir les sections clés : identité, compétences, expériences, formation.

> Voir [04_cv_integration.md](04_cv_integration.md) pour le guide complet.

---

## Étape 4 — Créer la base de données

### Écrire le schéma SQL

Créer `src/app/db/schema.sql` avec les tables essentielles (voir [01_architecture.md](01_architecture.md#schéma-de-base-de-données) pour le schéma complet) :

```sql
-- Tables minimales pour démarrer
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    domain TEXT,
    careers_url TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sources_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    root_url TEXT UNIQUE NOT NULL,
    source_type TEXT DEFAULT 'unknown',
    status TEXT DEFAULT 'active',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS job_openings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    source_id INTEGER REFERENCES sources_registry(id),
    raw_title TEXT NOT NULL,
    posting_url TEXT UNIQUE,
    location TEXT,
    remote_type TEXT,
    relevance_score REAL DEFAULT 0.0,
    first_seen_at TEXT DEFAULT (datetime('now'))
);
```

### Bootstrap
```python
# src/app/db/bootstrap.py
import sqlite3
from pathlib import Path

DB_PATH = Path("var/fastjobcrawler.db")
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

def bootstrap():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript(SCHEMA_PATH.read_text())
    conn.close()
    print(f"Database bootstrapped: {DB_PATH}")
```

```bash
python -c "from app.db.bootstrap import bootstrap; bootstrap()"
```

---

## Étape 5 — Tester le client LLM

```python
# src/app/llm/ollama_client.py
import json
import requests

def generate(
    prompt: str,
    *,
    model: str = "qwen3:8b",
    system: str | None = None,
    base_url: str = "http://localhost:11434",
    timeout: int = 300,
    temperature: float = 0.1,
) -> str:
    """Appelle Ollama et retourne la réponse texte."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    if system:
        payload["system"] = system

    resp = requests.post(
        f"{base_url}/api/generate",
        json=payload,
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()["response"]
```

**Test rapide** :
```python
from app.llm.ollama_client import generate
result = generate("Return a JSON object with key 'status' and value 'ok'.")
print(result)
# {"status": "ok"}
```

---

## Étape 6 — Premier crawl manuel

```python
# Test rapide avec une source connue
from crawl4ai import AsyncWebCrawler
import asyncio

async def test_crawl():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url="https://remoteok.com/remote-python-jobs")
        print(f"Contenu: {len(result.markdown)} caractères")
        print(result.markdown[:500])

asyncio.run(test_crawl())
```

---

## Étape 7 — Premier scoring

```python
from app.scoring.scorer import score_opening

# Offre pertinente
s1 = score_opening("Senior Python Developer", "Toulouse", "Machine learning team")
print(f"Score pertinent: {s1}")  # > 0.8

# Offre non pertinente
s2 = score_opening("Sales Manager", "New York", "B2B enterprise sales")
print(f"Score non pertinent: {s2}")  # < 0.3
```

---

## Checklist de vérification

Avant de passer à l'automatisation (autopilot), vérifier que chaque composant fonctionne :

- [ ] **Ollama** : `ollama run qwen3:8b "test"` répond
- [ ] **markitdown** : le CV est correctement extrait en Markdown
- [ ] **SQLite** : la DB est créée avec les bonnes tables
- [ ] **Client LLM** : `generate()` retourne une réponse JSON valide
- [ ] **Crawl4AI** : un crawl simple fonctionne via `AsyncWebCrawler`
- [ ] **Scoring** : les scores sont cohérents (pertinent > 0.7, non pertinent < 0.3)
- [ ] **Tests** : `python -m unittest discover tests` = 0 erreur

---

## Ordre de construction recommandé

```
Jour 1 : Étapes 1-4 (infra + DB + CV)
Jour 2 : Étape 5 (client LLM) + scorer + normalizer
Jour 3 : Étape 6 (crawler) + parser LLM générique
Jour 4 : Source discovery (seeds + active discovery)
Jour 5 : Intelligence entreprise + lettres de motivation
Jour 6 : Autopilot (worker loop)
Jour 7 : Sync Google Sheets (optionnel)
```

> Voir [02_roadmap.md](02_roadmap.md) pour le plan détaillé phase par phase.

---

## Ressources

| Ressource | Lien |
|-----------|------|
| Ollama docs | https://github.com/ollama/ollama |
| Crawl4AI docs | https://github.com/unclecode/crawl4ai |
| markitdown docs | https://github.com/microsoft/markitdown |
| duckduckgo-search | https://github.com/deedy5/duckduckgo_search |
| gspread docs | https://docs.gspread.org/ |
| fpdf2 docs | https://py-pdf.github.io/fpdf2/ |
| AGENTS.md (conventions) | Fourni séparément avec ce guide |
