# EVO-0076 - Webform ATS dans autopilot

## Metadata
- Status: PLANNED
- Phase: 14
- Branch: feature/evo-0076-webform-ats-autopilot
- Depends on: EVO-0026, EVO-0038
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le dispatcher de candidature automatisee ne cable actuellement que le canal email. `src/app/applier/dispatcher.py` declare `webform` comme canal differe, alors que le depot contient deja le remplisseur de formulaires adaptatif issu de EVO-0038.

Pour candidater en volume industriel, le systeme doit exploiter les webforms ATS disponibles en plus de l'email, sans degrader l'audit local ni la securite de l'autopilot.

## Scope

### Inspection obligatoire
- Lire `src/app/applier/dispatcher.py`, `src/app/applier/queue.py`, `src/app/workers/continuous.py`.
- Lire `src/app/form_filler/*` et les tests associes pour comprendre le form filler EVO-0038.
- Lire les tables `applications`, `application_targets`, `application_send_attempts` et `form_templates` dans `src/app/db/schema.sql`.

### Adaptateur webform
- Ajouter un adaptateur webform dans `src/app/applier/adapters/` ou reutiliser les modules `form_filler` existants si l'interface est deja presente.
- Garder l'adaptateur injectable et testable sans navigation web reelle par defaut.
- Produire des raisons explicites quand le webform est bloque ou non pret.

### Dispatcher et queue
- Faire evoluer le dispatcher pour choisir email ou webform selon les donnees disponibles.
- Faire evoluer la queue autopilot pour inclure les candidatures webform.
- Conserver les limites de cycle et le `dry_run`.
- Ne pas casser le chemin email existant.

### Audit DB
- Enregistrer les tentatives webform dans `application_send_attempts` avec `channel='webform'`.
- Conserver des statuts auditables (`sent`, `failed`, `blocked`, `skipped`) et des erreurs explicites.

### Hors scope
- API directes de candidature : EVO-0077.
- Nouveau scoring skills/offres : EVO-0078.
- Expansion massive du crawl : EVO-0079.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0076 - Webform ATS dans autopilot
BRANCHE AUTORISEE : feature/evo-0076-webform-ats-autopilot

OBJECTIF : Brancher le canal webform ATS existant dans la chaine de candidature autonome sans casser le canal email.

INSPECTION OBLIGATOIRE :
- Lire src/app/applier/dispatcher.py, src/app/applier/queue.py, src/app/workers/continuous.py.
- Lire src/app/form_filler/* et les tests associes pour comprendre le form filler EVO-0038.
- Lire les tables applications, application_targets, application_send_attempts et form_templates dans src/app/db/schema.sql.

SCOPE BORNE :
- Ajouter un adaptateur webform dans src/app/applier/adapters/ ou reutiliser les modules form_filler existants si l'interface est deja presente.
- Faire evoluer le dispatcher pour choisir email ou webform selon les donnees disponibles, avec raisons explicites quand webform est bloque.
- Faire evoluer la queue autopilot pour inclure les candidatures webform, tout en conservant une limite de cycle et le dry-run.
- Enregistrer les tentatives webform dans application_send_attempts avec channel='webform' et statuts auditables.
- Ajouter des tests unittest cibles dispatcher/queue/worker.

HORS SCOPE :
- API directes de candidature : EVO-0077.
- Nouveau scoring skills/offres : EVO-0078.
- Expansion massive du crawl : EVO-0079.

VALIDATION :
- Lancer les tests unittest cibles.
- Lancer python dev.py validate avant de revendiquer l'item pret.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] Le dispatcher peut retourner un canal webform pret ou bloque avec raison explicite.
- [ ] La queue autopilot inclut les candidatures webform sans casser les emails.
- [ ] Les tentatives webform sont tracees dans `application_send_attempts`.
- [ ] Le `dry_run` ne produit aucun effet externe.
- [ ] Tests unittest cibles dispatcher/queue/worker ajoutes.
- [ ] `python dev.py validate` passe.

## Work log
(en attente d'execution)
