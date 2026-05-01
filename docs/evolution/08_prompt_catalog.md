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
- `INIT-0079` : ne pas pretendre que la suite de la phase 10 est deja rebasee sur un client Godot 4, un workflow VS Code + Codex/Copilot + Godot, ou un packaging desktop honnete tant que ce support item n'a pas verrouille la stack et les docs.
- `INIT-0080` : ne pas pretendre qu'un contrat de resolution/redimensionnement/pixel scaling/asset slicing est deja fixe tant que ce support item n'a pas ferme la cible `640x360`, `16:9`, le redimensionnement, et les regles d'assets.
- `INIT-0081` : ne pas pretendre qu'une validation jeu/UI complete existe tant que ce support item n'a pas verrouille les captures deterministes, golden images, tests de resize, replays d'interaction, et assertions visibles par un humain.
- `INIT-0082` : ne pas traiter un zip externe de prompts/assets comme source de verite executionnelle tant que son contenu n'a pas ete absorbe dans `docs/evolution/08_prompt_catalog.md`, les trackers, et la memoire de session.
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

## Prompts support Phase 10 - rebaseline jeu desktop

### INIT-0079

```markdown
Travaille uniquement sur `INIT-0079-A`, puis `INIT-0079-B`, puis `INIT-0079-C`. Scope : rebaseliner la suite de la phase 10 sur un client desktop Godot 4, garder le backend Python local comme source de verite, verrouiller le workflow VS Code + Codex/Copilot + Godot editor/CLI, et mettre a jour `docs/evolution/05_implementation_roadmap.md`, `docs/evolution/07_execution_system.md`, `docs/evolution/08_prompt_catalog.md`, `tracking/items/EVO-MASTER.md`, et `memories/session/evo-progress.md` sans pretendre qu'une implementation runtime est deja faite.
```

### INIT-0080

```markdown
Travaille uniquement sur `INIT-0080-A`, puis `INIT-0080-B`, puis `INIT-0080-C`. Scope : verrouiller le contrat de resolution/redimensionnement/pixel scaling/asset slicing pour la stack jeu desktop (`640x360`, `16:9`, fenetre redimensionnable, integer scaling quand possible, letterboxing/pillarboxing acceptable, grilles d'assets, pas de texte bake par defaut, UI modulaires) et injecter ce contrat dans la roadmap, les trackers concernes, et le prompt catalog.
```

### INIT-0081

```markdown
Travaille uniquement sur `INIT-0081-A`, puis `INIT-0081-B`, puis `INIT-0081-C`. Scope : definir la validation repo-native des items jeu/UI/natifs avec tests de scene/import, captures deterministes, golden images, replays d'interaction, resize tests, et assertions sur ce qu'un humain voit reellement. Mets a jour docs, trackers, et prompts sans pretendre que tout le harness est deja implemente.
```

### INIT-0082

```markdown
Travaille uniquement sur `INIT-0082-A`, puis `INIT-0082-B`, puis `INIT-0082-C`. Scope : absorber un catalogue externe de prompts/assets dans le systeme repo-native du depot. Mets a jour `docs/evolution/08_prompt_catalog.md`, les items concernes, et `memories/session/evo-progress.md` pour que les prompts executables restent dans le repo au lieu de vivre dans un zip parallele.
```

## Catalogue des prompts par item

Format :

- `A` : inspection et scaffolding
- `B` : implementation bornee
- `C` : validation, tracking, commit, push
- `D` : contrat runtime/assets ou integration multi-couches si l'item touche une stack jeu/native
- `E` : validation visuelle/gameplay, packaging, ou replay harness si l'item touche une surface jouable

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
Travaille uniquement sur `EVO-0046-A`, puis `EVO-0046-B`, puis `EVO-0046-C`, puis `EVO-0046-D`, puis `EVO-0046-E` en prompts distincts. Scope : fonder un client desktop Godot 4 repo-native, branche au backend Python local existant comme source de verite, avec workflow VS Code + Codex/Copilot + Godot editor/CLI honnete, shell de jeu/QG borne, contrat `640x360` / `16:9` / redimensionnement explicite, et premieres validations visuelles deterministes. Ne fais ni Electron, ni simple webview du shell React, ni seconde source de verite cote client.
```

#### EVO-0047

```markdown
Travaille uniquement sur `EVO-0047-A`, puis `EVO-0047-B`, puis `EVO-0047-C`, puis `EVO-0047-D`, puis `EVO-0047-E` en prompts distincts. Scope : centre de modeles cote hote desktop local, surfaces backend + client desktop Godot coherentes, inventaire local, catalogue distant, benchmarks dates et sources, profil materiel local, politique de recommandation explicable, et orchestration d'installation traceable. Ne pretends pas qu'iPhone execute Ollama localement et ne caches jamais la provenance ou la fraicheur des benchmarks.
```

#### EVO-0048

```markdown
Travaille uniquement sur `EVO-0048-A`, puis `EVO-0048-B`, puis `EVO-0048-C`, puis `EVO-0048-D`, puis `EVO-0048-E` en prompts distincts. Scope : surfaces compagnon mobile Android/iPhone coherentes avec le poste desktop Godot + backend local : monitoring live, activity, centre de modeles distant, et controles bornes read-first. Garde mobile comme compagnon du desktop host, ne fais pas de promesse de gameplay autonome mobile, et borne toute commande write-capable avant `EVO-0049`.
```

#### EVO-0049

```markdown
Travaille uniquement sur `EVO-0049-A`, puis `EVO-0049-B`, puis `EVO-0049-C`, puis `EVO-0049-D`, puis `EVO-0049-E` en prompts distincts. Scope : pairing appareil, auth, autorisation, audit, replay protection, idempotence, ack/retry, validation de commandes distantes sensibles, et couverture de tests bout en bout coherente avec les surfaces compagnon/mobile et le poste desktop Godot. Ne te contente pas d'un token brut ou d'une confiance implicite reseau local.
```
