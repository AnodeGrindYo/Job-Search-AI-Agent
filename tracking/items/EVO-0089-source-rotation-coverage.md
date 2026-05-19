# EVO-0089 - Rotation intelligente et couverture garantie des sources

## Metadata
- Status: DONE
- Phase: 16
- Branch: feature/evo-0089-source-rotation-coverage
- Depends on: EVO-0087, EVO-0088
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le diagnostic EVO-0085 confirme que `run_crawl_sources` sélectionne `eligible[:max_sources]` triées par `source_id ASC`. Résultat : les 7 sources originales (IDs les plus bas) sont toujours sélectionnées en premier, les 2100+ sources découvertes/promues ne sont jamais crawlées.

Même avec les parseurs d'EVO-0087 et EVO-0088 en place, si la sélection ne change pas, les nouvelles sources ne seront jamais atteintes dans un cycle standard. Ce bug de sélection annule le bénéfice de tous les autres items de volume.

**Deuxième problème :** les 1840+ sources promues de la session EVO-0085 n'ont pas été validées après promotion. Beaucoup sont des pages careers individuelles ou des pages de liste vides → elles consomment du budget de crawl pour zéro offre. Un mécanisme de lifecycle (yield-check → inactivation) est indispensable pour garder le registre de sources propre.

## Scope

### Inspection obligatoire
- Lire `src/app/crawlers/run_sources.py` : ligne exacte de la sélection `eligible[:max_sources]`, tri actuel, colonnes disponibles dans la vue ou la requête SQL.
- Lire `src/app/sources/selection.py` (si existant) : logique de sélection des sources éligibles.
- Lire `src/app/db/schema.sql` : colonnes disponibles sur la table `sources` (`last_checked_at`, `yield_score`, `consecutive_empty_crawls`, etc.).
- Vérifier si `consecutive_empty_crawls` ou équivalent existe déjà en DB.

