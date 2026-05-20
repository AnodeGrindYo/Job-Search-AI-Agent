# 08 - Catalogue de prompts d'execution

## But

Ce document fournit des prompts copiables pour executer l'evolution de maniere
bornee, sans s'appuyer sur la memoire de la discussion.

Chaque prompt doit etre utilise seul, puis clos par validation et mise a jour
du tracking.


## Autorité d'exécution anti-drift

- Le prochain travail ne se déduit jamais du plus grand numéro de phase ni du doc le plus détaillé.
- La seule autorité d'exécution est `tracking/items/EVO-MASTER.md` :
  - `Item en cours (autorité d'exécution)`
  - `Prochain prompt executable (PRIORITE)`
  - `Branche autorisée pour l'item en cours`
- Si `EVO-MASTER.md` dit qu'une chaîne est gelée, les prompts et docs de cette chaîne deviennent du contexte de design, pas une autorisation d'implémenter.
- Les branches historiques `feature/init-0042-universal-onboarding` et `feature/init-0072-discovery-traceability-review` ne doivent jamais être réutilisées pour du nouveau travail.
- Avant d'ouvrir un item, vérifier l'absence de doublons d'ID dans `tracking/items/` et exécuter la validation repo-native de gouvernance.

## Gaps connus a respecter

