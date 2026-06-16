# Checklist MVP financable - corrections FastJob

Date: 2026-06-16

Sources:

- `docs/evolution/29_local_ui_ux_user_journey_audit.md`
- `docs/evolution/30_local_ui_ux_correction_checklist.md`
- `docs/evolution/31_manual_human_ui_profile_audit.md`
- `tracking/items/EVO-MASTER.md`

Objectif: arriver vite a un MVP credible pour financement. Le MVP n'a pas besoin
de tout faire parfaitement, mais il doit prouver une chose sans tricher:

`un utilisateur donne un CV -> FastJob comprend un profil separe -> propose une
strategie -> cherche sans demander d'URL -> prepare des candidatures en
simulation -> l'utilisateur voit un resultat et garde le controle des envois`.

Tout ce qui ne sert pas ce chemin est secondaire.

## Definition stricte du MVP financable

- Un beta testeur peut creer/recevoir un compte et se connecter sans intervention
  manuelle en base.
- Les donnees d'un utilisateur ne sont jamais visibles par un autre utilisateur.
- Un CV texte ou PDF texte produit un profil minimal editable.
- Si l'IA locale ou la conversion CV echoue, l'utilisateur peut continuer sans
  erreur brute ni perte de donnees.
- L'utilisateur exprime metiers, lieux, remote, exclusions et volume en langage
  humain.
- FastJob genere une strategie de prospection sans demander d'URL.
- Une mission en simulation cree un run persistant avec resultat lisible.
- Le resultat montre soit des offres/candidatures preparees, soit une raison
  claire et une prochaine action automatique.
- Aucun envoi reel n'est possible sans consentement explicite et preuve visible.

## P0.0 - Remettre la branche et le tracker en etat executable

Pourquoi c'est urgent: le tracker autorise `dev`, mais la recette a ete faite sur
`feature/fastjob-frontend` avec beaucoup de fichiers non suivis. Sans hygiene,
chaque correction risque de se perdre ou de se melanger a des travaux fantomes.

Comment corriger:

- Revenir sur la branche autorisee par le tracker, ou mettre explicitement le
  tracker a jour si `feature/fastjob-frontend` devient la branche de correction.
- Integrer ou ignorer clairement les fichiers non suivis preexistants.
- Creer un item de tracking dedie au plan MVP, par exemple
  `INIT-0161-MVP-financing-critical-path`, ou rattacher chaque slice aux items
  existants `INIT-0152` a `INIT-0160`.
- Ne pas commencer les grosses corrections tant que l'item courant et la branche
  autorisee sont coherents.

Definition of done:

- `git status --short --branch` est compris et reporte.
- Le tracker indique clairement l'item et la branche utilises.
- Aucun fichier de recette `.tmp/` n'est versionne.
- Les prochains prompts ci-dessous peuvent etre executes un par un.

Prompt prochaine iteration:

```text
TARGET
Remettre la gouvernance d'execution en etat pour les corrections MVP FastJob.

INSPECTION
Lire AGENTS.md, docs/development.md, docs/git_workflow.md,
tracking/items/EVO-MASTER.md, docs/evolution/31_manual_human_ui_profile_audit.md
et ce fichier.

CHANGE PLAN
Verifier branche courante, tracker, fichiers non suivis et item autorise.
Proposer le plus petit ajustement de tracking necessaire pour executer les
corrections MVP sans ghost work.

CONSTRAINTS
Ne pas modifier le code produit dans cette passe.
Ne pas supprimer les fichiers non suivis sans instruction explicite.
Ne pas utiliser pytest.

VALIDATION
git diff --check -- tracking docs
python scripts/validate_tracking_governance.py si disponible.
```

## P0.1 - Corriger la persistence des mutations critiques

Pourquoi c'est urgent: l'UI admin retourne `201` a la creation de compte, mais le
compte n'est pas retrouve ensuite. Un MVP financeur ne peut pas dependre de
seed manuel en base.

Comment corriger:

- Auditer toutes les routes de mutation qui utilisent `get_db` et verifier si
  elles commitent explicitement ou passent par une transaction geree.