### Rotation par fraîcheur et rendement
- Modifier la sélection dans `run_crawl_sources` pour trier par :
  1. `last_checked_at IS NULL DESC` (jamais crawlées → priorité absolue)
  2. `yield_score DESC` (rendement historique décroissant)
  3. `source_id ASC` (stabilité de tri en cas d'égalité)
- Cette modification garantit que les nouvelles sources promues sont toujours tentées avant les sources déjà crawlées.
- Conserver `max_sources` comme limite de budget par cycle.

### Lifecycle des sources : yield-check et inactivation
- Ajouter une colonne `consecutive_empty_crawls INTEGER DEFAULT 0` à la table `sources` si elle n'existe pas. Migration additive safe.
- Après chaque crawl : si le crawl retourne 0 offres, incrémenter `consecutive_empty_crawls`. Si ≥ 3 → setter `status = "inactive"`.
- Après chaque crawl avec ≥ 1 offre : réinitialiser `consecutive_empty_crawls = 0`.
- Ne pas inactiver les sources seed (`source_type = "seed"` ou équivalent) automatiquement — uniquement les sources promues.

### Commande de rapport de couverture
- Ajouter `fastjobcrawler sources coverage-report` (CLI) qui retourne :
  - Total sources actives.
  - Sources jamais crawlées.
  - Sources crawlées dans les 7 derniers jours.
  - Top 10 sources par yield_score.
  - Sources inactivées automatiquement lors du dernier cycle.
- Format JSON ou table selon `--format`.

### Tests
- `tests/test_crawl_run_rotation.py` :
  - Sources jamais crawlées sélectionnées avant les sources récentes, à yield_score égal.
  - `max_sources` respecté.
  - Non-régression avec le comportement historique si toutes les sources ont `last_checked_at` non null.
- `tests/test_source_lifecycle.py` :
  - 3 crawls vides → source inactivée.
  - 1 crawl avec offres → `consecutive_empty_crawls` réinitialisé.
  - Source seed non inactivée automatiquement.
- Mettre à jour les tests existants si la signature de `run_crawl_sources` change.

### Hors scope
- Crawl4AI/Playwright (traité séparément si demandé).
- Modification du pipeline de candidature.
- Scoring skills/offres.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0089 - Rotation intelligente et couverture garantie des sources
BRANCHE AUTORISEE : feature/evo-0089-source-rotation-coverage

OBJECTIF : Corriger la sélection de sources dans run_crawl_sources pour prioriser les sources jamais crawlées (last_checked_at IS NULL), puis celles à meilleur rendement (yield_score DESC). Ajouter un mécanisme d'inactivation automatique après 3 crawls vides consécutifs. Ajouter une commande coverage-report.

INSPECTION OBLIGATOIRE :
- Lire src/app/crawlers/run_sources.py : ligne sélection eligible[:max_sources], tri actuel, colonnes SQL disponibles.
- Lire src/app/sources/selection.py si existant.
- Lire src/app/db/schema.sql : colonnes table sources (last_checked_at, yield_score, consecutive_empty_crawls ?).
- Lire tests/test_crawl_run.py ou tests/test_crawl_run_scoring.py : tests existants à ne pas casser.

SCOPE BORNE :
1. Modifier run_crawl_sources pour trier eligible par (last_checked_at IS NULL DESC, yield_score DESC, source_id ASC) avant de sliceer à max_sources.
2. Si consecutive_empty_crawls n'existe pas en DB : ajouter colonne dans schema.sql + migration additive safe dans bootstrap ou migrate.
3. Après chaque crawl : incrémenter consecutive_empty_crawls si 0 offres ; reset si ≥ 1 offre ; inactiver si consecutive_empty_crawls ≥ 3 (sources non-seed uniquement).
4. Ajouter commande CLI fastjobcrawler sources coverage-report retournant total actives, jamais crawlées, crawlées 7j, top 10 yield, inactivées auto.
5. Tests tests/test_crawl_run_rotation.py : priorité jamais-crawlées, max_sources respecté, non-régression.
6. Tests tests/test_source_lifecycle.py : 3 vides → inactive, reset après succès, seed protégée.

HORS SCOPE :
- Crawl4AI/Playwright.
- Parseurs HTML/JSON (EVO-0087, EVO-0088).
- Scoring skills/offres.

VALIDATION :
- tests/test_crawl_run_rotation.py + tests/test_source_lifecycle.py verts.
- Aucune régression sur tests/test_crawl_run.py, test_crawl_run_pagination.py, test_crawl_run_scoring.py.
- python dev.py validate avant de revendiquer l'item prêt.
- Commit + push obligatoires sur feature/evo-0089-source-rotation-coverage.
```

## Acceptance criteria
- [x] Sélection `run_crawl_sources` triée par `(last_checked_at IS NULL DESC, yield_score DESC, source_id ASC)`.
- [x] `consecutive_empty_crawls` incrémenté/réinitialisé après chaque crawl réussi.
- [x] Sources non-seed inactivées automatiquement après 3 crawls vides consécutifs.
- [x] Sources seed protégées de l'inactivation automatique.
- [x] Commande `fastjobcrawler sources coverage-report` disponible.
- [x] Tests de rotation et lifecycle verts sans régression.
- [x] `python dev.py validate` passe.

## Work log

- 2026-05-19: implemented source rotation before `max_sources` slicing in `src/app/crawlers/run_sources.py`.
- 2026-05-19: added `sources_registry.consecutive_empty_crawls`, additive bootstrap migration, and lifecycle persistence helper.
- 2026-05-19: added crawl lifecycle updates for successful crawls only; fetch failures do not increment the empty-crawl counter.
- 2026-05-19: added `fastjobcrawler sources coverage-report` with JSON/table output.
- 2026-05-19: fixed server source aggregate serialization offsets after extending `SourceRecord`.
- 2026-05-19: implementation commit `21c19af` (`feat(crawl): EVO-0089 rotate sources and track lifecycle`).

## Verification notes

- 2026-05-19: `.\.venv\Scripts\python.exe -m unittest tests.test_crawl_run_rotation tests.test_source_lifecycle tests.test_sources_coverage_report tests.test_db_schema tests.test_source_registry tests.test_source_quality_tracking tests.test_crawl_run tests.test_crawl_run_pagination tests.test_crawl_run_scoring tests.test_sources_promotion_quality tests.test_sources_promote_candidates tests.test_source_candidates_persistence tests.test_llm_promotion_logic tests.test_promote_candidates_limit tests.test_planner -v` -> OK, 206 tests.
- 2026-05-19: `.\.venv\Scripts\python.exe dev.py validate` initial run timed out after 1200s and surfaced 4 failures; fixed schema version expectation and server source aggregate offsets.
- 2026-05-19: `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates tests.test_workflow_run_ledger.TestSchemaBootstrap -v` -> OK, 31 tests.
- 2026-05-19: final `.\.venv\Scripts\python.exe dev.py validate` -> OK, 2504 tests, 9 skipped, UI bundle build OK, smoke check OK.