- `INIT-0066` : ne pas pretendre qu'une offre stockee contient deja son corps complet tant qu'un item dedie de schema + persistence ne l'a pas ajoute.
- `INIT-0066` : `pause/resume` workflow existe maintenant comme controle gracieux (`pause` demande l'arret entre etapes, `resume` redemarre le worker) ; ne pas pretendre que cela suspend une etape deja en cours.
- `INIT-0067` : le gap historique est ferme. `POST /api/v1/applications/:id/followup` existe maintenant ; ne le redeclare pas absent dans le tracking courant.
- `INIT-0067` : le gap historique est ferme. `applications.cover_letter_body` existe ; ne reviens pas a l'ancien diagnostic sans preuve de regression code.
- `INIT-0068` : ne pas pretendre que `POST /api/v1/candidates/bulk-promote` respecte deja les filtres `domain` et `promoted` tant qu'un item backend dedie ne les a pas implementes.
- `INIT-0071` : ne pas pretendre qu'un profil de prospection riche est deja persiste par sous-sections ou expose par des sous-routes backend tant qu'un item dedie n'a pas ajoute ces contrats.
- `INIT-0072` : ne pas pretendre que l'application iPhone execute Ollama localement, que mobile devient une source de verite, ou qu'un vrai controle distant write-capable existe deja sans contrat explicite de pairing et de securite.
- `INIT-0079` : ne pas pretendre que la suite de la phase 10 est deja rebasee sur un client Godot 4, un workflow VS Code + Codex/Copilot + Godot, ou un packaging desktop honnete tant que ce support item n'a pas verrouille la stack et les docs.
- `INIT-0080` : ne pas pretendre qu'un contrat de resolution/redimensionnement/pixel scaling/asset slicing est deja fixe tant que ce support item n'a pas ferme la cible `640x360`, `16:9`, le redimensionnement, et les regles d'assets.
- `INIT-0081` : ne pas pretendre qu'une validation jeu/UI complete existe tant que ce support item n'a pas verrouille les captures deterministes, golden images, tests de resize, replays d'interaction, et assertions visibles par un humain.
- `INIT-0082` : ne pas traiter un zip externe de prompts/assets comme source de verite executionnelle tant que son contenu n'a pas ete absorbe dans `docs/evolution/08_prompt_catalog.md`, les trackers, et la memoire de session.
- Avant `EVO-0024`, `EVO-0025` et `EVO-0031`, traiter le gap de persistance de description d'offre si le scope depend d'un contenu d'annonce complet.
- Avant d'elargir le pilotage autopilot au-dela de `start` / `stop` / `step`, respecter le contrat `pause/resume` existant : pause gracieuse entre etapes, reprise par redemarrage du worker.
- Avant `EVO-0025`, traiter le gap de persistance de lettre si le scope pretend stocker ou reediter une lettre complete.
- Avant `EVO-0027`, traiter le gap d'endpoint follow-up si le scope depend d'une planification de relance par candidature.
- Avant tout scope qui pretend qu'une promotion en lot alignee sur les filtres Sources est appliquee cote serveur, traiter le gap `INIT-0068`.
- Avant tout scope qui pretend editer un profil de prospection riche par sous-sections backend, traiter le gap `INIT-0071`.
- Avant tout scope qui pretend piloter le poste desktop depuis mobile en ecriture, traiter d'abord le pairing, l'authentification, l'autorisation, l'audit, l'ack de commande, et la politique de retry.
- Avant tout scope qui pretend recommander des modeles Ollama, expliciter la provenance des benchmarks, le profil materiel local, et l'hypothese d'execution hote desktop par defaut.

- `INIT-0083` : ne pas traiter le premier rebaseline phase 10 comme suffisant ; il est historique et doit etre supersede par la corrective support chain.
- `INIT-0084` : ne pas creer de scaffold Godot tant que la topologie `game/`, les autoloads, le bridge Python local et le launcher honnete ne sont pas verrouilles.
- `INIT-0085` : ne pas implementer des ecrans avant que l'inventaire, la navigation, les states et l'ownership scene soient explicites.
- `INIT-0086` : ne pas lancer de batch d'assets sans contrat de naming, slicing, atlas, animation metadata et import Godot.
- `INIT-0087` : ne pas revendiquer de validation jeu sans captures deterministes, golden images, resize matrix, replays et assertions visibles par un humain.
- `INIT-0088` : ne pas bloquer art, dev, integration, tests et packaging les uns sur les autres sans plan de parallelisation et gates.
- `INIT-0089` : ne pas executer la chaine EVO-0050+ avec des prompts externes non absorbes dans ce catalogue repo-native.

## Prompt 0 - Reprise

> Avant toute implementation, exécuter aussi `python scripts/validate_tracking_governance.py`. Si cette validation échoue, corriger la gouvernance/tracking avant tout autre travail.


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
## Phase 10 corrective game-track guardrails

Use these guardrails before any phase 10 corrective or implementation prompt:

- The final desktop product target is a **Godot 4 desktop game client**, not just a denser React page set.
- The Python backend remains the source of truth.
- The existing React UI remains a transitional/admin/operator surface during migration.
- Read `docs/evolution/09_phase10_godot_game_architecture.md`, `docs/evolution/10_phase10_screen_gameplay_spec.md`, `docs/evolution/11_phase10_asset_pipeline_and_import.md`, and `docs/evolution/12_phase10_visual_gameplay_validation.md` when the item touches stack, screens, assets, or validation.
- Never claim gameplay completion from invisible plumbing only.
- Never claim a screen item from a static mockup alone.
- Never claim validation from exception-free execution alone; add human-visible expectations.
- Keep asset generation, asset import, runtime binding, and screen composition as separate bounded concerns.
- Keep mobile downstream of desktop authority and pairing/security contracts.

### Corrective support chain prompts

#### INIT-0083

```markdown
Travaille uniquement sur `INIT-0083-A`, puis `INIT-0083-B`, puis `INIT-0083-C`. Scope : corriger la planification phase 10 deja integree mais trop mince, etablir le supersession map, et mettre a jour `05_implementation_roadmap.md`, `07_execution_system.md`, `08_prompt_catalog.md`, `EVO-MASTER.md`, et `memories/session/evo-progress.md` sans inventer de code produit.
```

#### INIT-0084

```markdown
Travaille uniquement sur `INIT-0084-A`, puis `INIT-0084-B`, puis `INIT-0084-C`. Scope : verrouiller la topologie `game/`, les autoloads/services Godot, le bridge HTTP local vers le backend Python, le launcher honest-path, et les points de verite runtime. N'implemente pas encore les ecrans finaux.
```

#### INIT-0085

```markdown
Travaille uniquement sur `INIT-0085-A`, puis `INIT-0085-B`, puis `INIT-0085-C`. Scope : ecrans, navigation, state map, composants partages, drill-downs, ownership scene par scene, et hierarchie primaire/secondaire. Ne fais aucun glissement vers des assets ou vers du code scene complet.
```

#### INIT-0086

```markdown
Travaille uniquement sur `INIT-0086-A`, puis `INIT-0086-B`, puis `INIT-0086-C`. Scope : pipeline assets, familles, naming, slicing, atlas, animations, import Godot, relation batch art -> runtime. Ne traite pas les ecrans comme de simples posters et ne bake pas de longs textes dans les textures.
```

#### INIT-0087

```markdown
Travaille uniquement sur `INIT-0087-A`, puis `INIT-0087-B`, puis `INIT-0087-C`. Scope : validation visuelle/gameplay, captures deterministes, replays, golden images, resize matrix, et assertions centrees sur ce qu'un humain voit reellement. Ne te limite pas aux tests techniques invisibles.
```

#### INIT-0088

```markdown
Travaille uniquement sur `INIT-0088-A`, puis `INIT-0088-B`, puis `INIT-0088-C`. Scope : plan d'execution parallele art/dev/runtime/tests, dependances, gating, placeholders honestes, remplacement progressif des assets, et prevention des blocages entre Codex/Copilot et la generation d'assets.
```

#### INIT-0089

```markdown
Travaille uniquement sur `INIT-0089-A`, puis `INIT-0089-B`, puis `INIT-0089-C`. Scope : reparer le prompt catalog de la phase 10 pour que chaque item du game track ait des prompts bornes, compatibles avec le systeme d'execution du repo, et relies aux contrats de test visuel/gameplay.
```

### Refined legacy phase 10 prompts

#### EVO-0046

```markdown
Travaille uniquement sur `EVO-0046-A`, puis `EVO-0046-B`, puis `EVO-0046-C`. Scope : basculer le poste de commandement desktop d'une simple cible React densifiee vers une vraie fondation de shell desktop-game local, clarifier le launcher local, les surfaces encore React pendant migration, et le bridge vers le client Godot. Ne promets pas encore les scenes finales.
```

#### EVO-0047

```markdown
Travaille uniquement sur `EVO-0047-A`, puis `EVO-0047-B`, puis `EVO-0047-C`. Scope : host-side model center avec inventaire, recommandations transparentes, benchmarks dates et sources, et contrats reutilisables par les surfaces desktop. Ne derive jamais vers une execution iPhone locale de modeles.
```

#### EVO-0048

```markdown
Travaille uniquement sur `EVO-0048-A`, puis `EVO-0048-B`, puis `EVO-0048-C`. Scope : surfaces mobiles compagnon downstream du desktop, read-first d'abord, sans contourner les contrats de pairing et de securite.
```

#### EVO-0049

```markdown
Travaille uniquement sur `EVO-0049-A`, puis `EVO-0049-B`, puis `EVO-0049-C`. Scope : pairing, auth, audit, replay protection, revocation, ack/retry, et traçabilite complete des commandes distantes sensibles. Pas de token brut non gouverne.
```

### Main game-track prompts

#### EVO-0050

```markdown
Travaille uniquement sur `EVO-0050-A`, puis `EVO-0050-B`, puis `EVO-0050-C`, puis `EVO-0050-E`. Scope : scaffold `game/`, runtime bootstrap, bridge backend, launcher local honnête, scenes shell minimales et validations smoke. Garde la portee bornee : pas encore de gameplay complet d'ecran metier.
```

#### EVO-0051

```markdown
Travaille uniquement sur `EVO-0051-A`, puis `EVO-0051-B`, puis `EVO-0051-C`, puis `EVO-0051-E`. Scope : design system Godot, HUD, panels, cards, bars/rings/KPI, theme et widgets coeur. Exige des validations de lisibilite et de resize, pas seulement des nodes qui existent.
```

#### EVO-0052

```markdown
Travaille uniquement sur `EVO-0052-A`, puis `EVO-0052-B`, puis `EVO-0052-C`, puis `EVO-0052-E`. Scope : navigation, routing, scene ownership, selected state, alert state, live state, et drill-down coherence. La validation doit prouver qu'un humain comprend ou il est et ce qui a change.
```

#### EVO-0053

```markdown
Travaille uniquement sur `EVO-0053-A`, puis `EVO-0053-B`, puis `EVO-0053-C`, puis `EVO-0053-D`, puis `EVO-0053-E`. Scope : scene QG, boucle de commandement principale, panneaux de campagnes, journal vivant, alertes elite/interview, et feedback visuel de vie de salle. Inclure validation visuelle de l'etat urgent, de l'etat actif, et de la lisibilite apres resize.
```

#### EVO-0054

```markdown
Travaille uniquement sur `EVO-0054-A`, puis `EVO-0054-B`, puis `EVO-0054-C`, puis `EVO-0054-D`, puis `EVO-0054-E`. Scope : carte monde, scanner, regions, hubs, routes, details regionaux, signaux de couverture et densite. Inclure interactions visibles et captures golden des etats selectionnes/actifs.
```

#### EVO-0055

```markdown
Travaille uniquement sur `EVO-0055-A`, puis `EVO-0055-B`, puis `EVO-0055-C`, puis `EVO-0055-D`, puis `EVO-0055-E`. Scope : quetes/opportunites, filtres, cartes de rarete/priorite, details selectionnes, bridge vers dossier entreprise. La validation doit prouver qu'une opportunite selectionnee, urgente ou rare se distingue clairement pour un humain.
```

#### EVO-0056

```markdown
Travaille uniquement sur `EVO-0056-A`, puis `EVO-0056-B`, puis `EVO-0056-C`, puis `EVO-0056-D`, puis `EVO-0056-E`. Scope : Forge, variants de build documentaire, ATS visibility, queue/compile, et composition de salle. La validation doit couvrir les etats queued/active/compiled et leurs differences visibles.
```

#### EVO-0057

```markdown
Travaille uniquement sur `EVO-0057-A`, puis `EVO-0057-B`, puis `EVO-0057-C`, puis `EVO-0057-D`, puis `EVO-0057-E`. Scope : Campagnes, cartes de campagne, vagues, intensite, personnalisation, activations de sources, et visibilite active/planned/blocked. Inclure replays d'interaction pour lancement de vague et changement d'etat de campagne.
```

#### EVO-0058

```markdown
Travaille uniquement sur `EVO-0058-A`, puis `EVO-0058-B`, puis `EVO-0058-C`, puis `EVO-0058-D`, puis `EVO-0058-E`. Scope : Journal, timeline d'evenements, unread/read, severite, signaux et alertes. Inclure captures deterministes montrant l'arrivee d'un nouvel evenement et la difference routine/critique.
```

#### EVO-0059

```markdown
Travaille uniquement sur `EVO-0059-A`, puis `EVO-0059-B`, puis `EVO-0059-C`, puis `EVO-0059-D`, puis `EVO-0059-E`. Scope : Arène d'entretien, prompts/reponses, recruteur, prep score, feedback, drills et timer. Inclure validation visible des differences entre bonne, moyenne et mauvaise reponse.
```

#### EVO-0060

```markdown
Travaille uniquement sur `EVO-0060-A`, puis `EVO-0060-B`, puis `EVO-0060-C`, puis `EVO-0060-D`, puis `EVO-0060-E`. Scope : Laboratoire, graphes de doctrines, presets, seuils, autonomie, et etats lock/unlock/select/active. La validation doit prouver qu'un humain distingue ces etats sans lire des structures brutes de donnees.
```

#### EVO-0061

```markdown
Travaille uniquement sur `EVO-0061-A`, puis `EVO-0061-B`, puis `EVO-0061-C`, puis `EVO-0061-D`, puis `EVO-0061-E`. Scope : Profil/build candidat et pont avec l'onboarding. Inclure classes/specs, contraintes, badges, sliders, et lisibilite character-sheet. La validation doit prouver la comprehension visuelle du build a froid.
```

#### EVO-0062

```markdown
Travaille uniquement sur `EVO-0062-A`, puis `EVO-0062-B`, puis `EVO-0062-C`, puis `EVO-0062-D`, puis `EVO-0062-E`. Scope : Base des agents, vue multi-salles, staffing, room activity, et indicateurs localises. La validation doit montrer visiblement quelle salle est active, quelle salle est alertee, et quels agents sont assignes.
```

#### EVO-0063

```markdown
Travaille uniquement sur `EVO-0063-A`, puis `EVO-0063-B`, puis `EVO-0063-C`, puis `EVO-0063-D`, puis `EVO-0063-E`. Scope : import Godot, presets, atlas, animations, binding runtime, remplacement progressif des placeholders, et coherence entre batches assets et scenes. Ne te contente pas de copier des fichiers dans `game/assets/` ; prouve l'utilisation runtime.
```

#### EVO-0064

```markdown
Travaille uniquement sur `EVO-0064-A`, puis `EVO-0064-B`, puis `EVO-0064-C`, puis `EVO-0064-D`, puis `EVO-0064-E`. Scope : harness de capture deterministe, golden images, replays d'interaction, resize matrix, et assertions centrees sur ce qu'un humain voit. C'est un item central, pas du polish facultatif.
```

#### EVO-0065

```markdown
Travaille uniquement sur `EVO-0065-A`, puis `EVO-0065-B`, puis `EVO-0065-C`, puis `EVO-0065-E`. Scope : packaging desktop, launcher, diagnostics de demarrage, distribution locale, et contrat honnete de release. Pas de promesse d'installeur parfait si le chemin n'est pas encore valide.
```


#### INIT-0100

```markdown
Travaille uniquement sur `INIT-0100-A`, puis `INIT-0100-B`, puis `INIT-0100-C`. Scope : réparer l'autorité d'exécution du tracking, supprimer les doublons d'ID de trackers, documenter les collisions de branches héritées, interdire la réutilisation des branches parking historiques, ajouter la validation repo-native `scripts/validate_tracking_governance.py`, puis valider, mettre à jour le tracking, commit et push. N'ouvre aucun item produit.
```

## Phase 10 RPG Maker MZ UIUX prototype lane

### Usage

Ce document contient les prompts a integrer dans `docs/evolution/08_prompt_catalog.md` pour la voie RPG Maker MZ UI/UX. Il ne remplace pas le catalogue existant ; il ajoute une section a la fin.

### Guardrails globaux

Avant tout item `INIT-0102` a `INIT-0111`, Codex doit :

- lire `tracking/items/EVO-MASTER.md` ;
- lire `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md` ;
- lire `docs/evolution/17_phase10_rpg_maker_mz_interface_implementation_contract.md` ;
- lire `docs/evolution/15_phase10_fastjobcrawler_building_interaction_spec.md` si present ;
- lire `docs/api_reference.md` ou `api_reference.md` pour verifier les endpoints ;
- ne pas modifier le code produit avant un item explicitement implementation ;
- rester sur `dev` ;
- ne pas modifier `.github/copilot-instructions.md`.

### Prompts resumes

#### INIT-0102

```markdown
Travaille uniquement sur INIT-0102-A, puis INIT-0102-B, puis INIT-0102-C. Utilise Game Design Research, Game Design Architect, Game Mechanics Designer et le RPG Maker MZ MCP server comme contexte d'execution. Objectif : verrouiller le choix des skills et du MCP pour la voie RPG Maker MZ, sans implementer de jeu. Produis un skill map repo-native, un tableau item -> skills, et une liste d'interdictions anti-derapage.
```

#### INIT-0103

```markdown
Travaille uniquement sur INIT-0103-A, puis INIT-0103-B, puis INIT-0103-C. Utilise Game Mechanics Designer, Game Design Framework et Game Design Architect. Objectif : transformer les specs FastJobCrawler en blueprint d'interface jouable : mecanique espace/temps/objets/actions/regles/competence/chance, boucle centrale, canaux d'information et definition of done UX.
```

#### INIT-0104

```markdown
Travaille uniquement sur INIT-0104-A, puis INIT-0104-B, puis INIT-0104-C. Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Framework. Objectif : definir maps, scenes, pieces, decors, disposition, collisions, transitions et objets interactifs du batiment FastJobCrawler.
```

#### INIT-0105

```markdown
Travaille uniquement sur INIT-0105-A, puis INIT-0105-B, puis INIT-0105-C. Utilise Game Mechanics Designer, Game Design Framework et RPG Maker MZ MCP server. Objectif : definir personnages, PNJ, portraits, sprites, roles UX, micro-dialogues et contraintes anti-bavardage.
```

#### INIT-0106

```markdown
Travaille uniquement sur INIT-0106-A, puis INIT-0106-B, puis INIT-0106-C. Utilise Game Design Framework, 2D Game Development et Game Design Research. Objectif : definir HUD, menus, overlays, journal, notifications, consentements, erreurs, empty states et mobile/desktop readability.
```

#### INIT-0107

```markdown
Travaille uniquement sur INIT-0107-A, puis INIT-0107-B, puis INIT-0107-C. Utilise RPG Maker MZ MCP server, 2D Game Development et Game Design Research. Objectif : mapper les concepts API FastJobCrawler vers database RPG Maker MZ, switches, variables, common events, events maps et plugin JS sans hardcoder de faux etats.
```

#### INIT-0108

```markdown
Travaille uniquement sur INIT-0108-A, puis INIT-0108-B, puis INIT-0108-C. Utilise 2D Game Development et RPG Maker MZ MCP server. Objectif : verrouiller spritesheets, tilesets, collisions, hitboxes, animations, atlas, import rules et preview validation pour les employes de bureau et pieces FastJobCrawler.
```

#### INIT-0109

```markdown
Travaille uniquement sur INIT-0109-A, puis INIT-0109-B, puis INIT-0109-C, puis INIT-0109-D. Utilise RPG Maker MZ MCP server, 2D Game Development, Game Design Framework et Game Mechanics Designer. Objectif : implementer une verticale jouable QG -> Radar -> Quetes -> Forge -> Journal avec placeholders honnetes et bridge API stub/adaptateur, sans action externe non confirmee.
```

#### INIT-0110

```markdown
Travaille uniquement sur INIT-0110-A, puis INIT-0110-B, puis INIT-0110-C. Utilise Game Design Framework, 2D Game Development et Game Design Research. Objectif : creer validation visible : parcours testables, captures, checklist humaine, replay de navigation, erreurs, consentements, resize et lisibilite.
```

#### INIT-0111

```markdown
Travaille uniquement sur INIT-0111-A, puis INIT-0111-B, puis INIT-0111-C. Utilise Game Design Research et Game Design Architect. Objectif : comparer la voie RPG Maker MZ avec les contrats Godot existants, decider prototype-only ou engine pivot, documenter le cutover sans casser l'historique.
```
