# 08 - Catalogue de prompts d'execution

## But

Ce document fournit des prompts copiables pour executer l'evolution de maniere
bornee, sans s'appuyer sur la memoire de la discussion.

Chaque prompt doit etre utilise seul, puis clos par validation et mise a jour
du tracking.

## Gaps connus a respecter

- `INIT-0066` : ne pas pretendre qu'une offre stockee contient deja son corps complet tant qu'un item dedie de schema + persistence ne l'a pas ajoute.
- `INIT-0066` : ne pas pretendre qu'un vrai `pause/resume` workflow existe tant que les endpoints backend dedies n'ont pas ete implementes.
- `INIT-0067` : ne pas pretendre qu'une candidature peut planifier une relance via un endpoint dedie tant que `POST /api/v1/applications/:id/followup` n'existe pas.
- `INIT-0067` : ne pas pretendre qu'une lettre complete est persistee et reeditable tant qu'un item dedie n'a pas ajoute un stockage de corps complet au-dela de `message_version`.
- `INIT-0068` : ne pas pretendre que `POST /api/v1/candidates/bulk-promote` respecte deja les filtres `domain` et `promoted` tant qu'un item backend dedie ne les a pas implementes.
- `INIT-0071` : ne pas pretendre qu'un profil de prospection riche est deja persiste par sous-sections ou expose par des sous-routes backend tant qu'un item dedie n'a pas ajoute ces contrats.
- `INIT-0072` : ne pas pretendre que l'application iPhone execute Ollama localement, que mobile devient une source de verite, ou qu'un vrai controle distant write-capable existe deja sans contrat explicite de pairing et de securite.
- Avant `EVO-0024`, `EVO-0025` et `EVO-0031`, traiter le gap de persistance de description d'offre si le scope depend d'un contenu d'annonce complet.
- Avant d'elargir le pilotage autopilot au-dela de `start` / `stop` / `step`, traiter le gap `pause/resume`.
- Avant `EVO-0025`, traiter le gap de persistance de lettre si le scope pretend stocker ou reediter une lettre complete.
- Avant `EVO-0027`, traiter le gap d'endpoint follow-up si le scope depend d'une planification de relance par candidature.
- Avant tout scope qui pretend qu'une promotion en lot alignee sur les filtres Sources est appliquee cote serveur, traiter le gap `INIT-0068`.
- Avant tout scope qui pretend editer un profil de prospection riche par sous-sections backend, traiter le gap `INIT-0071`.
- Avant tout scope qui pretend piloter le poste desktop depuis mobile en ecriture, traiter d'abord le pairing, l'authentification, l'autorisation, l'audit, l'ack de commande, et la politique de retry.
- Avant tout scope qui pretend recommander des modeles Ollama, expliciter la provenance des benchmarks, le profil materiel local, et l'hypothese d'execution hote desktop par defaut.

## Prompt 0 - Reprise

```markdown
Lis `AGENTS.md`, `tracking/items/EVO-MASTER.md`, le fichier de l'item courant, `memories/session/evo-progress.md`, `docs/evolution/README.md`, `docs/evolution/07_execution_system.md` et les docs de conception pertinentes. Verifie `git status --short --branch` et `git branch --show-current`. Resume l'etat reel du projet : item courant, tranche courante, validations manquantes, prochain prompt executable. N'implemente rien tant que l'etat n'est pas coherent.
```

## Prompt 1 - Demarrage d'item

```markdown
Travaille uniquement sur l'item indique dans `tracking/items/EVO-MASTER.md`. Si son fichier individuel n'existe pas, cree-le selon `docs/evolution/07_execution_system.md`. Decoupe l'item en tranches A/B/C, mets a jour le master tracker et `memories/session/evo-progress.md`, puis arrete-toi. Ne code pas encore la fonctionnalite.
```

## Prompt 2 - Cloture de tranche

```markdown
Termine uniquement la tranche courante. Ecris ou complete les tests requis, execute `python dev.py test` puis `python dev.py validate`, mets a jour le tracking, commit et push. Ne passe pas a la tranche suivante dans le meme prompt.
```

## Catalogue des prompts par item

Format :

- `A` : inspection et scaffolding
- `B` : implementation bornee
- `C` : validation, tracking, commit, push

### EVO-0001 a EVO-0013

#### EVO-0001

```markdown
Travaille uniquement sur `EVO-0001-A`, puis `EVO-0001-B`, puis `EVO-0001-C` en trois prompts distincts. Scope : skeleton FastAPI, route health, commande serve, tests unitaires et validation finale. Ne touche aucun autre endpoint. Docs de reference : `02_target_architecture.md`, `04_api_layer.md`.
```

