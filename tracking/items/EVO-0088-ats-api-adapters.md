# EVO-0088 - Adaptateurs API ATS natifs : Greenhouse, Lever, Ashby

## Metadata
- Status: DONE
- Phase: 16
- Branch: feature/evo-0088-ats-api-adapters
- Depends on: EVO-0087
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

La grande majorité des offres tech mondiales transitent par trois plateformes ATS : Greenhouse, Lever, et Ashby. Ces trois plateformes exposent des **API JSON publiques sans authentification** qui retournent l'intégralité des offres d'une entreprise en une seule requête structurée. Un adaptateur JSON est fondamentalement plus fiable et plus dense qu'un parseur HTML qui fragile face aux changements de DOM.

**ROI maximal :** Une fois les adaptateurs en place, toute entreprise détectée comme utilisant Greenhouse/Lever/Ashby lors de la promotion de candidats peut être directement crawlée via l'API — sans besoin d'un parseur HTML dédié par entreprise.

**Endpoints publics (pas d'auth requise) :**
- Greenhouse : `https://boards.greenhouse.io/{slug}/jobs?content=true` → JSON `{jobs: [{title, location, absolute_url, content, ...}]}`
- Lever : `https://api.lever.co/v0/postings/{slug}?mode=json` → JSON `[{text, categories: {location, team}, hostedUrl, ...}]`
- Ashby : `https://jobs.ashbyhq.com/api/non-user-facing/listing/board/{slug}` → JSON `{jobPostings: [{title, location, jobUrl, ...}]}`

**Détection du slug :** Le slug s'extrait depuis l'URL de carrières de l'entreprise (ex. `https://boards.greenhouse.io/stripe` → slug = `stripe`).

**Volume potentiel :** Des milliers d'entreprises tech utilisent ces ATS. Un slug détecté = accès direct à toutes leurs offres sans scraping HTML.

## Scope

### Inspection obligatoire
- Lire `src/app/parsers/registry.py` : interface commune des parseurs (signature `parse_X(html: str) -> list[dict]`). Adapter si l'API JSON ne retourne pas du HTML.
- Lire `src/app/parsers/generic_ats_parser.py` : comprendre l'interface et ce que le parseur retourne.
- Lire `src/app/sources/promotion_quality.py` (ou équivalent) : comment le `parser_name` est assigné lors de la promotion.
- Lire `src/app/crawlers/run_sources.py` : comment le parseur est sélectionné et comment la réponse HTTP est passée.
- Vérifier si `run_sources.py` passe le contenu brut HTTP (text/json) ou un HTML parsé.

### Interface des adaptateurs API
Les adaptateurs ATS différent des parseurs HTML : ils reçoivent du JSON (ou une URL à appeler). Deux options :
- **Option A** : adapter l'interface pour que le parseur reçoive le contenu brut HTTP (JSON string) plutôt qu'un HTML string → préférable pour l'extensibilité.
- **Option B** : l'adaptateur fetchs lui-même l'API JSON via une URL construite depuis l'URL source. C'est une exception au principe "pas de réseau dans le parseur" — à évaluer pendant l'inspection.

L'inspection de `run_sources.py` déterminera quelle option est la moins invasive.

### Adaptateurs à implémenter
**1. Greenhouse** (`src/app/parsers/greenhouse_api_parser.py`)
- Reçoit le JSON brut de `boards.greenhouse.io/{slug}/jobs?content=true`.
- Extrait : `title`, `location.name`, `absolute_url`, snippet depuis `content` (premiers 300 chars sans HTML).
- Gestion des slugs : URL source `boards.greenhouse.io/{slug}` → slug extrait par regex.

**2. Lever** (`src/app/parsers/lever_api_parser.py`)
- Reçoit le JSON brut de `api.lever.co/v0/postings/{slug}?mode=json`.
- Extrait : `text` (titre), `categories.location`, `categories.team`, `hostedUrl`.
- Slugs : URL source `jobs.lever.co/{slug}` ou `lever.co/{slug}` → slug extrait.

**3. Ashby** (`src/app/parsers/ashby_api_parser.py`)
- Reçoit le JSON brut de l'API Ashby.
- Extrait : `title`, `location`, `jobUrl`, team/department si disponible.
- Slugs : URL source `jobs.ashbyhq.com/{slug}` → slug extrait.

### Auto-détection ATS lors de la promotion
- Dans `src/app/sources/promotion_quality.py` (ou l'équivalent), enrichir le mapping `domain_pattern → parser_name` :
  - `boards.greenhouse.io` → `"greenhouse_api"`
  - `jobs.lever.co`, `lever.co` → `"lever_api"`
  - `jobs.ashbyhq.com` → `"ashby_api"`
- Lors de la promotion d'un candidat dont l'URL matche ces patterns, construire l'URL API correspondante et l'utiliser comme `root_url` de la source.

### Enregistrement dans le registry
- Enregistrer `"greenhouse_api"`, `"lever_api"`, `"ashby_api"` dans `registry.py`.

### Tests
- `tests/test_greenhouse_api_parser.py` : fixture JSON Greenhouse → extraction titre/location/url.
- `tests/test_lever_api_parser.py` : fixture JSON Lever → extraction.
- `tests/test_ashby_api_parser.py` : fixture JSON Ashby → extraction.
- Tests d'auto-détection : URL `boards.greenhouse.io/stripe` → `parser_name="greenhouse_api"` assigné.
- Tous offline (JSON inline en fixture, pas d'appel réseau réel).

### Hors scope
- Crawl4AI/Playwright.
- Parseurs HTML (EVO-0087).
- Rotation des sources (EVO-0089).
- ATS nécessitant une authentification (Workday, SAP SuccessFactors, etc.).

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0088 - Adaptateurs API ATS natifs : Greenhouse, Lever, Ashby
BRANCHE AUTORISEE : feature/evo-0088-ats-api-adapters

OBJECTIF : Implémenter 3 adaptateurs JSON pour les ATS Greenhouse, Lever et Ashby. Ces API publiques ne nécessitent pas d'authentification. Ajouter la détection automatique du type ATS lors de la promotion de candidats.

INSPECTION OBLIGATOIRE :
- Lire src/app/parsers/registry.py : interface commune (signature parseur, valeur de retour).
- Lire src/app/crawlers/run_sources.py : comment le contenu HTTP (HTML/JSON) est passé au parseur.
- Lire src/app/sources/promotion_quality.py (ou equivalent) : mapping domain_pattern → parser_name.
- Consulter la documentation publique des 3 API :
  - Greenhouse: boards.greenhouse.io/{slug}/jobs?content=true
  - Lever: api.lever.co/v0/postings/{slug}?mode=json
  - Ashby: jobs.ashbyhq.com/api/non-user-facing/listing/board/{slug}

SCOPE BORNE :
1. Inspecter comment run_sources.py passe le contenu au parseur. Si nécessaire, adapter minimalement l'interface pour permettre JSON passthrough (sans casser les parseurs HTML existants).
2. Implémenter src/app/parsers/greenhouse_api_parser.py : parse JSON Greenhouse → liste {title, location, url, description}.
3. Implémenter src/app/parsers/lever_api_parser.py : parse JSON Lever → liste {title, location, url}.
4. Implémenter src/app/parsers/ashby_api_parser.py : parse JSON Ashby → liste {title, location, url}.
5. Enregistrer "greenhouse_api", "lever_api", "ashby_api" dans registry.py.
6. Enrichir le mapping domain_pattern → parser_name dans promotion_quality avec boards.greenhouse.io, jobs.lever.co, jobs.ashbyhq.com.
7. Tests unitaires offline pour les 3 adaptateurs avec fixtures JSON inline. Tests d'auto-détection ATS.

HORS SCOPE :
- ATS nécessitant authentification (Workday, SAP, SmartRecruiters).
- Parseurs HTML (EVO-0087).
- Rotation sources (EVO-0089).
- Crawl4AI/Playwright.

VALIDATION :
- tests/test_greenhouse_api_parser.py + test_lever_api_parser.py + test_ashby_api_parser.py tous verts.
- Aucune régression sur les parseurs HTML existants.
- python dev.py validate avant de revendiquer l'item prêt.
- Commit + push obligatoires sur feature/evo-0088-ats-api-adapters.
```

## Acceptance criteria
- [x] `greenhouse_api_parser.py` implémenté, testé (fixtures JSON), enregistré.
- [x] `lever_api_parser.py` implémenté, testé (fixtures JSON), enregistré.
- [x] `ashby_api_parser.py` implémenté, testé (fixtures JSON), enregistré.
- [x] Auto-détection ATS dans promotion_quality : Greenhouse/Lever/Ashby URLs → bon parser_name.
- [x] Aucune régression sur les parseurs HTML existants.
- [x] `python dev.py validate` passe.

## Work log

### 2026-05-19 - Implementation slice

- Ajout des parseurs JSON offline `greenhouse_api`, `lever_api`, `ashby_api`.
- Enregistrement des parseurs API dans `src/app/parsers/registry.py`.
- Détection de domaines ATS natifs lors de la promotion : Greenhouse, Lever, Ashby.
- Conversion des URLs de job boards ATS vers leurs endpoints API publics officiels avant insertion dans `sources_registry.root_url`.
- Marquage des sources promues ATS natives avec `access_mode="api"`.
- `run_crawl_sources` reporte `parser_type="api"` pour ces parseurs.

## Verification notes

- `.\.venv\Scripts\python.exe -m unittest tests.test_greenhouse_api_parser tests.test_lever_api_parser tests.test_ashby_api_parser tests.test_sources_promotion_quality tests.test_high_priority_parsers tests.test_aijobs_com_parser tests.test_aijobs_tech_parser tests.test_generic_ats_parser -v` : OK, 81 tests.
- `.\.venv\Scripts\python.exe -m unittest tests.test_sources_promote_candidates tests.test_source_candidates_persistence tests.test_crawl_run -v` : OK, 67 tests.
- `.\.venv\Scripts\python.exe dev.py validate` : OK on final closure state.
- Implementation commit: `f414da7`.
