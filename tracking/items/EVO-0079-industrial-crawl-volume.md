# EVO-0079 - Crawl volume industriel

## Metadata
- Status: DONE
- Phase: 14
- Branch: feature/evo-0079-industrial-crawl-volume
- Depends on: EVO-0029
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le crawler selectionne aujourd'hui des sources eligibles puis fetch principalement une seule `root_url` par source dans `run_crawl_sources()`. La pagination est documentee comme metadata de planning, mais elle n'est pas exploitee comme execution de volume.

Pour candidater en centaines ou milliers par cycle, la DB doit etre alimentee par un crawl plus large, controle et auditable.

## Scope

### Inspection obligatoire
- Lire `src/app/crawlers/run_sources.py`, `src/app/sources/planning.py`, `src/app/sources/seed.py`, `src/app/sources/selection.py`.
- Lire les parsers existants dans `src/app/parsers/` et les tests `test_crawl*`.
- Verifier comment `pagination_expectation`, `max_sources_to_crawl`, `page_limit` et `links_per_page_limit` sont utilises aujourd'hui.

### Volume controle
- Ajouter une execution de pagination/fan-out controlee pour les sources qui ont une expectation exploitable.
- Conserver des limites explicites par cycle et par source.
- Eviter tout crawl non borne.
- Preserver la separation generic crawling / parsing source-specific.

### Audit et persistence
- Persister les offres sans casser le dedupe existant.
- Retourner un resume par source : pages tentees, pages reussies, offres parsees, offres persistees, erreurs.
- Ne pas revendiquer un volume reel sans run local mesure.

### Hors scope
- Ajouter des canaux de candidature.
- Changer le scoring de priorisation skills/offres.
- Decouverte illimitee de nouvelles sources.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0079 - Crawl volume industriel
BRANCHE AUTORISEE : feature/evo-0079-industrial-crawl-volume

OBJECTIF : Lever le goulot crawl mono-URL/source pour alimenter la DB avec un volume d'offres compatible avec des centaines/milliers de candidatures par cycle.

INSPECTION OBLIGATOIRE :
- Lire src/app/crawlers/run_sources.py, src/app/sources/planning.py, src/app/sources/seed.py, src/app/sources/selection.py.
- Lire les parsers existants dans src/app/parsers/ et les tests test_crawl*.
- Verifier comment pagination_expectation, max_sources_to_crawl, page_limit et links_per_page_limit sont utilises aujourd'hui.

SCOPE BORNE :
- Ajouter une execution de pagination/fan-out controlee pour les sources qui ont une expectation exploitable.
- Conserver des limites explicites par cycle et par source pour eviter un crawl non borne.
- Persister les offres sans dedupe casse, avec resume/audit du nombre de pages, offres parsees, offres persistees et erreurs.
- Ajouter des tests unittest avec fetch_fn mocke couvrant pagination, limites, erreurs et non-regression mono-page.

HORS SCOPE :
- Ajouter des canaux de candidature.
- Changer le scoring de priorisation skills/offres.
- Revendiquer un volume reel sans run local mesure.

VALIDATION :
- Lancer les tests unittest cibles.
- Lancer python dev.py validate avant de revendiquer l'item pret.
- Commit + push obligatoires.
```

## Acceptance criteria
- [x] Le crawl peut executer une pagination/fan-out borne pour sources compatibles.
- [x] Les limites par cycle/source empechent un crawl non borne.
- [x] Le resume de crawl expose pages, offres parsees, offres persistees et erreurs.
- [x] Les tests couvrent pagination, limites, erreurs et non-regression mono-page.
- [x] Aucun changement de canal candidature ni de scoring skills/offres.
- [x] `python dev.py validate` passe.

## Work log
- 2026-05-18: Ajout d'un fan-out borne pour `pagination_expectation=numbered_pages` dans `run_crawl_sources`; `page_limit=None` conserve le comportement mono-page historique.
- 2026-05-18: Ajout d'une limite `links_per_page_limit` appliquee aux listings retenus par page.
- 2026-05-18: Le resume par source expose `pagination_expectation`, `pages_attempted`, `pages_succeeded`, `pages_failed`, `parsed`, `persisted` et `errors`.
- 2026-05-18: `workflow autopilot`, `workflow run-continuously`, `crawl run` et `POST /sources/{id}/crawl` peuvent transmettre les limites de pagination.
- 2026-05-18: `src/app/cli/crawl_run.py` reutilise le runner commun `run_crawl_sources` pour eviter deux chemins de persistence divergents.
- 2026-05-18: Tests ajoutes dans `tests/test_crawl_run_pagination.py` pour pagination, limites, erreur partielle et non-regression mono-page.
- 2026-05-18: Commit code `6877601` (`EVO-0079 add bounded crawl pagination`).
- 2026-05-18: Commit correctif `3b7b4a8` (`EVO-0079 preserve crawl extraction error status`) apres validation full initiale: les erreurs d'extraction LLM restent des erreurs source auditables.
- 2026-05-18: Validation cible OK: `.\.venv\Scripts\python.exe -m unittest tests.test_crawl_run_pagination tests.test_workflow_autopilot tests.test_crawl_run tests.test_crawl_run_scoring tests.test_server_sources_candidates -v` (72 tests).
- 2026-05-18: Validation repo OK: `.\.venv\Scripts\python.exe dev.py validate`.