#### EVO-0002

```markdown
Travaille uniquement sur `EVO-0002-A`, puis `EVO-0002-B`, puis `EVO-0002-C` en trois prompts distincts. Scope : event bus asyncio simple, types d'evenements, tests subscribe/emit/unsubscribe, validation finale. Ne connecte pas encore le WebSocket. Docs de reference : `02_target_architecture.md`.
```

#### EVO-0003

```markdown
Travaille uniquement sur `EVO-0003-A`, puis `EVO-0003-B`, puis `EVO-0003-C` en trois prompts distincts. Scope : `GET /api/v1/companies`, detail compagnie, intelligence read-only, tests DB in-memory, validation finale. Ne cree aucune mutation.
```

#### EVO-0004

```markdown
Travaille uniquement sur `EVO-0004-A`, puis `EVO-0004-B`, puis `EVO-0004-C` en trois prompts distincts. Scope : `GET /api/v1/openings`, detail offre, filtres read-only, tests DB in-memory, validation finale. Ne cree aucune mutation.
```

#### EVO-0005

```markdown
Travaille uniquement sur `EVO-0005-A`, puis `EVO-0005-B`, puis `EVO-0005-C` en trois prompts distincts. Scope : `GET /api/v1/applications`, detail candidature, filtres read-only, tests, validation finale.
```

#### EVO-0006

```markdown
Travaille uniquement sur `EVO-0006-A`, puis `EVO-0006-B`, puis `EVO-0006-C` en trois prompts distincts. Scope : sources et candidats read-only, tests, validation finale. Aucune promotion ni ecriture.
```

#### EVO-0007

```markdown
Travaille uniquement sur `EVO-0007-A`, puis `EVO-0007-B`, puis `EVO-0007-C` en trois prompts distincts. Scope : dashboard agrege, analytics funnel et sources, tests, validation finale.
```

#### EVO-0008

```markdown
Travaille uniquement sur `EVO-0008-A`, puis `EVO-0008-B`, puis `EVO-0008-C` en trois prompts distincts. Scope : workflow read-only, status, runs, run detail, tests, validation finale.
```

#### EVO-0009

```markdown
Travaille uniquement sur `EVO-0009-A`, puis `EVO-0009-B`, puis `EVO-0009-C` en trois prompts distincts. Scope : mutations Companies bornees, tests, validation finale. Ne touche aucun autre domaine.
```

#### EVO-0010

```markdown
Travaille uniquement sur `EVO-0010-A`, puis `EVO-0010-B`, puis `EVO-0010-C` en trois prompts distincts. Scope : create/update Applications et edition de lettre, tests, validation finale.
```

#### EVO-0011

```markdown
Travaille uniquement sur `EVO-0011-A`, puis `EVO-0011-B`, puis `EVO-0011-C` en trois prompts distincts. Scope : add/status/crawl/promote pour Sources et Candidates, tests, validation finale.
```

#### EVO-0012

```markdown
Travaille uniquement sur `EVO-0012-A`, puis `EVO-0012-B`, puis `EVO-0012-C` en trois prompts distincts. Scope : workflow control, start/stop/step, thread management borne, tests, validation finale.
```

#### EVO-0013

```markdown
Travaille uniquement sur `EVO-0013-A`, puis `EVO-0013-B`, puis `EVO-0013-C` en trois prompts distincts. Scope : endpoint WebSocket, manager multi-client, souscription par canal, integration EventBus -> WS, tests, validation finale.
```

### EVO-0014 a EVO-0023

#### EVO-0014

```markdown
Travaille uniquement sur `EVO-0014-A`, puis `EVO-0014-B`, puis `EVO-0014-C`. Scope : scaffold `ui/`, router, layout, client API/WS, build static servi par FastAPI. Aucune page metier complete.
```

#### EVO-0015

```markdown
Travaille uniquement sur `EVO-0015-A`, puis `EVO-0015-B`, puis `EVO-0015-C`. Scope : Dashboard page, stat cards, cycle summary, activity feed live, validation finale.
```

#### EVO-0016

```markdown
Travaille uniquement sur `EVO-0016-A`, puis `EVO-0016-B`, puis `EVO-0016-C`. Scope : Machine page, timeline live, logs filtrables, start/pause/stop, mode step-by-step, validation finale.
```

#### EVO-0017

```markdown
Travaille uniquement sur `EVO-0017-A`, puis `EVO-0017-B`, puis `EVO-0017-C`. Scope : Companies page, table, detail, intelligence, actions bornees, validation finale.
```

