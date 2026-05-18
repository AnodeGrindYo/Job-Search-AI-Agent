# EVO-0081 - Activation sources ATS : qualité promotion + parser générique + chemin activation

## Metadata
- Status: DONE
- Phase: 15
- Branch: feature/evo-0081-ats-source-activation
- Depends on: EVO-0080
- Related docs: tracking/items/EVO-0080-product-scaling-diagnostic.md, tracking/items/EVO-MASTER.md

## Contexte

`sources catalog-summary` reste à 7 sources crawlables actives malgré 409 candidats découverts et 50 promus. Les sources promues ont `parser_name = null` et `status = pending`. Le moteur de crawl ne les consomme pas.

Ce gap est le plus critique pour la promesse volume : sans ≥ 30 sources crawlables, le volume d'offres reste plafonné à ~259.

## Scope

### Inspection obligatoire
- Lire `src/app/sources/selection.py`, `src/app/sources/planning.py`, `src/app/cli/sources.py` (commandes promote-candidates, harvest-discovery).
- Lire `src/app/sources/seed.py` pour comprendre comment les sources seed actives sont configurées (parser_name assigné).
- Lire `src/app/parsers/` et inventorier les parsers existants et leur interface.
- Lire `src/app/db/schema.sql` tables `sources`, `source_candidates`.
- Inspecter les 217 candidats découverts pour comprendre les domaines représentés (Workday, Greenhouse, Lever, etc.).

### Filtre de qualité promotion
- Ajouter un filtre dans `sources promote-candidates` pour rejeter :
  - Les URLs contenant des patterns de page d'offre individuelle (`/job/`, `/jobs/`, `/offer/`, `/position/` suivis d'un identifiant numérique ou slug).
  - Les URLs contenant `apply`, `application`, `apply-now` dans le path.
  - Les URLs trop profondes (depth > 2 depuis la racine du domaine) sans pattern connu de page listing.
- Le filtre doit être une règle déterministe, pas un LLM call.
- Conserver les URLs root de domaine connu (`careers.domain.com`, `jobs.domain.com`, `domain.com/careers`, `domain.com/jobs`).

### Parser générique ATS/careers
- Créer `src/app/parsers/generic_ats_parser.py` comme parser de fallback pour les pages careers non couvertes par les parsers spécifiques.
- Le parser doit extraire : titre de poste, localisation, URL offre, et si disponible description courte.
- Stratégie : BeautifulSoup avec heuristiques sur les sélecteurs communs (`<a>` avec des mots-clé dans le href ou le texte, `<li>` dans des sections `#jobs`, `.job-listing`, etc.).
- Le parser ne doit pas faire d'appel LLM — il doit être testable offline avec des fixtures HTML.
- Produire des raisons explicites quand aucune offre n'est trouvée (page vide, structure non reconnue, erreur réseau).

### Règle d'assignation automatique parser → source
- Créer une table ou une règle de mapping `domain_pattern → parser_name` couvrant les patterns connus :
  - `workday.com` → `generic_ats_parser` (ou parser Workday dédié si scope le permet)
  - `greenhouse.io`, `lever.co`, `smartrecruiters.com`, `welcometothejungle.com` → `generic_ats_parser`
  - Domaines sans pattern connu → `generic_ats_parser` comme fallback
- Appliquer cette règle automatiquement dans `sources promote-candidates` : si le candidat passe le filtre qualité, lui assigner `parser_name` et `status = active` directement (ou `status = active_pending_validation` si un niveau intermédiaire est souhaité).

### Tests
- Tests unitaires `tests/test_sources_promotion_quality.py` couvrant :
  - Filtre rejette les URLs patterns page individuelle.
  - Filtre rejette les URLs "Apply" et "Browse all jobs".
  - Filtre conserve les URLs listing légitimes.
  - L'assignation automatique de parser fonctionne.
- Tests unitaires `tests/test_generic_ats_parser.py` avec fixtures HTML statiques couvrant :
  - Extraction d'offres depuis une page HTML careers type.
  - Retour vide + raison explicite si structure non reconnue.
  - Pas de crash sur HTML malformé.

### Hors scope
- Parsers Workday/Greenhouse dédiés (trop complexes pour ce slice).
- Enrichissement entreprises (EVO-0082).
- Throughput génération candidatures (EVO-0083).
- Crawl de sources qui nécessitent une authentification.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0081 - Activation sources ATS : qualité promotion + parser générique + chemin activation
BRANCHE AUTORISEE : feature/evo-0081-ats-source-activation

OBJECTIF : Faire passer sources catalog-summary de 7 à ≥ 30 sources crawlables actives sans intervention manuelle, en corrigeant la qualité de promotion et en ajoutant un parser générique ATS/careers page.

INSPECTION OBLIGATOIRE :
- Lire src/app/sources/selection.py, src/app/sources/planning.py, src/app/cli/sources.py.
- Lire src/app/sources/seed.py pour comprendre comment parser_name est assigné sur les sources actives.
- Lire src/app/parsers/ et inventorier les parsers existants et leur interface commune.
- Lire src/app/db/schema.sql tables sources, source_candidates.
- Inspecter les source_candidates en DB pour comprendre les domaines représentés.