- Corriger au minimum:
  - `POST /auth/users`
  - `POST /auth/sessions`
  - `PUT /profile`
  - `POST /profile/import-cv`
  - `POST /profile/import-cv-file`
  - routes game/session/consent/commands utiles au parcours MVP.
- Ajouter un helper de transaction si le pattern existe deja, sinon faire des
  commits explicites bornes dans les routes concernees.
- Ajouter des tests `unittest` qui prouvent qu'une creation de compte puis une
  generation de cle fonctionnent dans deux requetes separees.

Definition of done:

- Depuis l'UI admin, un compte cree apparait dans la liste apres reload.
- La generation de cle pour ce compte fonctionne.
- Le compte peut se connecter avec cette cle.
- Les tests serveur couvrent la persistence inter-requetes.

Prompt prochaine iteration:

```text
TARGET
Corriger la persistence inter-requetes des mutations critiques auth/profile/game
pour que l'UI beta fonctionne sans seed manuel.

INSPECTION
Lire src/app/server/dependencies.py, src/app/server/routes/auth.py,
src/app/server/routes/profile.py, src/app/server/routes/game.py,
src/app/db/persistence/users.py, tests/test_server_auth.py et les tests serveur
existants autour profile/game.

CHANGE PLAN
Identifier les routes qui ecrivent sans commit.
Corriger uniquement les mutations necessaires au parcours MVP.
Ajouter des tests unittest prouvant creation utilisateur -> liste -> session
dans des requetes separees.

VALIDATION
python -m unittest tests.test_server_auth -v
python dev.py test si la passe touche des helpers partages.
```

## P0.2 - Scoper profil, CV, onboarding et workspace au user courant

Pourquoi c'est urgent: la recette prouve que Marc et Lina voient les donnees de
Nadia, et que les imports des trois CV s'accumulent dans `user_id=1`. C'est le
bloqueur confiance, privacy et beta numero un.

Comment corriger:

- Faire passer `current_user.id` dans toutes les routes de profil/CV/onboarding:
  - `GET /profile`
  - `PUT /profile`
  - `POST /profile/import-cv`
  - `POST /profile/import-cv-file`
  - `GET /auth/me` onboarding state
  - `GET /auth/onboarding`
  - workspace probe/reset
  - CV profile endpoints.
- Modifier les persistence helpers pour lire/ecrire par `user_id`, sans fallback
  implicite vers `1`.
- Interdire l'affichage d'un record dont le `user_id` ne correspond pas au
  token courant.
- Garder les catalogues globaux explicitement globaux, mais jamais les donnees
  personnelles.

Definition of done:

- Nadia importe son CV; Marc se connecte et voit un workspace vide.
- Marc importe son CV; Lina ne voit ni Nadia ni Marc.
- Une regression `unittest` couvre au moins deux utilisateurs et deux profils.
- Le gate workspace ne detecte que les donnees de l'utilisateur courant.

Prompt prochaine iteration:

```text
TARGET
Fermer le singleton profile: toutes les routes profile/CV/onboarding/workspace
doivent etre scopees au current_user.id.

INSPECTION
Lire src/app/server/routes/profile.py, src/app/server/routes/cv.py,
src/app/server/routes/auth.py, src/app/server/routes/workspace.py,
src/app/qualification/profile.py, src/app/cv_profile.py,
src/app/profile/cv_importer.py, tests/test_server_profile.py,
tests/test_server_cv_profile.py, tests/test_ownership_isolation.py.

CHANGE PLAN
Ajouter user_id aux appels de lecture/ecriture existants au lieu de creer une
nouvelle architecture.
Supprimer tout fallback implicite vers user_id=1 pour les donnees personnelles.
Ajouter une regression multi-utilisateur Nadia/Marc minimale.

VALIDATION
python -m unittest tests.test_server_profile tests.test_server_cv_profile tests.test_ownership_isolation -v
python dev.py test si des helpers partages changent.
```

## P0.3 - Corriger le chemin CV -> profil minimal utilisable

Pourquoi c'est urgent: c'est la premiere valeur percue. Si l'utilisateur donne
son CV et reste bloque en relecture, le produit est mort commercialement.

Comment corriger:

- Verifier pourquoi le bouton `Analyser et enrichir mon profil` ne declenche pas
  toujours `POST /profile/import-cv`.