#### EVO-0018

```markdown
Travaille uniquement sur `EVO-0018-A`, puis `EVO-0018-B`, puis `EVO-0018-C`. Scope : Openings page, filtres, detail, quick apply, validation finale.
```

#### EVO-0019

```markdown
Travaille uniquement sur `EVO-0019-A`, puis `EVO-0019-B`, puis `EVO-0019-C`. Scope : Applications page operationnelle, kanban, detail carte, editeur lettre, validation finale.
```

#### EVO-0020

```markdown
Travaille uniquement sur `EVO-0020-A`, puis `EVO-0020-B`, puis `EVO-0020-C`. Scope : Sources page, rendement, candidats, actions promote/disable/crawl, validation finale.
```

#### EVO-0021

```markdown
Travaille uniquement sur `EVO-0021-A`, puis `EVO-0021-B`, puis `EVO-0021-C`. Scope : Analytics page et graphes principaux, validation finale.
```

#### EVO-0022

```markdown
Travaille uniquement sur `EVO-0022-A`, puis `EVO-0022-B`, puis `EVO-0022-C`. Scope : dark mode et responsive. Avant implementation, verrouille par tracking que la PWA n'est pas la cible produit principale.
```

#### EVO-0023

```markdown
Travaille uniquement sur `EVO-0023-A`, puis `EVO-0023-B`, puis `EVO-0023-C`. Scope : Settings page, autopilot thresholds, Sheets toggle, statut Ollama, validation finale.
```

### EVO-0024 a EVO-0033

#### EVO-0024

```markdown
Travaille uniquement sur `EVO-0024-A`, puis `EVO-0024-B`, puis `EVO-0024-C`. Scope : schema et API profil de prospection, filtres de qualification, integration pipeline, tests par filtre et combinaison.
```

#### EVO-0030

```markdown
Travaille uniquement sur `EVO-0030-A`, puis `EVO-0030-B`, puis `EVO-0030-C`. Scope : profil CV guide par Q&A, persistence, API CV profile, tests. Cet item doit preceder la generation de candidatures autonomes.
```

#### EVO-0031

```markdown
Travaille uniquement sur `EVO-0031-A`, puis `EVO-0031-B`, puis `EVO-0031-C`. Scope : generation CV par offre, ATS optimization, `cv_documents`, tests de variation entre offres.
```

#### EVO-0032

```markdown
Travaille uniquement sur `EVO-0032-A`, puis `EVO-0032-B`, puis `EVO-0032-C`. Scope : rendu PDF professionnel multi-template et multi-langue, endpoint PDF, tests de generation.
```

#### EVO-0025

```markdown
Travaille uniquement sur `EVO-0025-A`, puis `EVO-0025-B`, puis `EVO-0025-C`. Scope : lettres sur mesure basees sur profil + CV + portfolio, priorisation salariale, tests de personnalisation.
```

#### EVO-0026

```markdown
Travaille uniquement sur `EVO-0026-A`, puis `EVO-0026-B`, puis `EVO-0026-C`. Scope : auto-apply borne, queue d'envoi, premier canal, retry, logs, tests d'idempotence.
```

#### EVO-0027

```markdown
Travaille uniquement sur `EVO-0027-A`, puis `EVO-0027-B`, puis `EVO-0027-C`. Scope : relances automatiques, detection de reponse, scheduler, escalade entretien, tests de delai et quotas.
```

#### EVO-0028

```markdown
Travaille uniquement sur `EVO-0028-A`, puis `EVO-0028-B`, puis `EVO-0028-C`. Scope : page UI profil de prospection branchee sur l'API existante.
```

#### EVO-0033

```markdown
Travaille uniquement sur `EVO-0033-A`, puis `EVO-0033-B`, puis `EVO-0033-C`. Scope : page UI CV Builder, galerie, preview, stats, validation finale.
```

#### EVO-0029

```markdown
Travaille uniquement sur `EVO-0029-A`, puis `EVO-0029-B`, puis `EVO-0029-C`. Scope : expansion mondiale des sources par lots bornes, adaptateurs incrementaux, monitoring de couverture, validation finale.
```

### EVO-0034 a EVO-0039

#### EVO-0034

```markdown
Travaille uniquement sur `EVO-0034-A`, puis `EVO-0034-B`, puis `EVO-0034-C`. Scope : simulation d'entretien, sessions, feedback, score, tests.
```

#### EVO-0035

```markdown
Travaille uniquement sur `EVO-0035-A`, puis `EVO-0035-B`, puis `EVO-0035-C`. Scope : fiches entreprise, bibliotheque techniques, salary prep, tests.
```