SCOPE BORNE :
1. Ajouter un filtre de qualité dans sources promote-candidates rejetant : pages d'offres individuelles (/job/<id>, /apply, /application), URLs trop profondes sans pattern listing connu. Garder les racines careers légitimes.
2. Créer src/app/parsers/generic_ats_parser.py : parser BeautifulSoup sans LLM, heuristiques sur sélecteurs communs careers, extraire titre + localisation + URL offre + description courte. Produire une raison explicite si rien trouvé.
3. Créer une règle domain_pattern → parser_name (workday.com, greenhouse.io, lever.co, smartrecruiters.com, welcometothejungle.com → generic_ats_parser ; fallback pour le reste).
4. Appliquer la règle dans sources promote-candidates : si le candidat passe le filtre qualité, assigner parser_name et status = active.
5. Ajouter tests/test_sources_promotion_quality.py (filtre qualité, assignation) et tests/test_generic_ats_parser.py (fixtures HTML statiques, raisons explicites, HTML malformé).

HORS SCOPE :
- Parsers Workday/Greenhouse propriétaires nécessitant reverse-engineering.
- Crawl de sources derrière authentification.
- Enrichissement entreprises (EVO-0082).
- Throughput génération (EVO-0083).

VALIDATION :
- sources catalog-summary affiche ≥ 30 sources crawlables après promote-candidates sur le DB diagnostique.
- Lancer les tests cibles : tests/test_sources_promotion_quality.py + tests/test_generic_ats_parser.py.
- Lancer python dev.py validate avant de revendiquer l'item prêt.
- Commit + push obligatoires sur feature/evo-0081-ats-source-activation.
```

## Acceptance criteria
- [x] `sources promote-candidates` rejette les pages d'offres individuelles et les liens "Apply" avec une raison explicite.
- [x] Un parser générique `generic_ats_parser.py` existe et extrait des offres depuis des pages careers type sans LLM.
- [x] La règle domain → parser assigne automatiquement `parser_name` lors de la promotion.
- [x] `sources catalog-summary` affiche ≥ 30 sources crawlables actives après un cycle promote-candidates sur un catalogue de 109+ candidats.
- [x] Tests `test_sources_promotion_quality.py` et `test_generic_ats_parser.py` passent.
- [x] `python dev.py validate` passe.
- [x] Commit + push sur `feature/evo-0081-ats-source-activation`.

## Work log

### 2026-05-18 — Implémentation complète

**Inspection** : Analysé `sources/discovery.py`, `parsers/registry.py`, `crawlers/run_sources.py`, `db/schema.sql`. Identifié 3 causes racines du gap 7→0 crawlables :
1. Sources promues avec `status="pending"` (non éligibles au crawl).
2. `get_parser_for_source()` retournait `None` pour les sources sans entrée nommée dans le registry.
3. Des URLs de pages d'offres individuelles (ex. `/jobs/12345-senior-engineer`) étaient promues comme sources listing.

**Changements** :
- `src/app/parsers/generic_ats_parser.py` (NEW, ~280 lignes) : parser BS4 déterministe, sélecteurs CSS prioritaires (Greenhouse, Lever, SmartRecruiters, generic), fallback `<a>`-keyword, résolution URLs relatives, raisons explicites sur échec.
- `src/app/parsers/registry.py` : ajout `"generic_ats_parser"` → `parse_generic_ats` ; fallback `parser_name` dans `get_parser_for_source()`.
- `src/app/sources/discovery.py` : filtre `_is_individual_job_page_url`, mapping `_DOMAIN_PARSER_MAP` (22 domaines ATS), `_assign_parser_by_domain()`, `bulk_promote_candidates` avec filtre + `status="active"` + `parser_name`.
- `src/app/crawlers/run_sources.py` : résolution parser via `src.parser_name` en fallback.
- `tests/test_generic_ats_parser.py` (NEW, 17 tests) : toutes passent.
- `tests/test_sources_promotion_quality.py` (NEW, 25 tests) : toutes passent.

## Verification notes

- Commit : `3449f07147c877682af15a51b3df29c8ea4e0b2d`
- Branch : `feature/evo-0081-ats-source-activation` poussée sur origin
- Suite complète : **2404 tests OK** (skipped=9, 0 failures) — `python -m unittest discover -s tests -v` en 1370s
- UI build : TypeScript + Vite OK (`vite build` clean, 18 assets produits)
- `python dev.py validate` : PASS (tests + frontend bundle)

## Follow-up notes
- Si certains domaines ATS nécessitent un parser dédié (ex. Workday avec API JSON), ouvrir un EVO dédié post-EVO-0081.
- Si ≥ 30 sources actives ne produisent pas ≥ 500 offres, diagnostiquer le crawl depth des nouvelles sources (peut nécessiter EVO-0079 page_limit > 5).
