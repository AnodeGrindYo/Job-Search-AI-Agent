# Recette manuelle UI multi-profils FastJob

Date: 2026-06-16

Portee: parcours humain via UI locale, avec rendu navigateur, clics, formulaires,
upload de CV et captures. Les appels directs a l'API n'ont pas ete utilises pour
les parcours candidats. Exception documentee: les comptes testeurs ont du etre
seedes en base apres constat que la creation de comptes par l'UI admin retourne
201 sans persister l'utilisateur.

Racine de recette: `.tmp/manual-ui-human-audit/`

Captures: `.tmp/manual-ui-human-audit/screens/`

## Profils testes

- Nadia Benali: Operations Manager, Toulouse/hybride, exclusions horaires de
  nuit et deplacements frequents.
- Marc Lefevre: Comptable general / RAF junior, Lyon, exclusions prospection
  commerciale pure et paie complexe.
- Lina Moreau: Data Engineer / Analytics Engineer, remote Europe, exclusions
  SSII mission non definie et astreintes lourdes.

CV crees:

- `.tmp/manual-ui-human-audit/inputs/cv_nadia_operations.txt`
- `.tmp/manual-ui-human-audit/inputs/cv_marc_accountant.txt`
- `.tmp/manual-ui-human-audit/inputs/cv_lina_data_engineer.txt`

## Parcours effectue

1. Demarrage d'une base locale isolee sous `.tmp/manual-ui-human-audit/runtime`.
2. Connexion operateur via l'ecran de login.
3. Tentative de creation des comptes beta depuis `Console admin`.
4. Connexion separee avec Nadia, Marc et Lina dans de nouveaux contextes
   navigateur.
5. Pour Nadia: accueil, import CV via l'ecran CV, inspection profil, auto-pilote
   et mission simulee.
6. Pour Marc: premiere connexion avant import, inspection du profil, import CV.
7. Pour Lina: premiere connexion avant import, inspection du profil, import CV,
   auto-pilote.
8. Verification mobile sur Marc, largeur 390 px.

## Constats critiques

### P0 - Creation de comptes UI non persistante

Dans la console admin, le bouton `Creer le compte` declenche bien une reponse
HTTP 201, mais le compte n'apparait pas ensuite et `Generer la cle` repond
`User not found`.

Impact: un operateur ne peut pas creer de comptes beta utilisables depuis l'UI.
Pour continuer la recette, les comptes candidats ont ete crees directement dans
la base isolee.

Capture: `04-admin-created-*.png`, `07-token-nadia-debug.png`.

### P0 - Isolation multi-utilisateur cassee

Marc et Lina, comptes censes vides, voient un gate `Ce workspace contient deja
des donnees : profil, CV` avant tout import personnel.

Apres confirmation, Marc voit le profil Nadia. Lina voit un profil melange:
competences operations, comptabilite et data dans le meme profil.

La base confirme que `user_profile` et `cv_profile` sont ecrits avec
`user_id=1`, alors que les comptes testeurs sont `user_id=3`, `4`, `5`.

Impact: impossible de faire confiance au produit en beta multi-compte. C'est
un risque de confidentialite et un blocage complet de la promesse produit.

Captures: `30-marc-first-login-before-confirm.png`,
`31-marc-profile-before-own-cv.png`, `40-lina-first-login.png`,
`41-lina-profile-before-own-cv.png`.

### P0 - Import CV et enrichissement pas clairement actionnables

Le choix de fichier fonctionne et mene a l'ecran de relecture. En revanche, le
bouton visible `Analyser et enrichir mon profil`, non desactive, n'a pas
declenche d'appel `/profile/import-cv` lors des clics UI observes.

Effet utilisateur: on peut se retrouver bloque a l'etape de relecture sans
comprendre comment finaliser le profil. Certaines donnees ont tout de meme ete
ajoutees au profil global au fil des essais, ce qui rend l'etat difficile a
expliquer.

Captures: `33-marc-cv-after-upload-wait.png`,
`36-marc-after-button-index-analyze.png`, `42-lina-review-ready.png`,
`43-lina-after-analyze-click.png`.

### P0 - Auto-pilote ne produit aucune valeur concrete

La mission `Confier ma recherche a FastJob` lance bien les commandes simulees
`scan`, `qualify`, `build-drafts` et affiche un toast de succes.

Mais le resultat reste:

- 0 opportunite candidate
- 0 offre totale
- 0 candidature preparee
- 0 source active
- machine revenue a `idle`

L'UI dit que FastJob cherchera largement et preparera les candidatures, mais le
parcours humain ne voit aucun plan de prospection, aucune source construite,
aucun lot, aucun resultat et aucune prochaine action operationnelle concrete.

Captures: `16-nadia-autopilot-before.png`,
`17-nadia-autopilot-after-mission.png`, `44-lina-autopilot-mixed-profile.png`.

## Constats UX favorables

- L'accueil est bien agent-first: `Importer mon CV` est l'action principale.
- Les surfaces admin et avancees sont cachees tant que le mode avance n'est pas
  active.
- La navigation principale utilisateur est lisible: Assistant, Auto-pilote,
  Offres trouvees, Candidatures, Profil, CV, Controle.
- Le mobile affiche une navigation basse simple et le panneau CV reste
  exploitable.
- Les envois reels sont presentes comme distincts de la simulation.

## Ecarts a la promesse produit

FastJob promet de prendre la charge mentale de recherche d'emploi. Dans cette
recette, l'utilisateur peut deposer un CV et cliquer sur une mission, mais
l'agent ne produit pas encore de valeur economique observable:

- pas de strategie de prospection generee par profil;
- pas de collecte visible;
- pas de tri exploitable;
- pas de candidatures preparees;
- pas de volume;
- pas de separation fiable entre utilisateurs.

Le probleme principal n'est pas cosmetique. Le parcours donne l'impression
d'une facade agentique au-dessus d'un moteur qui ne livre pas encore le chemin
`CV -> mission -> collecte -> tri -> candidatures preparees`.

## Corrections prioritaires

1. Corriger toutes les routes de mutation pour commit explicite ou transaction
   geree, puis couvrir la creation de compte UI par test `unittest`.
2. Scoper `GET/PUT /profile`, `import-cv`, `cv_profile`, `user_profile`,
   onboarding, game state et workspace probe au `current_user.id`.
3. Interdire l'affichage d'un profil si son `user_id` ne correspond pas a
   l'utilisateur connecte.
4. Corriger le bouton `Analyser et enrichir mon profil` pour declencher
   clairement l'action, afficher l'etat en cours, puis confirmer la persistence.
5. Faire produire a `Confier ma recherche a FastJob` un vrai run lisible:
   strategie, familles de sources, variantes de titres, zones, erreurs humaines,
   nombre d'offres trouvees, dedoublonnees, rejetees, importees, puis brouillons.
6. Remplacer le succes de mission vide par un etat bloque/actionnable si aucune
   source ou aucun backend de collecte n'est disponible.
7. Ajouter une regression commerciale multi-profils: operations, compta, data,
   avec comptes separes, imports separes, aucune fuite de donnees et mission
   simulee produisant au minimum un plan et un resultat persistant.

## Verdict

Non conforme a la promesse produit pour une beta humaine multi-profil.

Le parcours a une bonne intention UX, mais les deux fondations necessaires a la
confiance et a la valeur ne tiennent pas encore: isolation des donnees et moteur
agentique bout-en-bout.
