# EVO-0077 - API directes de candidature

## Metadata
- Status: DONE
- Phase: 14
- Branch: feature/evo-0077-direct-application-apis
- Depends on: EVO-0026, EVO-0076
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le dispatcher declare `api` comme canal differe. Or la vision produit impose d'exploiter tous les canaux disponibles, y compris les API directes quand une plateforme expose un endpoint ou un contrat d'envoi exploitable.

Ce canal doit rester distinct du webform, auditable en base locale et testable sans dependance reseau implicite.

## Scope

### Inspection obligatoire
- Lire `src/app/applier/dispatcher.py`, `src/app/applier/queue.py`, `src/app/workers/continuous.py`.
- Lire `src/app/sources/platform_adaptation.py` et `src/app/db/schema.sql`.
- Verifier les conventions de persistence `application_send_attempts`.

### Contrat API direct
- Definir un contrat d'adaptateur API direct borne, injectable et testable sans appel reseau reel par defaut.
- Identifier ou ajouter le minimum de metadata necessaire pour representer un endpoint/contrat API.
- Conserver un comportement explicite quand les credentials, endpoint ou payload requis sont absents.

### Dispatcher, queue et autopilot
- Brancher `channel='api'` dans dispatcher/queue/autopilot.
- Conserver les limites de cycle, le `dry_run` et l'idempotence d'envoi.
- Produire un audit clair par application.

### Hors scope
- Webform ATS : EVO-0076.
- Decouverte automatique de toutes les APIs ATS du marche.
- Priorisation skills/offres : EVO-0078.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0077 - API directes de candidature
BRANCHE AUTORISEE : feature/evo-0077-direct-application-apis

OBJECTIF : Ajouter un canal explicite pour les candidatures via API directe quand une source/plateforme expose un endpoint ou contrat exploitable.

INSPECTION OBLIGATOIRE :
- Lire src/app/applier/dispatcher.py, src/app/applier/queue.py, src/app/workers/continuous.py.
- Lire src/app/sources/platform_adaptation.py et src/app/db/schema.sql pour identifier ou ajouter le minimum de metadata necessaire.
- Verifier les conventions de persistence application_send_attempts.

SCOPE BORNE :
- Definir un contrat d'adaptateur API direct borne, injectable et testable sans appel reseau reel par defaut.
- Brancher channel='api' dans dispatcher/queue/autopilot avec dry-run et audit DB.
- Ajouter le stockage minimal des metadonnees de endpoint/plateforme si absent, via migration explicite.
- Ajouter des tests unittest pour selection canal API, execution mockee, erreurs, idempotence et audit.

HORS SCOPE :
- Webform ATS : EVO-0076.
- Decouverte automatique de toutes les APIs ATS du marche.
- Priorisation skills/offres : EVO-0078.

VALIDATION :
- Lancer les tests unittest cibles.
- Lancer python dev.py validate avant de revendiquer l'item pret.
- Commit + push obligatoires.
```

## Acceptance criteria
- [x] Un adaptateur API direct testable existe.
- [x] Le dispatcher peut selectionner ou bloquer explicitement `channel='api'`.
- [x] La queue/autopilot sait traiter les candidatures API avec limites et dry-run.
- [x] Les tentatives API sont tracees dans `application_send_attempts`.
- [x] Tests unittest couvrent selection, execution mockee, erreurs, idempotence et audit.
- [x] `python dev.py validate` passe.

## Work log
- 2026-05-18 DONE (commit 09e8804) :
  - `src/app/applier/adapters/api.py` ajoute un canal `api` avec preflight borne, contrat `api_contract_json`, credentials explicites via variable d'environnement, transport injectable, idempotence et audit `application_send_attempts`.
  - `application_targets.api_contract_json` ajoute via migration additive; `SCHEMA_VERSION=24`; persistence `ApplicationTargetRecord` mise a jour.
  - Dispatcher, queue et worker autopilot branchent `channel='api'` avec dry-run, limites de cycle et transport absent explicitement skipped.
  - Tests ajoutes/mis a jour pour preflight API, selection dispatcher, queue, execution mockee, erreurs transport, idempotence, audit DB, schema version et step autopilot.
  - Validation cible : `.\.venv\Scripts\python.exe -m unittest tests.test_applier_api_adapter tests.test_applier_dispatcher tests.test_applier_auto_apply_queue tests.test_workflow_autopilot.TestAutoApplyStep tests.test_db_schema tests.test_db_persistence -v` OK (44 tests).
  - Validation schema cible : `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger.TestSchemaBootstrap -v` OK (12 tests).
  - Validation complete : `.\.venv\Scripts\python.exe dev.py validate` OK (2350 tests, 9 skipped, UI bundle build OK, smoke OK).