#### EVO-0036

```markdown
Travaille uniquement sur `EVO-0036-A`, puis `EVO-0036-B`, puis `EVO-0036-C`. Scope : page UI coaching entretien, simulation, brief, feedback.
```

#### EVO-0037

```markdown
Travaille uniquement sur `EVO-0037-A`, puis `EVO-0037-B`, puis `EVO-0037-C`. Scope : apprentissage par retour d'experience, `learning_feedback`, ajustements bornes, tests.
```

#### EVO-0038

```markdown
Travaille uniquement sur `EVO-0038-A`, puis `EVO-0038-B`, puis `EVO-0038-C`. Scope : form filler adaptatif, analyse, mapping, remplissage, apprentissage borne, tests multi-plateformes.
```

#### EVO-0039

```markdown
Travaille uniquement sur `EVO-0039-A`, puis `EVO-0039-B`, puis `EVO-0039-C`. Scope : adaptation a de nouvelles plateformes et monitoring de qualite.
```

### EVO-0040 a EVO-0049

#### EVO-0040

```markdown
Travaille uniquement sur `EVO-0040-A`, puis `EVO-0040-B`, puis `EVO-0040-C`. Scope : application Android native, scaffold, ecrans principaux, notifications push Android.
```

#### EVO-0041

```markdown
Travaille uniquement sur `EVO-0041-A`, puis `EVO-0041-B`, puis `EVO-0041-C`. Scope : application iPhone native, adaptations iOS, notifications APNs.
```

#### EVO-0042

```markdown
Travaille uniquement sur `EVO-0042-A`, puis `EVO-0042-B`, puis `EVO-0042-C`. Scope : onboarding universel multilingue, API et wizard, validation finale.
```

#### EVO-0043

```markdown
Travaille uniquement sur `EVO-0043-A`, puis `EVO-0043-B`, puis `EVO-0043-C`. Scope : architecture multi-utilisateur borne, migration progressive vers PostgreSQL, auth, isolation, tests.
```

#### EVO-0044

```markdown
Travaille uniquement sur `EVO-0044-A`, puis `EVO-0044-B`, puis `EVO-0044-C`. Scope : modele freemium, plans, subscription state, upgrade premium, tests.
```

#### EVO-0045

```markdown
Travaille uniquement sur `EVO-0045-A`, puis `EVO-0045-B`, puis `EVO-0045-C`. Scope : quotas, compteurs d'usage, dashboard admin minimal, validation finale.
```

#### EVO-0046

```markdown
Travaille uniquement sur `EVO-0046-A`, puis `EVO-0046-B`, puis `EVO-0046-C`. Scope : renforcer l'UI desktop existante en vrai poste de commandement, ajouter les routes et panneaux explicites pour `Models Lab` et `Devices`, et rendre le lancement local repo-native plus direct. Reste borne a l'existant backend, garde SQLite comme source de verite, ne transforme pas mobile en hote, et n'invente aucun endpoint ou dataset qui n'existe pas encore.
```

#### EVO-0047

```markdown
Travaille uniquement sur `EVO-0047-A`, puis `EVO-0047-B`, puis `EVO-0047-C`. Scope : centre de modeles Ollama cote hote desktop avec inventaire local, catalogue distant, benchmarks dates et sourcés, profil materiel local, scoring transparent, recommandation par tache, et orchestration de download/install. Ne pretends pas qu'iPhone execute Ollama localement, n'effaces jamais la provenance/la fraicheur des benchmarks, et n'enterres pas la politique de selection dans des prompts opaques.
```

#### EVO-0048

```markdown
Travaille uniquement sur `EVO-0048-A`, puis `EVO-0048-B`, puis `EVO-0048-C`. Scope : definir et brancher les ecrans Android/iPhone de monitoring et de controle borne du poste desktop, avec contrats REST/WebSocket explicites, surfaces `Remote Control`, `Model Center`, `Activity`, et vues coherentes avec l'UI desktop existante. Garde la premiere tranche read-first, borne les commandes write-capable a de simples contrats non actifs, et ne fais aucune promesse de securite avant `EVO-0049`.
```

#### EVO-0049

```markdown
Travaille uniquement sur `EVO-0049-A`, puis `EVO-0049-B`, puis `EVO-0049-C`. Scope : pairing appareil, auth, autorisation, audit, replay protection, idempotence, ack/retry, et validation des commandes distantes sensibles. Ne te contente pas d'un token brut en local storage; toute commande write-capable mobile -> desktop doit devenir tracable, rejectable, revocable, et testable bout en bout.
```
