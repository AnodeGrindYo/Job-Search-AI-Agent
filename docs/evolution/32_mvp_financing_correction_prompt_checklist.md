# Checklist produit commercialisable - FastJob sans bullshit

Date: 2026-06-16

Sources:

- `AGENTS.md`
- `docs/evolution/29_local_ui_ux_user_journey_audit.md`
- `docs/evolution/30_local_ui_ux_correction_checklist.md`
- `docs/evolution/31_manual_human_ui_profile_audit.md`
- `tracking/items/EVO-MASTER.md`

## Position non negociable

FastJob doit devenir tres vite un produit commercialisable, pas une maquette,
pas une simulation, pas un jeu, pas une interface de demonstration remplie de
fixtures, pas un cockpit technique de recherche d'emploi manuelle.

La promesse produit est reelle:

`CV reel -> profil utilisateur isole -> mission confiee a l'agent -> prospection
reelle -> tri reel -> candidatures preparees reellement -> envois reels
uniquement si l'utilisateur les autorise explicitement`.

Il est interdit de remplacer une capacite produit par:

- une "simulation" presentee comme resultat;
- des fixtures presentees comme fonctionnement commercial;
- un succes vide;
- des compteurs inventes;
- une UI decorative qui masque une absence de backend;
- un parcours qui demande a l'utilisateur de chercher, filtrer, copier, scanner
  ou postuler a la main;
- une micro-slice qui repousse encore le chemin commercial critique sans livrer
  de valeur executable.

Les tests, fixtures et modes dev peuvent exister pour valider le code. Ils ne
sont jamais une preuve produit et ne doivent jamais etre le chemin utilisateur.

## Definition du produit finançable

FastJob est finançable uniquement si un utilisateur non technique peut, sans
terminal, sans SQL, sans configuration de sources et sans comprendre les outils
internes:

1. creer ou recevoir un compte;
2. se connecter;
3. fournir un CV reel;
4. obtenir un profil propre, isole et editable;
5. donner ses criteres et ses vrais refus en langage humain;
6. confier la mission a FastJob;
7. voir l'agent chercher sur de vraies sources ou expliquer le blocage reel;
8. voir des offres trouvees, triees et justifiees quand des sources reelles
   repondent;
9. voir des candidatures preparees avec contenu inspectable;
10. autoriser ou refuser les envois reels avec quotas, preview et audit log.

Rien ne doit etre envoye sans consentement explicite. Mais "controle" ne veut
pas dire "parcours factice": le produit doit pouvoir executer pour de vrai quand
les gates sont verts.

## Standard UI commercial

Le visuel n'est pas un detail secondaire. L'interface doit inspirer confiance
immediatement parce que le produit manipule CV, identite, candidatures et
autorisations d'envoi.

Exigences:

- pas d'emojis decoratifs;
- pas de textes marketing creux;
- pas d'AI slop;
- pas de cockpit operateur par defaut;
- pas de tables techniques dans le parcours principal;
- pas de layout casse mobile ou desktop;
- pas de donnees residuelles visibles;
- pas de "success" si rien d'utile n'a ete produit;
- pas de bouton ambigu entre preparation et envoi reel;
- chaque ecran doit avoir une action principale claire et utile.

Le standard de qualite visuelle est "montrable a un financeur et a un
premier client beta payant", pas "suffisant pour une demo interne".

## P0.0 - Gouvernance executable et branche propre

Pourquoi c'est urgent: on ne peut pas continuer a produire des corrections dans
des worktrees divergents ou des fichiers non suivis. Un produit commercialisable
demande une branche executable, committee, poussee, validable.

Comment corriger:

- Travailler sur la branche autorisee par le tracker, ou mettre explicitement le
  tracker a jour avant de changer de branche.
- Ne pas laisser de changements produits non suivis.
- Chaque correction qui compte doit etre committee, poussee et rattachee a un
  item.
- Les documents d'audit et de plan doivent vivre dans la branche qui sert a la
  suite, pas seulement dans un worktree local.

Definition of done:

- `git status --short --branch` est propre apres commit.
- Le tracker indique item, branche, commits et validation.
- `python dev.py validate` passe avant de declarer une correction prete.

Prompt:

```text
TARGET
Remettre la suite FastJob sur une branche executable, committee et poussee.

INSPECTION
Lire AGENTS.md, docs/development.md, docs/git_workflow.md,
tracking/items/EVO-MASTER.md, docs/evolution/31_manual_human_ui_profile_audit.md
et docs/evolution/32_mvp_financing_correction_prompt_checklist.md.

CHANGE PLAN
Verifier branche, tracker, worktree, fichiers non suivis et remote.
Corriger uniquement la gouvernance necessaire pour executer la suite sans ghost
work.

VALIDATION
git diff --check -- tracking docs
python scripts/validate_tracking_governance.py
```

