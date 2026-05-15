# EVO-0077 - API directes de candidature

## Metadata
- Status: PLANNED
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
- [ ] Un adaptateur API direct testable existe.
- [ ] Le dispatcher peut selectionner ou bloquer explicitement `channel='api'`.
- [ ] La queue/autopilot sait traiter les candidatures API avec limites et dry-run.
- [ ] Les tentatives API sont tracees dans `application_send_attempts`.
- [ ] Tests unittest couvrent selection, execution mockee, erreurs, idempotence et audit.
- [ ] `python dev.py validate` passe.

## Work log
(en attente d'execution)