- Separarer clairement trois etapes:
  1. `upload/paste`: convertir et sauvegarder un brouillon;
  2. `review`: texte editable;
  3. `persist`: creer un profil minimal, avec ou sans IA.
- Mettre `Continuer sans IA` visible des le preflight si le modele local est
  absent ou incertain.
- Ne jamais bloquer le profil minimal sur Ollama.
- Apres persistence, rediriger ou afficher une synthese: nom, role cible,
  competences, preferences detectees, champs manquants.

Definition of done:

- Un `.txt` CV produit un profil minimal sans IA.
- Un PDF texte produit une synthese editable.
- Un fichier illisible produit un message francais et garde une issue de secours.
- Apres reload, le profil reste associe au bon utilisateur.

Prompt prochaine iteration:

```text
TARGET
Rendre le chemin CV -> profil minimal robuste et actionnable depuis l'UI.

INSPECTION
Lire ui/src/features/profile/CvImportPanel.tsx, ui/src/features/cv/CvPage.tsx,
ui/src/api/endpoints/profile.ts, src/app/server/routes/profile.py,
src/app/profile/cv_importer.py, tests/test_profile_cv_importer.py,
tests/test_profile_cv_importer_skills.py, tests/test_server_profile.py.

CHANGE PLAN
Corriger le declenchement du bouton d'analyse.
Rendre le chemin degrade sans IA disponible et persistant.
Afficher une synthese de profil apres import.
Ajouter une regression serveur pour import texte degrade par utilisateur.

VALIDATION
python -m unittest tests.test_profile_cv_importer tests.test_server_profile -v
python dev.py validate avant de declarer pret.
```

## P0.4 - Faire produire une mission agent observable, meme sans collecte live

Pourquoi c'est urgent: le MVP financeur doit montrer que FastJob est un agent,
pas une facade. Une mission qui finit a 0 partout avec un toast de succes tue la
credibilite.

Comment corriger:

- Quand l'utilisateur clique `Confier ma recherche a FastJob`, creer toujours un
  `workflow_run` persistant.
- Generer un plan de prospection a partir du profil:
  - roles cibles;
  - lieux et remote;
  - exclusions;
  - familles de sources;
  - mots-cles et variantes;
  - volume cible;
  - actions suivantes.
- Si le backend de collecte live n'est pas disponible, retourner un etat
  `blocked` ou `simulation_plan_ready`, pas `success empty`.
- Afficher les compteurs: sources planifiees, sources testees, offres trouvees,
  rejetees, dedoublonnees, importees, brouillons preparables.
- Persister le resultat apres reload.

Definition of done:

- Une mission sur profil minimal produit un plan visible.
- Une mission sans source disponible explique le blocage et propose l'action
  suivante.
- Une mission avec fixtures/offres de test produit au moins quelques
  opportunites candidates et brouillons simulables.
- L'utilisateur ne saisit jamais une URL de job board dans le parcours normal.

Prompt prochaine iteration:

```text
TARGET
Remplacer le succes vide de l'auto-pilote par un vrai run agent persistant:
strategie, etat, compteurs, resultat ou blocage actionnable.

INSPECTION
Lire ui/src/features/autopilot/CommandCenterPanel.tsx,
ui/src/features/autopilot/CommandButtons.tsx,
ui/src/features/autopilot/RunsHistoryPanel.tsx,
src/app/server/routes/game.py, src/app/server/routes/workflow_composite.py,
src/app/db/persistence/workflow_runs.py, src/app/sources/profile_query_builder.py,
src/app/sources/source_packs.py, tests/test_workflow_composite_api.py,
tests/test_server_game_commands.py.

CHANGE PLAN
Creer ou reutiliser un run persistant pour la mission.
Retourner un plan et des compteurs meme en simulation.
Ne jamais afficher succes si aucune action utile n'a ete produite.
Ajouter tests unittest pour run visible et etat bloque/actionnable.

VALIDATION
python -m unittest tests.test_server_game_commands tests.test_workflow_composite_api -v
python dev.py validate avant de declarer pret.
```

## P0.5 - Preparer des candidatures simulables a partir d'offres fixtures