## P0.1 - Comptes, sessions et isolation utilisateur sans faille

Pourquoi c'est urgent: si un compte cree n'existe pas au reload, ou si un
utilisateur voit le profil d'un autre, le produit est mort commercialement.

Comment corriger:

- Auditer toutes les routes qui ecrivent avec une connexion request-scoped.
- Committer explicitement toutes les mutations critiques.
- Scoper toutes les donnees personnelles au `current_user.id`.
- Interdire tout fallback implicite vers `user_id=1` pour un profil, un CV, une
  mission, une candidature, un consentement, un workspace ou un journal.
- Ajouter des regressions multi-utilisateurs qui echoueraient si deux profils se
  melangent.

Definition of done:

- Un admin cree un compte depuis l'UI, reload, le compte existe toujours.
- Un token cree pour ce compte permet `/auth/me`.
- Nadia, Marc et Lina ne voient jamais les CV/profils/candidatures des autres.
- Les tests couvrent l'isolation inter-requetes et inter-utilisateurs.

Prompt:

```text
TARGET
Rendre comptes, sessions, profil, CV, workspace et onboarding persistants et
strictement scopes au current_user.id.

INSPECTION
Lire src/app/server/dependencies.py, src/app/server/routes/auth.py,
src/app/server/routes/profile.py, src/app/server/routes/workspace.py,
src/app/server/routes/cv.py, src/app/qualification/profile.py,
src/app/cv_profile.py, src/app/profile/cv_importer.py, tests serveur existants.

CHANGE PLAN
Ajouter les commits DB manquants.
Propager current_user.id partout ou une donnee personnelle est lue/ecrite.
Ajouter au moins une regression deux utilisateurs.

VALIDATION
python -m unittest tests.test_server_auth tests.test_profile_enrichment_api tests.test_server_profile -v
python dev.py validate
```

## P0.2 - CV reel vers profil exploitable, sans blocage IA

Pourquoi c'est urgent: le CV est le point d'entree. Si l'utilisateur donne un
CV reel et que FastJob ne produit pas un profil exploitable, la promesse produit
n'existe pas.

Comment corriger:

- L'import fichier et texte doit creer une trace recuperable.
- La conversion doit produire soit du texte exploitable, soit une erreur claire
  avec action suivante.
- L'analyse IA enrichit, mais ne doit jamais etre le seul chemin.
- L'extraction deterministe doit recuperer au minimum identite, contact,
  competences detectables, experiences brutes, formation brute, langues quand
  presentes.
- Apres import, l'utilisateur voit une synthese propre et editable, pas un JSON,
  pas une table technique, pas une promesse vague.
- Les champs incertains doivent etre marques comme "a verifier", jamais inventes.

Definition of done:

- Un CV texte reel produit un profil exploitable.
- Un PDF texte reel produit un profil exploitable.
- Un CV mal converti conserve une trace et propose une continuation.
- Le profil reste associe au bon utilisateur apres reload.

Prompt:

```text
TARGET
Rendre le chemin CV reel -> profil exploitable robuste, persistant et
commercialisable.

INSPECTION
Lire ui/src/features/profile/CvImportPanel.tsx, ui/src/features/cv/CvPage.tsx,
ui/src/api/endpoints/profile.ts, src/app/server/routes/profile.py,
src/app/profile/cv_importer.py, tests/test_profile_cv_importer.py,
tests/test_profile_enrichment_api.py.

CHANGE PLAN
Corriger le declenchement UI de l'analyse.
Garantir un chemin sans IA qui persiste un profil exploitable.
Afficher une synthese propre des informations comprises et des champs a verifier.

VALIDATION
python -m unittest tests.test_profile_cv_importer tests.test_profile_enrichment_api -v
python dev.py validate
Recette navigateur avec au moins un CV texte et un PDF texte.
```

## P0.3 - Mission agent reelle, pas succes vide

Pourquoi c'est urgent: FastJob doit etre un agent de prospection, pas une page
avec un bouton. Une mission qui finit avec 0 partout et un toast de succes est
un mensonge produit.

Comment corriger:

- `Confier ma recherche a FastJob` doit creer une mission persistante.
- La mission doit construire une strategie depuis le profil: metiers, variantes
  de titres, lieux, remote, exclusions, volume cible, priorites, sources.
- La mission doit executer les collectes reelles disponibles dans le backend.
- Si une dependance manque, l'etat doit etre `blocked` avec cause precise et
  action corrective, jamais `success`.
- Le resultat doit distinguer clairement:
  - sources planifiees;
  - sources tentees;
  - sources echouees;
  - offres trouvees;
  - offres rejetees;
  - offres dedoublonnees;
  - offres retenues;
  - candidatures preparables.