Pourquoi c'est urgent: pour financer, il faut une demo qui montre le resultat
economique concret: des candidatures preparees, pas seulement une promesse de
collecte.

Comment corriger:

- Ajouter un mode simulation avec fixtures d'offres realistes, clairement marque
  comme simulation.
- Pour chaque profil test (operations, accountant, data), fournir au moins 5 a
  10 offres candidates plausibles.
- Faire passer ces offres par le scoring/profile matching existant.
- Generer des brouillons de candidatures sans envoi reel:
  - CV cible ou resume d'adaptation;
  - lettre/message;
  - raison du match;
  - risques ou champs manquants;
  - statut `pret a verifier`, pas `sent`.
- Garder l'envoi reel hors scope tant que les consentements P0.6 ne sont pas
  verrouilles.

Definition of done:

- Apres une mission, l'utilisateur voit des candidatures preparees.
- Les brouillons sont lies au profil courant et disparaissent pour les autres
  utilisateurs.
- Les placeholders sont detectes et bloquent le statut `pret`.
- Une demo financeur peut montrer la chaine sans reseau live.

Prompt prochaine iteration:

```text
TARGET
Ajouter un chemin simulation MVP qui transforme des offres fixtures en
candidatures preparees inspectables par profil.

INSPECTION
Lire src/app/applier/queue.py, src/app/applier/letter_engine.py,
src/app/applier/candidate_generation_step.py si present,
src/app/db/persistence/applications.py, src/app/scoring/scorer.py,
ui/src/features/applications, tests/test_applier_candidate_generation_step.py,
tests/test_applications_create_from_opening.py, tests/test_server_applications.py.

CHANGE PLAN
Utiliser des fixtures d'offres marquees simulation.
Creer des brouillons par utilisateur, jamais d'envoi reel.
Afficher raison du match et controles manquants.
Ajouter tests multi-profils.

VALIDATION
python -m unittest tests.test_server_applications tests.test_applier_candidate_generation_step -v
python dev.py validate avant de declarer pret.
```

## P0.6 - Verrouiller consentement, quotas et preuve avant envoi reel

Pourquoi c'est urgent: le produit promet volume et controle. Il faut pouvoir
dire a un financeur: "on peut monter en volume, mais rien ne part sans preuve et
consentement".

Comment corriger:

- Garder la simulation active par defaut.
- Avant envoi reel, exiger:
  - profil confirme;
  - documents sans placeholders;
  - consentement `send_permission`;
  - quota de volume;
  - preview des messages;
  - journal d'audit local.
- Le bouton d'envoi reel doit etre absent ou desactive tant que ces gates ne
  sont pas verts.
- Ajouter un journal `ce qui a vraiment ete envoye`.

Definition of done:

- Impossible d'envoyer un brouillon incomplet.
- Impossible d'envoyer sans consentement explicite.
- Chaque tentative d'envoi est journalisee.
- L'UI distingue simulation, brouillon, pret, envoye reel.

Prompt prochaine iteration:

```text
TARGET
Verrouiller les gates d'envoi reel: consentement, quotas, placeholders,
preview et audit log.

INSPECTION
Lire src/app/server/routes/applications.py,
src/app/server/routes/followup.py, src/app/applier/dispatcher.py,
src/app/applier/sendability.py, src/app/db/persistence/applications.py,
ui/src/features/applications, ui/src/features/settings,
tests/test_server_applications_send.py, tests/test_gdpr_and_launch_gates.py.

CHANGE PLAN
Centraliser les gates avant toute action externe.
Afficher les raisons de blocage en UI.
Ajouter tests pour refus sans consentement, placeholders et quota.

VALIDATION
python -m unittest tests.test_server_applications_send tests.test_gdpr_and_launch_gates -v
python dev.py validate avant de declarer pret.
```

## P1 - Corriger la generisation stricte du produit

Pourquoi c'est important: FastJob ne doit pas redevenir un produit code pour un
profil data/Toulouse. Les trois profils de recette doivent rester dans la matrice
commerciale.

Comment corriger:

- Construire une matrice de regression avec:
  - operations manager;
  - accountant / finance admin;
  - data engineer;
  - profil junior fragile;
  - profil reconversion.
- Verifier que source strategy, scoring, messages et UI viennent du profil, pas
  de valeurs codees en dur.
- Ajouter des fixtures anonymes et reutilisables.

Definition of done:

- Les trois profils obtiennent des strategies differentes.
- Aucun profil ne recupere les mots-cles d'un autre.
- Aucun fallback Toulouse/AI/Data n'apparait si le profil ne le demande pas.

Prompt prochaine iteration:

```text
TARGET
Ajouter une matrice regression commerciale multi-profils sans fallback cache
Toulouse/AI/Data.

INSPECTION
Lire docs/evolution/31_manual_human_ui_profile_audit.md,
src/app/profile/target_profile.py, src/app/scoring/scorer.py,
src/app/sources/profile_query_builder.py, src/app/sources/source_packs.py,
tests/test_scorer_profile_driven.py, tests/test_source_selection.py.

CHANGE PLAN
Ajouter fixtures anonymes operations/accountant/data.
Tester strategie et scoring profile-driven.
Corriger les hardcodings trouves dans le scope.

VALIDATION
python -m unittest tests.test_scorer_profile_driven tests.test_source_selection -v
python dev.py validate avant de declarer pret.
```

## P1 - Demo financeur honnete

Pourquoi c'est important: il faut pouvoir montrer vite quelque chose qui cree de
la confiance, sans mentir sur le live scraping ni l'envoi reel.

Comment corriger:

- Ajouter un mode demo financeur explicitement marque.
- Scenario recommande:
  1. creation/connexion compte demo;
  2. import CV Lina ou Nadia;
  3. profil minimal;
  4. mission simulation;
  5. plan de prospection;
  6. offres candidates fixtures;
  7. candidatures preparees;
  8. preview avant envoi;
  9. journal "rien envoye".
- Ne jamais afficher de donnees personnelles prechargees sans bannieres demo.

Definition of done:

- Une demo de 5 minutes peut etre faite sans terminal.
- Le demo mode est marque partout.
- Le parcours ne necessite pas d'URL source, d'admin, de SQL ou de CLI.

Prompt prochaine iteration:

```text
TARGET
Construire une demo financeur honnete de 5 minutes couvrant CV -> profil ->
mission -> candidatures preparees en simulation.

INSPECTION
Lire demo/index.html, ui/src/app/routes.tsx, ui/src/features/assistant,
ui/src/features/autopilot, ui/src/features/applications,
docs/evolution/31_manual_human_ui_profile_audit.md.

CHANGE PLAN
Marquer clairement le mode demo.
Brancher le scenario sur les endpoints reels ou fixtures explicites.
Eviter toute donnee personnelle prechargee non marquee.

VALIDATION
python dev.py validate
Recette navigateur manuelle sur workspace neuf.
```

## P2 - Nettoyage UX et surfaces avancees

Pourquoi c'est moins urgent: utile pour la qualite, mais inutile si le parcours
MVP ne produit pas de resultats.

Comment corriger:

- Garder admin, sources, decouverte, exports, ATS HTML en mode avance/admin.
- Remplacer toute obligation de copier HTML par une analyse depuis URL ou un
  message "intervention manuelle requise".
- Continuer la passe microcopy anti-stress.
- Ajouter un editeur long pour les reponses chat.
- Nettoyer les textes restants sans reduire l'ambition de volume.

Definition of done:

- Le chemin normal ne montre aucune console technique.
- Le mode avance reste disponible pour inspection.
- L'utilisateur ne doit jamais faire le travail de prospection a la main.

## Ordre d'execution recommande

1. P0.0 gouvernance et branche.
2. P0.1 persistence mutations.
3. P0.2 isolation user_id.
4. P0.3 CV -> profil minimal.
5. P0.4 mission agent observable.
6. P0.5 candidatures preparees en simulation.
7. P0.6 consentement/envoi reel.
8. P1 matrice multi-profils.
9. P1 demo financeur.
10. P2 nettoyage UX.

## Regle de decision

Si une correction ne rapproche pas directement le produit du chemin
`CV -> profil -> mission -> resultats -> candidatures preparees`, elle attend.

Le produit peut etre imparfait visuellement. Il ne peut pas etre faux sur la
confiance, l'isolation, la persistence ou la production d'un resultat utile.