- Aucun utilisateur ne doit saisir d'URL de job board dans le parcours normal.

Definition of done:

- Une mission produit un run persistant visible apres reload.
- Le run montre ce que l'agent a vraiment fait.
- Si rien n'est trouve, le produit explique la vraie cause et propose la
  prochaine action automatique.
- Le bouton ne peut pas afficher "termine" si aucune action utile n'a ete faite.

Prompt:

```text
TARGET
Brancher l'entree mission UI sur un vrai workflow agent persistant:
strategie profile-driven, collecte reelle disponible, resultats reels ou blocage
actionnable.

INSPECTION
Lire ui/src/features/autopilot, ui/src/features/assistant,
src/app/server/routes/workflow_composite.py, src/app/server/routes/game.py,
src/app/db/persistence/workflow_runs.py, src/app/sources/profile_query_builder.py,
src/app/sources/source_packs.py, src/app/workflow, tests workflow/game.

CHANGE PLAN
Remplacer tout succes vide par un etat persistant verifiable.
Executer les capacites backend reelles deja disponibles.
Afficher plan, progression, resultats et blocages en langage utilisateur.

VALIDATION
python -m unittest tests.test_server_game_commands tests.test_workflow_composite_api tests.test_workflow_persistent_runner -v
python dev.py validate
Recette navigateur: lancer une mission depuis un compte neuf avec profil importe.
```

## P0.4 - Offres reelles vers candidatures preparees reelles

Pourquoi c'est urgent: la valeur economique vient des candidatures preparees et
envoyables sous controle. Une liste d'offres n'est pas le produit.

Comment corriger:

- Les offres retenues par la mission doivent alimenter la generation de
  candidatures.
- Chaque candidature preparee doit contenir:
  - offre source;
  - raison du match;
  - points forts utilises;
  - risques ou manques;
  - message ou lettre;
  - statut clair;
  - blocages avant envoi si incomplet.
- Les placeholders doivent bloquer le statut "pret".
- Les candidatures doivent etre rattachees au bon utilisateur.
- Les fixtures ne peuvent servir qu'aux tests automatises, jamais comme resultat
  commercial.

Definition of done:

- Une mission avec offres reelles cree des candidatures preparees inspectables.
- Les candidatures survivent au reload.
- Les documents incomplets sont bloques.
- Un autre utilisateur ne voit rien.

Prompt:

```text
TARGET
Transformer les offres retenues par une mission reelle en candidatures preparees
inspectables, rattachees au bon utilisateur.

INSPECTION
Lire src/app/applier, src/app/application_materials,
src/app/db/persistence/applications.py, src/app/scoring, src/app/server/routes/applications.py,
ui/src/features/applications, tests applications/applier/materials.

CHANGE PLAN
Brancher mission -> offres retenues -> generation documents -> brouillons
persistes.
Bloquer placeholders et donnees insuffisantes.
Afficher les raisons de match et les blocages.

VALIDATION
python -m unittest tests.test_server_applications tests.test_applications_create_from_opening tests.test_application_materials_engine -v
python dev.py validate
```

## P0.5 - Envoi reel: consentement, quotas, preview, audit

Pourquoi c'est urgent: FastJob doit pouvoir travailler en volume, mais jamais
envoyer sans autorisation explicite. Le produit commercial doit prouver les
deux: capacite d'execution et controle strict.

Comment corriger:

- L'envoi reel est disponible uniquement si tous les gates sont verts:
  - utilisateur authentifie;
  - profil confirme;
  - offre source connue;
  - candidature complete;
  - aucun placeholder;
  - preview affichee;
  - quota choisi;
  - consentement explicite;
  - canal configure;
  - audit log pret.
- L'UI doit distinguer "prepare", "pret a envoyer", "envoye reel", "bloque".
- Chaque tentative doit creer un journal local lisible.
- Les volumes doivent etre parametrables sans valider chaque candidature une par
  une quand l'utilisateur a donne une autorisation de lot.

Definition of done:

- Impossible d'envoyer sans consentement explicite.
- Impossible d'envoyer un contenu incomplet.
- Un envoi reel autorise est journalise.
- Une autorisation de lot permet du volume sous quota, pas une validation
  micro-etape par micro-etape.

Prompt:

```text
TARGET
Verrouiller puis exposer l'envoi reel controle: consentement, quotas, preview,
audit log et execution par lot autorisee.

INSPECTION
Lire src/app/server/routes/applications.py, src/app/server/routes/followup.py,
src/app/applier/dispatcher.py, src/app/applier/sendability.py,
src/app/db/persistence/applications.py, ui/src/features/applications,
ui/src/features/settings, tests/test_server_applications_send.py,
tests/test_gdpr_and_launch_gates.py.

CHANGE PLAN
Centraliser les gates d'envoi reel.
Afficher les raisons de blocage et les previews.
Permettre l'execution par lot sous quota quand les gates sont verts.

VALIDATION
python -m unittest tests.test_server_applications_send tests.test_gdpr_and_launch_gates -v
python dev.py validate
Recette navigateur: tentative bloquee sans consentement, puis envoi autorise sur
un canal de test controle.
```

## P0.6 - UI commerciale impeccable sur le chemin critique

Pourquoi c'est urgent: un produit qui gere une recherche d'emploi vitale ne peut
pas avoir l'air d'un prototype confus. Le frontend doit respecter la gravite du
cas d'usage.

Comment corriger:

- Revoir chaque ecran du chemin critique:
  - accueil;
  - import CV;
  - profil;
  - mission agent;
  - resultats;
  - candidatures preparees;
  - consentement/envoi;
  - journal.
- Supprimer tout texte fake, decoratif, emoji, marketing creux ou technique.
- Corriger responsive desktop/mobile.
- Garantir un seul CTA principal par etat.
- Cacher admin/sources/debug par defaut.
- Montrer les etats vides, bloques et erreurs sans mensonge.

Definition of done:

- Le parcours est montrable sans excuses a un financeur.
- Aucun ecran critique ne ressemble a une demo interne.
- Les etats vides ne mentent pas.
- Les actions dangereuses sont explicites et bloquees par defaut.

Prompt:

```text
TARGET
Faire une passe UI commerciale sur le chemin critique FastJob, sans emojis,
sans AI slop, sans cockpit technique, sans succes vide.

INSPECTION
Lire ui/src/app/routes.tsx, ui/src/features/assistant, ui/src/features/profile,
ui/src/features/cv, ui/src/features/autopilot, ui/src/features/applications,
ui/src/features/settings, docs/evolution/31_manual_human_ui_profile_audit.md.

CHANGE PLAN
Corriger les ecrans critiques en gardant les endpoints reels.
Verifier mobile et desktop.
Remplacer toute ambiguite preparation/envoi par des statuts explicites.

VALIDATION
python dev.py validate
Recette navigateur manuelle avec captures: compte neuf -> CV -> profil -> mission
-> resultats -> candidatures -> gates d'envoi.
```

## P1 - Matrice commerciale multi-profils

Pourquoi c'est important: le produit ne doit pas etre implicitement code pour
un seul profil tech/Toulouse. La promesse doit tenir pour plusieurs situations.

Profils de regression:

- operations manager;
- accountant / finance admin;
- data engineer;
- junior en urgence;
- reconversion;
- profil non-cadre;
- profil remote international.

Definition of done:

- Les strategies different selon le profil.
- Les offres et messages ne melangent pas les vocabulaires.
- Aucun fallback AI/Data/Toulouse n'apparait si le profil ne le demande pas.
- Les tests prouvent que la logique vient du profil actif.

## P1 - Recette commerciale reelle

Il faut une recette financeur sans terminal, sans fixtures comme preuve produit,
et sans mensonge.

Scenario:

1. creer/ouvrir un compte beta;
2. importer un CV reel anonymise;
3. verifier le profil;
4. confier une mission;
5. executer la prospection reelle disponible;
6. afficher resultats ou blocage reel;
7. preparer des candidatures sur offres reelles;
8. montrer preview, quota, consentement et audit;
9. si un canal de test est configure, faire un envoi reel controle;
10. sinon afficher exactement pourquoi l'envoi reel est bloque.

Definition of done:

- La recette tient en moins de 10 minutes.
- Aucun resultat n'est fake.
- Aucun envoi ne part sans autorisation.
- Le produit montre clairement la valeur economique: candidatures preparees et
  chemin vers envoi reel.

## Ordre d'execution

1. P0.0 gouvernance executable.
2. P0.1 comptes, sessions, isolation.
3. P0.2 CV reel -> profil exploitable.
4. P0.3 mission agent reelle.
5. P0.4 offres reelles -> candidatures preparees.
6. P0.5 envoi reel controle.
7. P0.6 UI commerciale impeccable.
8. P1 matrice multi-profils.
9. P1 recette commerciale reelle.

## Regle finale

Une correction est prioritaire seulement si elle rapproche directement FastJob
du chemin:

`CV reel -> profil isole -> mission reelle -> offres reelles -> candidatures
preparees -> envoi reel controle`.

Toute autre chose attend.

Pas de simulation comme objectif produit. Pas de fixtures comme preuve. Pas de
succes vide. Pas de donnees inventees. Pas de parcours manuel de job board. Pas
de UI slop. Pas de micro-slice qui repousse encore la valeur commerciale.
