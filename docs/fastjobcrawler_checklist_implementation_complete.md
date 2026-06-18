# FastJobCrawler — checklist d'implémentation complète

Document généré pour vérifier et implémenter le parcours utilisateur **chat-first agentique** de FastJobCrawler, en se basant sur le guide API/UI-UX uploadé : `fastjobcrawler_api_uiux_endpoints_expliques_20260609_125448 (2).md`.

Source technique prise en compte :

- Base API documentée : `http://127.0.0.1:8420/api/v1`.
- Temps réel documenté : `WEBSOCKET /ws`.
- Source de vérité : SQLite local.
- Google Sheets : projection/export uniquement, jamais source de vérité.
- Total extrait du guide : **141 endpoints/WebSocket**.
- Les endpoints listés dans ce document viennent du guide uploadé. Quand une fonctionnalité nécessaire n'a pas d'endpoint explicite dans le guide, elle est marquée comme **gap**, sans inventer de route.

---

---

## Audit code 2026-06-17

Statut issu d'une vérification du code courant, pas seulement du guide API. Les cases cochées ci-dessous sont validées par au moins une preuve dans `src/app`, `ui/src` ou `tests`.

Preuves principales vérifiées :

- Routes FastAPI réelles dans `src/app/server/routes/` : auth, assistant, onboarding, profile/CV, GitHub, sources/candidats, crawl, openings, companies/intelligence, qualification, CV documents, applications/send/followup, forms, workflow/runs, analytics, exports/admin Sheets, game, interview, WebSocket.
- UI React réelle dans `ui/src` : page chat assistant, widgets conversationnels, onboarding, import CV, préférences, sources/discovery, openings, companies, applications, forms, autopilot, exports, admin, analytics, interviews.
- Couches métier et persistance : SQLite comme source de vérité, tentatives d'envoi avec `application_send_attempts`, consentements/audit via `live_action_audit_log`, stockage GitHub/diplômes/preuves, workflow persistant multi-utilisateur.
- Tests présents : suites `test_server_*`, `test_*profile*`, `test_*github*`, `test_*workflow*`, `test_*applications_send*`, `test_*forms*`, `test_*interview*`, `test_*learning*`, `test_*admin*`, `test_*websocket*`.

Gaps confirmés à garder ouverts :

- Pas d'API serveur de conversation persistante complète ; le chat a des endpoints assistant et un cache local UI, mais pas de store conversationnel serveur avec résumé.
- Pas d'endpoints FastAPI dédiés `GET /api/v1/analytics/feedback`, `GET /api/v1/analytics/source-quality`, `GET /api/v1/analytics/workflow` ; des analytics proches existent sous d'autres routes.
- Pas d'endpoints anciens `PUT /api/v1/sheets/config`, `GET /api/v1/sheets/preview`, `POST /api/v1/sheets/sync`, `POST /api/v1/sheets/test` ; l'implémentation passe par `admin/sheets/*` et les workflows composites.
- Pas d'endpoint `GET /api/v1/exports/france-travail/csv` dans le routeur FastAPI courant.
- Le navigateur agent existe surtout comme harness/proof CLI (`app.applier.browser_agent`) et outils forms API ; il manque encore une session navigateur visible, pilotable et streamée par endpoint produit.
- La découverte d'entreprises pure hors CSV/offres existe partiellement via careers/source/evidence flows, mais pas encore comme parcours API produit dédié de prospection entreprise autonome.
- La validation fine des intitulés cibles reste portée par profil/onboarding/target profile, sans entité API dédiée `target-jobs`.

Gaps fermés depuis l'audit initial :

- Serveur MCP dédié présent : `src/app/server/mcp.py` monte `/mcp` via FastAPI-MCP, expose 93 opérations produit allowlistées, transmet seulement `Authorization`, `Idempotency-Key` et `X-Request-ID`, et exclut les routes admin/infra/game et les mutations opérateur sensibles.
- Génération CV/lettres corrigée : les chemins produit utilisent les skill packs `application_materials` avec `combined_v1`, preuves structurées et audit de claims avant rendu.

## 0. Règles de vérification

- [x] Ne pas ajouter d'endpoint au hasard : d'abord chercher dans le guide, puis dans le routeur FastAPI réel.
- [x] Quand un endpoint existe dans le guide, utiliser son nom exact.
- [x] Quand le besoin produit existe mais que l'endpoint n'est pas explicite dans le guide, noter `GAP_API` et décider : mapper vers un endpoint existant, créer une route, ou gérer via MCP côté agent.
- [x] Garder SQLite comme source de vérité.
- [x] Garder Google Sheets comme export/projection.
- [x] Rendre visibles toutes les actions sensibles : réseau externe, LLM, envoi e-mail, export de données personnelles, écriture Google Sheets.
- [ ] Toute route avec `dry_run`, `skip_llm`, `confirm`, `confirm_llm_usage` ou équivalent doit avoir une confirmation UI claire.
- [x] Le chat pilote le parcours ; les menus servent à inspecter, corriger, auditer, reprendre.
- [x] Les actions massives doivent être batch-first et exception-based, pas validation une par une.
- [x] Aucune candidature ne doit passer à `sent/envoyée` sans preuve exploitable.

---

## 1. Vue d'ensemble des domaines API présents dans le guide

| Domaine | Nombre |
|---|---:|
| Compte, connexion et droits | 6 |
| Comprendre le candidat | 16 |
| Découverte des sources | 21 |
| Collecte et lecture des offres | 2 |
| Entreprises et candidatures spontanées | 11 |
| Qualification et tri des opportunités | 6 |
| Génération des documents de candidature | 6 |
| Automatisation des candidatures | 12 |
| Suivi, relances et apprentissage | 3 |
| Workflow, file de traitement et reprise | 9 |
| Tableaux de bord | 7 |
| Exports, preuves et Google Sheets | 8 |
| Administration et santé système | 13 |
| Façade command center / jeu | 10 |
| Préparation entretien | 10 |
| Temps réel et états vivants | 1 |

---

## 2. Gaps structurels à vérifier avant implémentation

Ces points correspondent au parcours produit décidé, mais ne sont pas exposés explicitement comme endpoints dédiés dans le guide uploadé. Il ne faut pas inventer des routes dans la discussion : il faut vérifier le code, puis décider.

| Sujet | Décision à prendre |
|---|---|
| Chat agentique persistant | Le guide contient l'onboarding, le workflow et `/ws`, mais pas d'endpoint explicite de conversation persistante type `conversation/messages` ou `conversation/summary`. À vérifier dans le code hors guide ou à ajouter. |
| JourneyState fin et menus débloqués | Le guide contient `GET /api/v1/onboarding/progress`, `GET /api/v1/auth/onboarding` et les endpoints workflow, mais pas d'entité API explicitement nommée JourneyState/UnlockedMenus. À implémenter ou mapper proprement. |
| Serveur MCP | Le guide décrit une API FastAPI et `/ws`, mais pas de serveur MCP. À créer comme façade contrôlée vers les endpoints existants, sans inventer de routes FastAPI inutiles. |
| Navigateur agent visible | Le guide contient `POST /api/v1/forms/analyze`, `POST /api/v1/forms/fill-plan`, `GET /api/v1/forms/known`, mais pas d'endpoint explicite pour session navigateur visible, streaming de clics ou prise de main utilisateur. À vérifier/implémenter. |
| Connexion e-mail complète | Le guide contient l'envoi via `POST /api/v1/applications/{application_id}/send`, mais pas d'endpoint explicite de configuration OAuth/SMTP/IMAP. À vérifier/implémenter avant automatisation réelle. |
| Lecture/association automatique des réponses e-mail | Le guide contient feedback et suivi, mais pas d'endpoint explicite d'ingestion mailbox ou association message→candidature. À vérifier/implémenter. |
| RAG hybride | Le guide contient beaucoup d'objets métier et endpoints de lecture, mais pas d'endpoint explicite RAG/recherche sémantique. À créer si nécessaire, après modèle de données clair. |
| Recherche d'entreprises depuis le web hors import/sync | Le guide contient import, sync depuis offres, harvest/build/recrawl intelligence. Si le besoin est de découvrir de nouvelles entreprises sans offre et sans CSV, vérifier si cela passe par sources/harvest ou ajouter un flux dédié. |

---

## 3. Parcours global chat-first

### 3.1 Première connexion

- [x] Appeler `GET /api/v1/auth/me` au démarrage pour identifier l'utilisateur courant.
- [x] Appeler `GET /api/v1/auth/onboarding` pour connaître les étapes manquantes avant automatisation.
- [x] Appeler `GET /api/v1/onboarding/progress` pour reprendre l'état de construction du profil.
- [x] Si première connexion, afficher le chat immédiatement.
- [x] L'agent se présente brièvement.
- [x] L'agent explique qu'il peut : comprendre le candidat, trouver des sources, collecter offres et entreprises, qualifier, générer documents, envoyer/suivre, apprendre des résultats.
- [x] L'agent pose une seule première question : l'utilisateur a-t-il un CV ?
- [x] Afficher les choix :
  - [ ] `Oui, j'ai un CV`.
  - [ ] `Non, construis-le avec moi`.
  - [ ] `J'ai un CV incomplet`.
  - [ ] `Je veux d'abord expliquer mon objectif`.
- [ ] Enregistrer ce choix dans l'état d'onboarding/progression.
- [x] Débloquer uniquement les menus utiles, pas tout le produit.

Endpoints guide à utiliser/vérifier :

- [x] `GET /api/v1/auth/me`
- [x] `GET /api/v1/auth/onboarding`
- [x] `GET /api/v1/onboarding/progress`
- [x] `POST /api/v1/onboarding/step/{step}`
- [x] `PUT /api/v1/onboarding/complete`

### 3.2 Connexion suivante / reprise

- [x] Charger l'interface instantanément, sans attendre l'historique complet.
- [x] Charger le dernier état métier via `GET /api/v1/onboarding/progress` et/ou endpoints workflow.
- [x] Charger statut workflow via `GET /api/v1/workflow/status`.
- [x] Charger derniers runs via `GET /api/v1/workflow/runs/latest`.
- [x] Saluer personnellement l'utilisateur.
- [x] Afficher une card : `On en était là`.
- [x] Proposer :
  - [x] Reprendre.
  - [x] Voir le détail.
  - [x] Modifier l'objectif.
  - [x] Lancer une nouvelle campagne.
- [x] Ne pas relire tout l'historique conversationnel pour reconstruire l'état.
- [ ] GAP_API : si aucune API de conversation persistante n'existe dans le code, créer ou mapper une solution de messages récents + résumé conversationnel.

Endpoints guide à utiliser/vérifier :

- [x] `GET /api/v1/auth/me`
- [x] `GET /api/v1/onboarding/progress`
- [x] `GET /api/v1/workflow/status`
- [x] `GET /api/v1/workflow/runs/latest`
- [x] `GET /api/v1/workflow/runs`
- [x] `WEBSOCKET /ws`

---

## 4. Construction du profil candidat

### 4.1 Construction par discussion

- [x] Poser une seule question à la fois.
- [x] Ne jamais demander à l'utilisateur de raconter toute sa vie d'un coup.
- [x] Utiliser `POST /api/v1/onboarding/step/{step}` pour transformer les réponses libres en profil exploitable.
- [x] Afficher en retour les champs extraits.
- [x] Demander validation ou correction.
- [x] Stocker les réponses validées.
- [x] Ne pas bloquer tout le parcours pour une info non critique.
- [x] Utiliser `GET /api/v1/profile/skill-gaps` pour trouver les zones floues ou compétences absentes.
- [x] Mettre à jour le profil via `PUT /api/v1/profile`.
- [x] Garder `GET /api/v1/profile` comme lecture de référence côté UI préférences.

Checklist des informations à collecter progressivement :

- [x] Identité professionnelle.
- [x] Adresse e-mail.
- [x] Téléphone si nécessaire.
- [x] Ville actuelle.
- [x] Mobilité géographique.
- [x] Langues parlées.
- [ ] Niveau par langue.
- [x] Métier recherché.
- [ ] Métiers acceptables.
- [ ] Métiers refusés.
- [x] Expériences.
- [x] Formations.
- [x] Certifications.
- [x] Compétences techniques.
- [x] Compétences métier.
- [x] Outils utilisés.
- [x] Projets personnels.
- [x] Portfolio.
- [x] GitHub si pertinent.
- [x] LinkedIn si utile.
- [x] Contraintes personnelles.
- [ ] Disponibilité.
- [x] Salaire minimum.
- [ ] Type de contrat.
- [x] Remote / hybride / présentiel.
- [ ] Priorité : salaire, volume, vitesse, stabilité, remote, montée en compétence, urgence financière.

Endpoints guide à utiliser/vérifier :

- [x] `POST /api/v1/onboarding/step/{step}`
- [x] `GET /api/v1/profile`
- [x] `PUT /api/v1/profile`
- [x] `GET /api/v1/profile/skill-gaps`
- [x] `PUT /api/v1/onboarding/complete`

### 4.2 Import CV texte ou fichier

- [x] Si l'utilisateur a un CV fichier, utiliser `POST /api/v1/profile/import-cv-file`.
- [x] Si l'utilisateur colle le contenu texte, utiliser `POST /api/v1/profile/import-cv`.
- [x] Gérer preview avant extraction LLM.
- [x] Respecter `skip_llm` et `confirm=true` quand extraction LLM demandée.
- [x] Afficher clairement que l'extraction LLM est optionnelle et locale si c'est le cas.
- [x] Extraire et afficher :
  - [x] identité ;
  - [x] e-mail ;
  - [x] téléphone ;
  - [x] ville ;
  - [x] liens ;
  - [x] expériences ;
  - [x] formations ;
  - [x] compétences ;
  - [x] langues ;
  - [x] certifications ;
  - [x] projets ;
  - [x] intitulés de postes probables ;
  - [x] dates ;
  - [x] zones floues.
- [x] Prévoir une UI de validation de l'extraction.
- [x] Ne jamais écraser une donnée validée sans confirmation.
- [x] Sauvegarder le CV de référence via `PUT /api/v1/cv/profile`.
- [x] Lire le CV de référence via `GET /api/v1/cv/profile`.

Endpoints guide à utiliser/vérifier :

- [x] `POST /api/v1/profile/import-cv-file`
- [x] `POST /api/v1/profile/import-cv`
- [x] `GET /api/v1/cv/profile`
- [x] `PUT /api/v1/cv/profile`
- [x] `GET /api/v1/profile/skill-gaps`

---

## 5. GitHub et compétences prouvées

### 5.1 Détection GitHub

- [ ] Détecter lien GitHub dans le CV importé.
- [ ] Extraire username depuis l'URL GitHub si présent.
- [ ] Si le métier recherché implique code/data/IA/tech et que GitHub est absent, demander username.
- [ ] Ne pas demander GitHub pour les métiers où cela n'a pas de sens.
- [ ] Permettre `je n'ai pas de GitHub`.
- [ ] Permettre `passer cette étape`.
- [ ] Expliquer précisément pourquoi GitHub peut aider : compétences démontrées, preuves, projets, stack.
- [ ] Demander token seulement si nécessaire.

### 5.2 Token et extraction

- [x] Utiliser `PUT /api/v1/github/token` pour enregistrer username/token.
- [x] Masquer le token dans l'UI.
- [ ] Expliquer comment créer un token read-only.
- [ ] Ne jamais demander permissions d'écriture.
- [x] Ne jamais afficher le token après sauvegarde.
- [x] Utiliser `POST /api/v1/github/extract` pour lancer l'analyse.
- [x] Utiliser `GET /api/v1/github/status` pour suivre le job.
- [x] Utiliser `GET /api/v1/github/repos` pour afficher les dépôts analysés.
- [x] Utiliser `GET /api/v1/github/skills` pour afficher les compétences détectées.
- [ ] Streamer la progression dans le chat via `/ws` si disponible.
- [ ] Pendant l'analyse, occuper l'utilisateur avec validation CV/profil.
- [x] Lier chaque compétence à une preuve : repo, langage, topic, description, README, structure projet si disponible.
- [x] Distinguer compétence déclarée, enseignée et démontrée.
- [ ] Permettre masquer une compétence.
- [ ] Permettre exclure un repo.

Endpoints guide à utiliser/vérifier :

- [x] `PUT /api/v1/github/token`
- [x] `POST /api/v1/github/extract`
- [x] `GET /api/v1/github/status`
- [x] `GET /api/v1/github/repos`
- [x] `GET /api/v1/github/skills`
- [x] `WEBSOCKET /ws`

---

## 6. Formations, diplômes et compétences enseignées

- [x] Identifier les formations depuis CV/profil.
- [x] Utiliser `POST /api/v1/profile/research-diplomas` pour enrichir les compétences depuis les diplômes.
- [x] En dry-run, ne rien envoyer sur internet.
- [x] Avec `confirm=true`, rendre visible la recherche web et l'extraction LLM.
- [x] Chercher programmes officiels, référentiels et syllabi quand possible.
- [x] Stocker sources, date de consultation et niveau de confiance.
- [x] Extraire compétences enseignées.
- [x] Ne pas présenter une compétence comme maîtrisée uniquement parce qu'elle était dans un programme.
- [x] Utiliser les formations comme signal secondaire.
- [ ] Faire valider par l'utilisateur.
- [x] Ajouter les compétences utiles au profil et au matching.

Endpoint guide à utiliser/vérifier :

- [x] `POST /api/v1/profile/research-diplomas`

---

## 7. Postes cibles et préférences

### 7.1 Postes cibles

- [x] Analyser CV, expériences, GitHub, formations, préférences.
- [ ] Proposer des intitulés de postes compatibles.
- [ ] Proposer intitulé principal.
- [ ] Proposer intitulés proches.
- [ ] Proposer intitulés accessibles.
- [ ] Proposer intitulés ambitieux.
- [ ] Proposer variantes junior/confirmé/senior.
- [ ] Proposer synonymes français/anglais.
- [x] Fonctionner pour n'importe quel métier, pas seulement tech/data.
- [ ] Demander validation utilisateur.
- [ ] Permettre ajouter/supprimer/renommer/prioriser.
- [x] Utiliser tous les postes validés pour :
  - [x] recherche d'offres ;
  - [x] recherche d'entreprises ;
  - [x] candidatures spontanées ;
  - [x] génération documents.
- [ ] GAP_API : le guide ne montre pas d'endpoint explicite `target-jobs`. Vérifier si cette logique existe dans `profile`, `onboarding`, `workflow` ou `game`; sinon créer une entité/route propre.

Endpoints guide probablement liés :

- [x] `GET /api/v1/profile`
- [x] `PUT /api/v1/profile`
- [x] `POST /api/v1/onboarding/step/{step}`
- [x] `GET /api/v1/profile/skill-gaps`

### 7.2 Préférences de recherche

- [x] Zone présentiel.
- [x] Rayon autour d'une ville.
- [x] Zones hybrides acceptées.
- [x] Full remote accepté.
- [x] Full remote France.
- [x] Full remote Europe.
- [ ] Full remote monde selon langues parlées.
- [x] Langues parlées et niveau.
- [ ] Type de contrat.
- [x] Salaire minimum/souhaité.
- [ ] TJM si freelance.
- [ ] Critère prioritaire.
- [x] Contraintes personnelles.
- [ ] Disponibilité.
- [x] Exclusions.
- [x] Sauvegarder dans `PUT /api/v1/profile`.
- [x] Lire via `GET /api/v1/profile`.

Endpoints guide à utiliser/vérifier :

- [x] `GET /api/v1/profile`
- [x] `PUT /api/v1/profile`

---

## 8. Découverte des sources

### 8.1 Catalogue et readiness

- [x] Avoir un catalogue de sources.
- [x] Installer les sources connues avec `POST /api/v1/admin/sources/seed`.
- [x] Lister les sources via `GET /api/v1/sources`.
- [x] Voir une source via `GET /api/v1/sources/{source_id}`.
- [x] Ajouter une source via `POST /api/v1/sources`.
- [x] Modifier une source via `PUT /api/v1/sources/{source_id}`.
- [x] Activer/désactiver une source via `PATCH /api/v1/sources/{source_id}/status`.
- [x] Vérifier readiness avec `GET /api/v1/admin/sources/readiness`.
- [x] Afficher résumé catalogue via `GET /api/v1/admin/sources/catalog-summary`.
- [x] Afficher couverture via `GET /api/v1/admin/sources/coverage-report`.
- [x] Planifier crawl via `PUT /api/v1/sources/{source_id}/planning`.
- [x] Supprimer planning custom via `DELETE /api/v1/sources/{source_id}/planning`.

### 8.2 Découverte active et candidats sources

- [x] Lancer découverte active avec `POST /api/v1/admin/sources/discover-active`.
- [x] Rendre visible `confirm_llm_usage=true`.
- [x] Lancer extension de registre avec `POST /api/v1/admin/sources/expand-registry`.
- [x] Lancer moisson de liens avec `POST /api/v1/admin/sources/harvest-discovery`.
- [x] Lister candidats sources avec `GET /api/v1/candidates`.
- [x] Voir une source candidate avec `GET /api/v1/candidates/{candidate_id}`.
- [x] Revoir accepter/rejeter avec `PATCH /api/v1/candidates/{candidate_id}/review`.
- [x] Promouvoir une source candidate avec `POST /api/v1/candidates/{candidate_id}/promote`.
- [x] Promouvoir en masse avec `POST /api/v1/candidates/bulk-promote`.
- [x] Toujours proposer dry-run pour les actions de masse.
- [x] Streamer les résultats dans le chat via `/ws`.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Découverte des sources")}

---

## 9. Double flux central : offres publiées ET entreprises pour candidatures spontanées

Ce point est critique : FastJobCrawler ne doit pas seulement chercher des offres. Il doit aussi chercher, enrichir et cibler des entreprises pertinentes même sans offre publiée.

### 9.1 Flux offres publiées

- [x] Crawler une source avec `POST /api/v1/sources/{source_id}/crawl`.
- [x] Lancer crawl filtré avec `POST /api/v1/admin/sources/crawl-run`.
- [x] Rendre visible l'option `enable_llm_extraction=true`.
- [x] Collecter les offres depuis les sources.
- [x] Lister les offres avec `GET /api/v1/openings`.
- [x] Voir une offre avec `GET /api/v1/openings/{opening_id}`.
- [x] Extraire ou stocker :
  - [x] titre original ;
  - [x] titre normalisé ;
  - [x] entreprise ;
  - [x] localisation ;
  - [x] remote/hybride/présentiel ;
  - [x] type de contrat ;
  - [x] salaire si disponible ;
  - [x] date de publication ;
  - [x] source ;
  - [x] URL ;
  - [x] description originale ;
  - [x] description lisible ;
  - [ ] compétences requises ;
  - [ ] compétences bonus ;
  - [ ] expérience demandée ;
  - [ ] diplôme demandé ;
  - [ ] langue de travail ;
  - [x] modalités de candidature ;
  - [x] contact si disponible ;
  - [x] statut ;
  - [x] score/relevance.
- [x] Ne pas inventer les informations absentes : afficher `non indiqué`.
- [x] Indexer les offres pour recherche et suivi.
- [x] Débloquer le menu Offres.

Endpoints guide à utiliser/vérifier :

- [x] `POST /api/v1/admin/sources/crawl-run`
- [x] `POST /api/v1/sources/{source_id}/crawl`
- [x] `GET /api/v1/openings`
- [x] `GET /api/v1/openings/{opening_id}`

### 9.2 Flux entreprises pour candidatures spontanées

- [ ] Chercher des entreprises pertinentes même sans offre publiée.
- [x] Importer des entreprises via `POST /api/v1/companies/import` si liste externe.
- [x] Synchroniser depuis les offres avec `POST /api/v1/companies/sync-from-openings`.
- [x] Lister les entreprises avec `GET /api/v1/companies`.
- [x] Voir une entreprise avec `GET /api/v1/companies/{company_id}`.
- [x] Modifier/compléter via `PUT /api/v1/companies/{company_id}`.
- [x] Récolter des preuves entreprise en lot avec `POST /api/v1/companies/batch/harvest-intelligence`.
- [x] Construire intelligence entreprise en lot avec `POST /api/v1/companies/batch/build-intelligence`.
- [x] Recollecter une entreprise avec `POST /api/v1/companies/{company_id}/recrawl`.
- [x] Lire intelligence avec `GET /api/v1/companies/{company_id}/intelligence`.
- [x] Lister offres d'une entreprise avec `GET /api/v1/companies/{company_id}/openings`.
- [x] Lister candidatures d'une entreprise avec `GET /api/v1/companies/{company_id}/applications`.
- [x] Stocker :
  - [x] nom ;
  - [x] domaine ;
  - [x] secteur ;
  - [x] ville/localisation ;
  - [x] ATS si détecté ;
  - [x] URL candidature spontanée ;
  - [x] e-mail de candidature spontanée ;
  - [x] page carrière ;
  - [x] page contact ;
  - [x] sources ;
  - [x] preuves ;
  - [x] scores ;
  - [x] notes ;
  - [x] intelligence entreprise ;
  - [x] signaux techniques ;
  - [x] pertinence ;
  - [x] angles de positionnement ;
  - [x] activité ;
  - [x] relation aux postes cibles ;
  - [x] raisons de candidater spontanément.
- [x] Ne jamais prétendre qu'une entreprise recrute sans preuve.
- [x] Marquer clairement `candidature spontanée`.
- [x] Débloquer le menu Entreprises.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Entreprises et candidatures spontanées")}

### 9.3 GAP à traiter pour la découverte entreprise pure

- [x] Le guide expose import, sync depuis offres, harvest/build/recrawl intelligence.
- [x] Vérifier si la découverte de nouvelles entreprises sans offre ni CSV passe par les sources/candidats.
- [ ] Si absent, concevoir une fonctionnalité dédiée de découverte d'entreprises, mais ne pas inventer son endpoint avant vérification routeur.
- [ ] Cette fonctionnalité devra produire des entreprises exploitables pour candidatures spontanées, pas seulement des fiches informatives.

---

## 10. Qualification et tri

- [x] Lister offres non triées via `GET /api/v1/qualification/queue`.
- [x] Lancer qualification via `POST /api/v1/qualification/run`.
- [x] Lister offres compatibles via `GET /api/v1/qualification/matched`.
- [x] Lister offres rejetées via `GET /api/v1/qualification/rejected`.
- [x] Afficher stats via `GET /api/v1/qualification/stats`.
- [x] Afficher résumé via `GET /api/v1/qualification/summary`.
- [x] Expliquer pourquoi une offre est acceptée/rejetée.
- [x] Afficher score et raisons.
- [x] Prendre en compte profil, compétences, postes cibles, préférences, contrat, localisation, remote, salaire, langue.
- [x] Ne pas cacher les offres rejetées : elles servent à corriger le profil/filtrage.
- [ ] Prévoir qualification des entreprises spontanées également, même si les endpoints existants semblent centrés sur les offres.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Qualification et tri des opportunités")}

---

## 11. Génération de documents

### 11.1 CV ciblés

- [x] Générer un CV adapté à une offre via `POST /api/v1/cv/generate`.
- [x] Lister les CV générés via `GET /api/v1/cv/documents`.
- [x] Ouvrir/télécharger PDF via `GET /api/v1/cv/documents/{cv_document_id}/pdf`.
- [x] Associer CV généré à l'offre ou la candidature.
- [ ] Prévoir CV ciblé pour entreprise spontanée si possible.
- [ ] Afficher différence avec CV source.
- [x] Ne pas inventer d'expérience.
- [x] Ne pas inventer de compétence.
- [x] Ne pas falsifier dates.
- [x] Adapter titre, résumé, ordre des compétences, mots-clés ATS.
- [x] Permettre prévisualisation dans le chat et dans le menu Documents.

### 11.2 Lettres et emails

- [x] Générer lettres et emails via `POST /api/v1/workflow/artifacts/generate-letters`.
- [x] Rendre visible `confirm_llm_usage=true`.
- [x] Convertir lettres en PDF via `POST /api/v1/workflow/artifacts/convert-letters-pdf`.
- [x] Enregistrer lettre finale d'une candidature via `PUT /api/v1/applications/{application_id}/letter`.
- [x] Adapter les lettres :
  - [x] à l'offre ;
  - [x] à l'entreprise ;
  - [x] aux preuves utilisateur ;
  - [x] à la candidature spontanée ;
  - [x] au canal e-mail/formulaire.
- [x] Éviter le ton générique.
- [x] Prévisualiser.
- [x] Permettre correction.
- [x] Associer chaque document à l'application.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Génération des documents de candidature")}

---

## 12. Automatisation des candidatures

### 12.1 Création et gestion des candidatures

- [x] Créer candidature via `POST /api/v1/applications`.
- [x] Permettre candidature ciblée depuis une offre.
- [x] Permettre candidature spontanée depuis une entreprise.
- [x] Éviter doublons.
- [x] Lister candidatures via `GET /api/v1/applications`.
- [x] Voir fiche candidature via `GET /api/v1/applications/{application_id}`.
- [x] Modifier suivi via `PATCH /api/v1/applications/{application_id}`.
- [x] Associer candidature à :
  - [x] entreprise ;
  - [x] offre si applicable ;
  - [x] CV ;
  - [x] lettre ;
  - [x] canal ;
  - [x] statut ;
  - [x] preuves ;
  - [x] dates ;
  - [x] relances ;
  - [x] réponses.

### 12.2 Envoi email

- [x] Préflight avec `POST /api/v1/applications/{application_id}/send?dry_run=true`.
- [x] Envoi réel seulement après confirmation.
- [x] Envoi réel via `POST /api/v1/applications/{application_id}/send`.
- [x] Afficher destinataire, sujet, corps, pièces jointes, risques.
- [x] Ne jamais envoyer sans consentement.
- [x] Ne jamais marquer envoyée sans preuve.
- [ ] GAP_API : vérifier endpoint de configuration SMTP/OAuth/IMAP, non explicite dans le guide.

### 12.3 Formulaires et navigateur agent

- [x] Analyser formulaire HTML via `POST /api/v1/forms/analyze`.
- [x] Préparer plan de remplissage via `POST /api/v1/forms/fill-plan`.
- [x] Lister formulaires connus via `GET /api/v1/forms/known`.
- [x] Afficher le plan avant automatisation.
- [ ] GAP_API : aucun endpoint explicite de navigateur visible/session/clics/prise de main dans le guide.
- [ ] Si à implémenter : prévoir streaming via `/ws`, masquage secrets, arrêt manuel, reprise agent, preuve de soumission.

### 12.4 Composite Sheets

- [x] Pour entreprise → candidature spontanée + Sheets : `POST /api/v1/workflow/composite/company-to-sheet`.
- [x] Pour offre → candidature + Sheets : `POST /api/v1/workflow/composite/opening-to-sheet`.
- [x] Rafraîchir projection Sheets : `POST /api/v1/workflow/composite/refresh-to-sheets`.
- [x] Rappeler dans l'UI que Sheets n'est pas source de vérité.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Automatisation des candidatures")}

---

## 13. Suivi, relances et apprentissage

- [x] Créer relance via `POST /api/v1/applications/{application_id}/followup`.
- [x] Lister feedbacks via `GET /api/v1/learning/feedback`.
- [x] Enregistrer feedback via `POST /api/v1/learning/feedback`.
- [x] Analyser feedbacks via `GET /api/v1/learning/feedback/summary`.
- [x] Stocker outcome : réponse, entretien, rejet, silence, bounce, autre.
- [x] Associer outcome à application, entreprise, offre, CV, message.
- [x] Prévoir feedback manuel utilisateur.
- [x] Prévoir apprentissage sur :
  - [x] canaux qui marchent ;
  - [x] templates qui marchent ;
  - [x] CV qui marchent ;
  - [x] types d'entreprises qui répondent ;
  - [x] types d'offres à prioriser.
- [ ] GAP_API : route explicite de génération LLM de relance non exposée directement ; le guide indique un module `followup.generator`, mais `POST /api/v1/applications/{application_id}/followup` ne l'appelle pas directement.
- [ ] GAP_API : ingestion automatique des réponses e-mail non explicite dans le guide.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Suivi, relances et apprentissage")}

---

## 14. Workflow, queue, pause/reprise

- [x] Démarrer workflow via `POST /api/v1/workflow/start`.
- [x] Stopper via `POST /api/v1/workflow/stop`.
- [x] Pause via `POST /api/v1/workflow/pause`.
- [x] Reprise via `POST /api/v1/workflow/resume`.
- [x] Exécuter une étape via `POST /api/v1/workflow/step`.
- [x] Lire statut via `GET /api/v1/workflow/status`.
- [x] Lister runs via `GET /api/v1/workflow/runs`.
- [x] Lire dernier run via `GET /api/v1/workflow/runs/latest`.
- [x] Lire un run via `GET /api/v1/workflow/runs/{workflow_run_id}`.
- [x] Afficher dry-run, budgets, consentements, mode demo/réel.
- [x] Afficher erreurs par étape.
- [x] Permettre reprise après crash.
- [x] Relier workflow au chat et au command center.
- [x] Streamer les événements via `/ws`.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Workflow, file de traitement et reprise")}

---

## 15. Dashboards et command center

### 15.1 Tableaux de bord

- [x] Afficher dashboard général via `GET /api/v1/dashboard`.
- [x] Afficher analytics discovery via `GET /api/v1/analytics/discovery`.
- [x] Afficher monitoring discovery via `GET /api/v1/analytics/discovery-monitoring`.
- [x] Afficher funnel via `GET /api/v1/analytics/funnel`.
- [ ] Afficher feedback via `GET /api/v1/analytics/feedback`.
- [ ] Afficher qualité sources via `GET /api/v1/analytics/source-quality`.
- [ ] Afficher workflow via `GET /api/v1/analytics/workflow`.
- [x] Ne pas remplacer le chat par le dashboard.
- [x] Les dashboards servent à inspecter et piloter.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Tableaux de bord")}

### 15.2 Command center / jeu

- [x] Mapper les commandes game vers les actions réelles.
- [x] Utiliser le command center pour piloter sans perdre l'audit.
- [ ] Afficher résultats dans le chat.
- [x] Ne pas masquer les actions sensibles derrière la couche jeu.
- [x] Vérifier chaque commande :
  - [x] build-drafts ;
  - [x] pause ;
  - [x] qualify ;
  - [ ] refresh ;
  - [x] resume ;
  - [ ] run ;
  - [ ] send ;
  - [ ] status ;
  - [ ] sync-sheets ;
  - [ ] telemetry.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Façade command center / jeu")}

---

## 16. Exports, preuves, Google Sheets

- [x] Exporter applications via `GET /api/v1/admin/exports/applications`.
- [x] Exporter shortlist applications via `GET /api/v1/admin/exports/applications/shortlist`.
- [x] Exporter shortlist entreprises via `GET /api/v1/admin/exports/companies/shortlist`.
- [ ] Exporter CSV France Travail via `GET /api/v1/exports/france-travail/csv`.
- [ ] Configurer Sheets via `PUT /api/v1/sheets/config`.
- [ ] Preview Sheets via `GET /api/v1/sheets/preview`.
- [ ] Synchroniser Sheets via `POST /api/v1/sheets/sync`.
- [ ] Tester Sheets via `POST /api/v1/sheets/test`.
- [x] Marquer clairement export de données personnelles.
- [x] Sheets ne remplace jamais SQLite.
- [x] Prévoir export de preuve d'activité complet.
- [x] Prévoir export par période.
- [x] Prévoir export candidatures, entreprises, offres, relances, réponses.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Exports, preuves et Google Sheets")}

---

## 17. Préparation entretien

- [x] Planifier entretien via `POST /api/v1/interview/schedule`.
- [x] Lister entretiens à venir via `GET /api/v1/interview/upcoming`.
- [x] Lire session entretien via `GET /api/v1/interview/{interview_session_id}`.
- [x] Lire brief entreprise via `GET /api/v1/interview/{interview_session_id}/company-brief`.
- [x] Préparer salaire via `POST /api/v1/interview/{interview_session_id}/salary-prep`.
- [x] Lire techniques via `GET /api/v1/interview/techniques`.
- [x] Lire technique détaillée via `GET /api/v1/interview/techniques/{technique_id}`.
- [x] Démarrer simulation via `POST /api/v1/interview/{interview_session_id}/simulate`.
- [x] Répondre en simulation via `POST /api/v1/interview/{interview_session_id}/simulate/respond`.
- [x] Lire feedback simulation via `GET /api/v1/interview/{interview_session_id}/simulate/feedback`.
- [x] Charger offre, entreprise, CV envoyé, lettre envoyée, échanges, profil, preuves.
- [x] Générer dossier entretien.
- [x] Générer questions probables.
- [x] Générer réponses conseillées.
- [x] Générer points faibles à préparer.
- [x] Générer questions à poser.
- [x] Générer pitch court.
- [x] Générer préparation négociation.
- [x] Débloquer menu Entretien.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Préparation entretien")}

---

## 18. Temps réel et événements vivants

- [x] Utiliser `WEBSOCKET /ws` pour pousser les événements en direct.
- [ ] Streamer :
  - [ ] analyse GitHub ;
  - [ ] recherche programmes formations ;
  - [x] découverte sources ;
  - [x] crawl sources ;
  - [x] extraction offres ;
  - [x] découverte entreprises ;
  - [x] enrichissement entreprises ;
  - [x] qualification ;
  - [x] génération documents ;
  - [x] workflow ;
  - [x] candidatures ;
  - [x] erreurs ;
  - [ ] menus débloqués ;
  - [ ] statuts longue durée.
- [x] Le chat doit afficher les actions longues sous forme utile, pas comme simple spinner.
- [x] Les événements doivent être reliés aux runs et à l'audit.
- [x] Les événements sensibles doivent mentionner réseau/LLM/email/export.

Endpoint guide à utiliser/vérifier :

- [x] `WEBSOCKET /ws`

---

## 19. Administration et santé système

- [x] Prévoir console admin pour beta.
- [x] Surveiller diagnostics.
- [x] Surveiller santé.
- [x] Surveiller feedback/bug reports.
- [ ] Surveiller migrations si exposées.
- [x] Ne pas exposer aux utilisateurs non-admin.
- [x] Masquer données sensibles.
- [x] Utiliser les endpoints admin existants avant d'en créer d'autres.

Endpoints guide à utiliser/vérifier :

{endpoint_list("Administration et santé système")}

---

## 20. MCP server

Le guide uploadé documente l'API FastAPI, pas le serveur MCP. Pour l'architecture décidée, MCP doit servir de façade agentique vers les routes existantes.

- [x] Créer un serveur MCP dédié.
- [x] Ne pas donner au LLM un accès brut à la base.
- [x] Ne pas donner au LLM un accès arbitraire au système de fichiers.
- [x] Mapper chaque tool MCP vers un endpoint FastAPI existant ou une action métier strictement validée.
- [x] Tools MCP à prévoir :
  - [x] auth/onboarding status ;
  - [x] profile read/update ;
  - [x] CV import/parse/validate ;
  - [x] GitHub token/extract/status/repos/skills ;
  - [x] diploma research ;
  - [x] source discovery/crawl/candidates ;
  - [x] openings list/detail ;
  - [x] companies list/import/enrich/intelligence ;
  - [x] qualification run/lists/stats ;
  - [x] CV generation/documents ;
  - [x] letters generation ;
  - [x] applications create/list/detail/update/send ;
  - [x] forms analyze/fill-plan ;
  - [x] workflow start/stop/pause/resume/status ;
  - [x] analytics/dashboard ;
  - [ ] exports/sheets ;
  - [x] interview schedule/brief/simulation ;
  - [ ] audit/log read.
- [x] Chaque tool doit valider ses arguments.
- [ ] Chaque tool doit journaliser l'appel.
- [x] Chaque tool doit renvoyer une réponse structurée et un résumé lisible pour le chat.
- [x] Chaque tool sensible doit vérifier consentement.
- [x] Chaque tool sensible doit permettre dry-run si l'endpoint le permet.
- [x] Ne pas exposer les endpoints admin à l'agent utilisateur standard sans droits.

---

## 21. UI chat et menus progressifs

### 21.1 Composants chat

- [ ] `CVUploadCard`
- [ ] `CVExtractionReview`
- [ ] `ProfileSummaryCard`
- [ ] `SkillGapCard`
- [ ] `GitHubConnectCard`
- [ ] `GitHubProgressCard`
- [ ] `GitHubSkillsPanel`
- [ ] `DiplomaResearchCard`
- [ ] `TargetJobValidationCard`
- [ ] `PreferencesWizardCard`
- [ ] `SourceDiscoveryStream`
- [ ] `SourceCandidateReviewCard`
- [ ] `OfferCard`
- [ ] `OfferDetailPanel`
- [ ] `CompanyCard`
- [ ] `CompanyIntelligencePanel`
- [ ] `MatchExplanationCard`
- [ ] `OptimizedCVPreview`
- [ ] `CoverLetterPreview`
- [ ] `ApplicationBatchPreview`
- [ ] `EmailSendPreflightCard`
- [ ] `FormFillPlanCard`
- [ ] `ApplicationProgressTimeline`
- [ ] `FollowUpCard`
- [ ] `ReplyDetectedCard`
- [ ] `InterviewPrepPanel`
- [ ] `WorkflowRunCard`
- [ ] `UnlockedMenuNotice`

### 21.2 Menus progressifs

- [x] Chat visible dès le départ.
- [x] Profil débloqué après début profil/CV.
- [x] CV débloqué après upload/import.
- [ ] Compétences débloqué après extraction CV/GitHub/formation.
- [ ] GitHub débloqué si pertinent.
- [ ] Formations débloqué si formations détectées.
- [ ] Postes cibles débloqué après suggestions.
- [x] Préférences débloqué après collecte.
- [x] Sources débloqué après découverte/seed.
- [x] Offres débloqué après premières offres.
- [x] Entreprises débloqué après premières entreprises.
- [x] Matching/Qualification débloqué après tri.
- [x] Documents débloqué après génération CV/lettres.
- [x] Campagnes débloqué après préparation batch.
- [x] Candidatures débloqué après création/envoi.
- [x] Suivi débloqué après premières candidatures.
- [x] Relances débloqué après premières relances.
- [x] Exports/Preuves débloqué après premières actions.
- [x] Entretien débloqué après réponse positive ou entretien planifié.
- [x] Admin seulement si rôle admin.

---

## 22. Sécurité et conformité produit

- [x] Authentifier toutes les routes sensibles.
- [x] Vérifier tenant isolation.
- [x] Protéger `/ws`.
- [x] Masquer tokens GitHub.
- [x] Masquer credentials e-mail.
- [x] Ne pas stocker secret en clair.
- [x] Révocation tokens.
- [ ] Suppression compte/données si prévu.
- [x] Export données personnelles.
- [x] Consentement avant réseau.
- [x] Consentement avant LLM.
- [x] Consentement avant e-mail.
- [x] Consentement avant Sheets.
- [ ] Consentement avant automatisation navigateur.
- [x] Protection prompt injection dans offres/pages web.
- [x] Validation stricte JSON LLM.
- [x] Nettoyage HTML formulaires.
- [x] Pas de statut envoyé sans preuve.
- [x] Pas de simulation présentée comme réelle.
- [x] Logs sans secrets.

---

## 23. Tests à écrire ou vérifier

Contrainte projet : utiliser `unittest`, pas `pytest`.

### 23.1 Tests parcours

- [x] Première connexion avec CV.
- [x] Première connexion sans CV.
- [x] Reprise utilisateur.
- [x] CV upload fichier.
- [x] CV collé en texte.
- [x] Extraction LLM confirmée.
- [x] Extraction sans LLM.
- [ ] GitHub détecté dans CV.
- [ ] GitHub demandé car métier tech.
- [ ] GitHub ignoré car métier non pertinent.
- [x] Recherche diplômes en dry-run.
- [x] Recherche diplômes confirmée.
- [x] Préférences sauvegardées.
- [x] Découverte sources.
- [x] Crawl source.
- [x] Collecte offres.
- [x] Import entreprises.
- [x] Sync entreprises depuis offres.
- [x] Harvest/build intelligence entreprise.
- [x] Qualification.
- [x] Génération CV.
- [x] Génération lettres.
- [x] Création candidature offre.
- [x] Création candidature spontanée.
- [x] Envoi dry-run.
- [x] Envoi réel bloqué sans consentement.
- [x] Form analyze/fill-plan.
- [x] Relance.
- [x] Feedback.
- [x] Préparation entretien.
- [x] Simulation entretien.

### 23.2 Tests sécurité

- [x] Route auth/me.
- [x] Session beta token affichée une seule fois.
- [x] Déconnexion.
- [x] Admin seulement pour endpoints admin.
- [x] WebSocket protégé.
- [x] Token GitHub jamais visible.
- [x] Secrets masqués dans logs.
- [x] Actions LLM nécessitent confirmation.
- [x] Actions réseau nécessitent confirmation.
- [x] Actions Sheets nécessitent consentement.
- [x] Envoi email nécessite consentement.
- [x] Prompt injection page offre.
- [x] Prompt injection page entreprise.
- [x] LLM JSON invalide.
- [x] Pas de statut envoyé sans preuve.

### 23.3 Tests API par domaine

- [x] Tester tous les endpoints de Compte/connexion.
- [x] Tester tous les endpoints Comprendre le candidat.
- [x] Tester tous les endpoints Découverte sources.
- [x] Tester tous les endpoints Collecte offres.
- [x] Tester tous les endpoints Entreprises/candidatures spontanées.
- [x] Tester tous les endpoints Qualification.
- [x] Tester tous les endpoints Documents.
- [x] Tester tous les endpoints Applications.
- [x] Tester tous les endpoints Learning.
- [x] Tester tous les endpoints Workflow.
- [x] Tester tous les endpoints Analytics.
- [x] Tester tous les endpoints Exports/Sheets.
- [x] Tester tous les endpoints Admin/health.
- [x] Tester tous les endpoints Game/command center.
- [x] Tester tous les endpoints Interview.
- [x] Tester `/ws`.

---

## 24. Endpoints avec vigilance LLM/confirmation

Ces endpoints sont ceux pour lesquels le guide signale explicitement un usage LLM, optionnel ou indirect, ou une confirmation associée.

| Endpoint | Point de vigilance LLM / action externe |
|---|---|
| `POST /api/v1/onboarding/step/{step}` | Oui: prompt par étape dans onboarding_reformulator; sortie JSON stricte, sans inventer de faits. |
| `POST /api/v1/profile/import-cv` | Optionnel: seulement si skip_llm=false et confirm=true; prompt CV JSON strict dans cv_importer. |
| `POST /api/v1/profile/import-cv-file` | Optionnel: seulement si skip_llm=false et confirm=true; prompt CV JSON strict dans cv_importer. |
| `POST /api/v1/profile/research-diplomas` | Oui en mode réel confirme: recherche web + extraction LLM de compétences. |
| `POST /api/v1/admin/sources/crawl-run` | Optionnel: enable_llm_extraction=true active classification/extraction d'offres par LLM depuis HTML. |
| `POST /api/v1/admin/sources/discover-active` | Oui avec confirm_llm_usage=true: génération de requêtes, reformulation et classification de sites. |
| `POST /api/v1/sources/{source_id}/crawl` | Optionnel: enable_llm_extraction=true active classification/extraction d'offres par LLM depuis HTML. |
| `POST /api/v1/companies/batch/build-intelligence` | Optionnel: skip_llm=false + confirm=true pour analyse entreprise par LLM. |
| `POST /api/v1/companies/{company_id}/recrawl` | Optionnel: skip_llm=false + confirm=true pour analyse entreprise par LLM. |
| `POST /api/v1/workflow/artifacts/generate-letters` | Oui: motivation_writer généré lettre et email avec prompts recruteur/headhunter, qwen3:8b par défaut. |
| `POST /api/v1/applications/{application_id}/followup` | Pas directement: la route crée la tentative; le module followup.generator contient le prompt LLM de relance mais n'est pas appelé ici. |


---

## 25. Annexe exhaustive des endpoints du guide

Cette annexe est volontairement longue : elle sert à éviter les routes inventées dans les specs, les prompts Copilot/Codex et les tickets.


### Compte, connexion et droits (6 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/auth/me` | Identifier l'utilisateur courant L'interface l'appelle au démarrage pour savoir qui est connecté, si la session est locale ou par token, si l'utilisateur est admin, et si l'automatisation est autorisée. |
| 2 | `GET /api/v1/auth/onboarding` | Connaitre les étapes manquantes avant automatisation À utiliser comme checklist: identité, profil, consentements, prochaine étape, et raison exacte si l'automatisation est bloquee. |
| 3 | `POST /api/v1/auth/sessions` | Créer un token de connexion beta Écran admin: générer un accès pour un utilisateur beta. Le token doit etre montre une seule fois et masque ensuite. |
| 4 | `DELETE /api/v1/auth/sessions/current` | Se déconnecter Bouton de déconnexion: invalide la session en cours. |
| 5 | `GET /api/v1/auth/users` | List beta users Endpoint utile à l'interface; voir données et conseils ci-dessous. |
| 6 | `POST /api/v1/auth/users` | Create beta user Endpoint utile à l'interface; voir données et conseils ci-dessous. |

### Comprendre le candidat (16 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/cv/profile` | Lire le CV de reference Écran CV builder: titre, résumé, expériences, formations, langues, certifications, projets. |
| 2 | `PUT /api/v1/cv/profile` | Sauvegarder le CV de reference Formulaire CV builder: l'utilisateur garde une base propre pour générer des variantes. |
| 3 | `POST /api/v1/github/extract` | Analyser les dépôts GitHub pour trouver des compétences prouvees Bouton 'analyser mon GitHub': lance un job en arriere-plan. |
| 4 | `GET /api/v1/github/repos` | Afficher les dépôts analyses Vue detaillee: dépôt, description, langages, topics, résumé, date. |
| 5 | `GET /api/v1/github/skills` | Afficher les compétences trouvees dans GitHub Tableau des compétences avec score et preuves. |
| 6 | `GET /api/v1/github/status` | Suivre l'extraction GitHub État du job: en attente, en cours, réussi ou échoué. |
| 7 | `PUT /api/v1/github/token` | Enregistrer les accès GitHub du candidat Écran integrations: saisir username et token pour analyser le portfolio. |
| 8 | `PUT /api/v1/onboarding/complete` | Valider que l'onboarding est termine Bouton final du parcours: confirme que le profil est suffisamment rempli pour passer à la suite. |
| 9 | `GET /api/v1/onboarding/progress` | Reprendre l'onboarding la ou l'utilisateur s'est arrêté Affiche les étapes deja faites, l'étape actuelle et un résumé du profil construit. |
| 10 | `POST /api/v1/onboarding/step/{step}` | Transformer des réponses libres en profil exploitable L'utilisateur repond avec ses mots. L'API retourne des champs propres que l'UI peut afficher, corriger et sauvegarder. |
| 11 | `GET /api/v1/profile` | Lire le profil de recherche Écran preferences: identité, zones visees, remote, salaire, compétences, exclusions, portfolio, LinkedIn. |
| 12 | `PUT /api/v1/profile` | Sauvegarder le profil de recherche Formulaire preferences candidat: l'utilisateur peut corriger son ciblage et ses contraintes. |
| 13 | `POST /api/v1/profile/import-cv` | Importer un CV collé en texte L'utilisateur collé le texte de son CV. En preview, rien n'est modifie; avec consentement, le profil est enrichi. |
| 14 | `POST /api/v1/profile/import-cv-file` | Importer un fichier CV Upload PDF/DOCX ou autre format convertible; l'UI peut d'abord afficher le texte converti avant de proposer l'extraction. |
| 15 | `POST /api/v1/profile/research-diplomas` | Enrichir les compétences depuis les diplômes Bouton avancé: vérifier ce qu'une formation implique comme compétences pour ne pas oublier des mots-cles utiles. |
| 16 | `GET /api/v1/profile/skill-gaps` | Voir ce qui manque dans le profil compétences Aide l'UI à proposer les prochaines questions: compétences absentes, zones floues ou profil incomplet. |

### Découverte des sources (21 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/admin/sources/catalog-summary` | Résumé du catalogue sources Widget admin: total, répartition, état global. |
| 2 | `GET /api/v1/admin/sources/coverage-report` | Mesurer la couverture de recherche Rapport: types de sources, pays, gaps de couverture. |
| 3 | `POST /api/v1/admin/sources/crawl-run` | Lancer un crawl sélectionné par filtrés Console crawl: choisir source/type/statut, limites, dry-run, confirmation réseau. |
| 4 | `POST /api/v1/admin/sources/discover-active` | Faire une découverte active assistee par LLM Mode agent: générer, rechercher et classer de nouveaux sites d'offres. |
| 5 | `POST /api/v1/admin/sources/expand-registry` | Découvrir plus de sources depuis les liens connus Exploration contrôlee à partir de sources existantes. |
| 6 | `POST /api/v1/admin/sources/harvest-discovery` | Moissonner des liens depuis URLs de depart Importer des seed URLs ou sources puis récolter les liens qui ressemblent à des sites emploi/carrieres. |
| 7 | `GET /api/v1/admin/sources/readiness` | Savoir si les sources sont exploitables Vue readiness: sources prêtes, manquantes ou mal configurees. |
| 8 | `POST /api/v1/admin/sources/seed` | Installer les sources connues de depart Remplir le catalogue initial. |
| 9 | `GET /api/v1/candidates` | Lister les sources candidates découvertes File de revue: domaines trouves par recherche/crawl, scores, raisons, statut de revue. |
| 10 | `POST /api/v1/candidates/bulk-promote` | Promouvoir plusieurs sources candidates Action par lot avec filtrés de confiance. Toujours proposer un dry-run. |
| 11 | `GET /api/v1/candidates/{candidate_id}` | Comprendre une source candidate Fiche d'un site trouve: pourquoi il semble utile, score, preuves, lien vers source promue si applicable. |
| 12 | `POST /api/v1/candidates/{candidate_id}/promote` | Transformer un candidat en vraie source Action de validation: le site passe dans le catalogue des sources crawlables. |
| 13 | `PATCH /api/v1/candidates/{candidate_id}/review` | Accepter ou rejeter une source candidate Boutons 'garder' / 'rejeter' avec note de revue. |
| 14 | `GET /api/v1/sources` | Lister le catalogue de sources d'offres Écran sources: job boards, sites carrieres, statut, rendement, parser, compteurs. |
| 15 | `POST /api/v1/sources` | Ajouter une source d'offres Formulaire source: nom, type, URL, mode d'accès, parser, statut. |
| 16 | `GET /api/v1/sources/{source_id}` | Voir une source precise Fiche source: configuration, compteurs, planning, historique de promotion. |
| 17 | `PUT /api/v1/sources/{source_id}` | Modifier une source d'offres Edition de la configuration source. |
| 18 | `POST /api/v1/sources/{source_id}/crawl` | Crawler une source maintenant Bouton 'scanner cette source'. UX: preview/dry-run, limites pages/liens, option LLM visible. |
| 19 | `DELETE /api/v1/sources/{source_id}/planning` | Supprimer le planning personnalise d'une source Bouton 'revenir au défaut'. |
| 20 | `PUT /api/v1/sources/{source_id}/planning` | Configurer la stratégie de crawl d'une source Écran planning: priorite, type de page cible, stratégie parser, pagination attendue, notes et todos. |
| 21 | `PATCH /api/v1/sources/{source_id}/status` | Changer le statut d'une source Toggle ou menu: active, pending, disabled, etc. |

### Collecte et lecture des offres (2 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/openings` | Lister les offres collectees Écran offres: recherche, filtrés remote/contrat/score/statut, pagination. |
| 2 | `GET /api/v1/openings/{opening_id}` | Voir une offre en detail Fiche offre: titre, URL, description, localisation, score, entreprise, nombre de candidatures. |

### Entreprises et candidatures spontanées (11 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/companies` | Lister les entreprises CRM entreprises: chercher, filtrér par score/intelligence, trier. |
| 2 | `POST /api/v1/companies/batch/build-intelligence` | Construire les analyses entreprise en lot Batch intelligence: traiter une ou plusieurs entreprises. |
| 3 | `POST /api/v1/companies/batch/harvest-intelligence` | Collecter des preuves entreprise en lot Batch réseau: visiter pages publiques pour alimenter l'intelligence. |
| 4 | `POST /api/v1/companies/import` | Importer une liste d'entreprises Import CSV transforme en JSON: charger des entreprises et eventuellement créer leurs sources carrieres. |
| 5 | `POST /api/v1/companies/sync-from-openings` | Compléter les domaines entreprise depuis les offres Action de nettoyage: déduire un domaine quand il manque. |
| 6 | `GET /api/v1/companies/{company_id}` | Voir une entreprise Fiche entreprise: domaine, secteur, ville, ATS, candidature spontanée, scores et notes. |
| 7 | `PUT /api/v1/companies/{company_id}` | Modifier une entreprise Edition CRM entreprise. |
| 8 | `GET /api/v1/companies/{company_id}/applications` | Lister les candidatures d'une entreprise Sous-onglet candidatures sur la fiche entreprise. |
| 9 | `GET /api/v1/companies/{company_id}/intelligence` | Lire l'intelligence entreprise Onglet analyse: activite, signaux techniques, pertinence, angles de positionnement. |
| 10 | `GET /api/v1/companies/{company_id}/openings` | Lister les offres d'une entreprise Sous-onglet offres sur la fiche entreprise. |
| 11 | `POST /api/v1/companies/{company_id}/recrawl` | Rafraîchir les preuves d'une entreprise Bouton 'mettre à jour l'analyse'. UX: dry-run, limites de pages, skip LLM. |

### Qualification et tri des opportunités (6 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/qualification/matched` | Voir les offres compatibles Colonne 'opportunités': offres qualifiees pour le profil. |
| 2 | `GET /api/v1/qualification/queue` | Voir les offres non triées Colonne 'à qualifier': offres découvertes mais pas encore acceptees/rejétées. |
| 3 | `GET /api/v1/qualification/rejected` | Voir les offres écartées Colonne 'rejetées': comprendre ce qui à été filtré. |
| 4 | `POST /api/v1/qualification/run` | Lancer le tri des offres selon le profil Bouton 'qualifier maintenant', avec option dry-run. |
| 5 | `GET /api/v1/qualification/stats` | Afficher des taux de qualification Dashboard qualité: taux de match, taux de rejet, profil configure ou non. |
| 6 | `GET /api/v1/qualification/summary` | Afficher un compteur simple de qualification Petits compteurs: total, découvertes, qualifiees, rejetées. |

### Génération des documents de candidature (6 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `PUT /api/v1/applications/{application_id}/letter` | Enregistrer la lettre d'une candidature Editeur de lettre: sauvegarder le texte final ou la version de message. |
| 2 | `GET /api/v1/cv/documents` | Lister les CV générés Bibliothèque des versions de CV, filtrable par offre, langue ou template. |
| 3 | `GET /api/v1/cv/documents/{cv_document_id}/pdf` | Afficher ou telecharger un CV en PDF Ouvre le PDF dans l'UI ou permet de le joindre à une candidature. |
| 4 | `POST /api/v1/cv/generate` | Générer un CV adapté à une offre Depuis une fiche offre, produit une version de CV ciblée que l'utilisateur peut relire ou joindre. |
| 5 | `POST /api/v1/workflow/artifacts/convert-letters-pdf` | Convertir les lettres en PDF Transformer les fichiers Markdown générés en PDF joignables. |
| 6 | `POST /api/v1/workflow/artifacts/generate-letters` | Générer lettres et emails de candidature Action batch: produire les documents pour les cibles en attente. |

### Automatisation des candidatures (12 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/applications` | Lister les candidatures Pipeline candidatures: brouillons, envoyées, relances, réponses. |
| 2 | `POST /api/v1/applications` | Créer une candidature Bouton depuis offre ou entreprise: candidature ciblée ou spontanée. |
| 3 | `GET /api/v1/applications/{application_id}` | Voir une candidature Fiche candidature: statut, canal, notes, dates, résultats. |
| 4 | `PATCH /api/v1/applications/{application_id}` | Mettre à jour le suivi candidature Changer statut, canal, date ou notes. |
| 5 | `POST /api/v1/applications/{application_id}/followup` | Créer une tentative de relance Bouton relancer: ajoute une relance et programme la prochaine date. |
| 6 | `POST /api/v1/applications/{application_id}/send` | Envoyer une candidature email ou faire le preflight dry_run=true vérifie destinataire/sujet/problemes; sans dry_run envoie via SMTP configure. |
| 7 | `POST /api/v1/forms/analyze` | Analyser un formulaire HTML Quand le navigateur capture une page de candidature, l'UI envoie le HTML pour comprendre les champs. |
| 8 | `POST /api/v1/forms/fill-plan` | Preparer un plan de remplissage de formulaire Afficher quoi mettre dans chaque champ avant automatisation. |
| 9 | `GET /api/v1/forms/known` | Lister les formulaires appris Bibliothèque des formulaires ATS deja analyses. |
| 10 | `POST /api/v1/workflow/composite/company-to-sheet` | Créer une candidature spontanée puis synchroniser Sheets Action composee pour entreprise: créer la candidature locale puis projétér vers Google Sheets. |
| 11 | `POST /api/v1/workflow/composite/opening-to-sheet` | Créer une candidature pour une offre puis synchroniser Sheets Action composee depuis une fiche offre. |
| 12 | `POST /api/v1/workflow/composite/refresh-to-sheets` | Rafraîchir les projections Sheets Bouton sync: pousser offres et candidatures vers Sheets. |

### Suivi, relances et apprentissage (3 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/learning/feedback` | Lister les retours de candidatures Historique filtré des outcomes. |
| 2 | `POST /api/v1/learning/feedback` | Enregistrer un retour de candidature Formulaire outcome: réponse, entretien, rejet, score, preuves. |
| 3 | `GET /api/v1/learning/feedback/summary` | Analyser les retours de candidature Tableau: quels canaux, CV ou templates marchent le mieux. |

### Workflow, file de traitement et reprise (9 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `POST /api/v1/workflow/pause` | Mettre le workflow en pause Bouton pause dans la console. |
| 2 | `POST /api/v1/workflow/resume` | Reprendre le workflow Bouton reprise avec nouveaux budgets si besoin. |
| 3 | `GET /api/v1/workflow/runs` | Lister l'historique des exécutions Journal des runs: statut, durée, dry-run, erreur. |
| 4 | `GET /api/v1/workflow/runs/latest` | Voir le dernier run en detail Panneau dernière execution: étapes, statuts, résumé. |
| 5 | `GET /api/v1/workflow/runs/{workflow_run_id}` | Voir un run precis Debug/reprise: comprendre une execution passee. |
| 6 | `POST /api/v1/workflow/start` | Démarrer le workflow automatique Bouton start: lancer une session une fois ou en boucle avec budgets. |
| 7 | `GET /api/v1/workflow/status` | Savoir si le moteur tourne Header ou console: idle/running/stopping, PID, étape en cours, stop demande. |
| 8 | `POST /api/v1/workflow/step` | Executer une seule étape du workflow Boutons experts: crawl, qualification, génération, etc. unitairement. |
| 9 | `POST /api/v1/workflow/stop` | Arrétér le workflow Bouton stop: demande l'arrêt du worker. |

### Tableaux de bord (7 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/analytics/discovery` | Analyser discovery Graphique ou KPI pour comprendre la performance du produit. |
| 2 | `GET /api/v1/analytics/discovery-monitoring` | Analyser discovery-monitoring Graphique ou KPI pour comprendre la performance du produit. |
| 3 | `GET /api/v1/analytics/funnel` | Analyser funnel Graphique ou KPI pour comprendre la performance du produit. |
| 4 | `GET /api/v1/analytics/machine` | Analyser machine Graphique ou KPI pour comprendre la performance du produit. |
| 5 | `GET /api/v1/analytics/pipeline` | Analyser pipeline Graphique ou KPI pour comprendre la performance du produit. |
| 6 | `GET /api/v1/analytics/sources` | Analyser sources Graphique ou KPI pour comprendre la performance du produit. |
| 7 | `GET /api/v1/dashboard` | Vue d'ensemble produit Page accueil: compteurs offres, qualifiees, candidatures, réponses, sources, derniers cycles. |

### Exports, preuves et Google Sheets (8 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/admin/exports/applications` | Exporter des données Telechargement JSON/CSV pour audit, revue ou reporting. |
| 2 | `GET /api/v1/admin/exports/applications/shortlist` | Exporter des données Telechargement JSON/CSV pour audit, revue ou reporting. |
| 3 | `GET /api/v1/admin/exports/companies/shortlist` | Exporter des données Telechargement JSON/CSV pour audit, revue ou reporting. |
| 4 | `GET /api/v1/admin/exports/openings` | Exporter des données Telechargement JSON/CSV pour audit, revue ou reporting. |
| 5 | `GET /api/v1/admin/reporting/master-tracker` | Exporter le master tracker Vue consolidee pour pilotage hors UI. |
| 6 | `POST /api/v1/admin/reporting/proof-pack` | Générer un dossier de preuves Pack pour audit/debug: JSON/CSV filtrés. |
| 7 | `POST /api/v1/admin/sheets/init` | Synchroniser une projection Google Sheets Bouton sync vers applications, openings, companies ou master-tracker. |
| 8 | `POST /api/v1/admin/sheets/{projection}/sync` | Synchroniser une projection Google Sheets Bouton sync vers applications, openings, companies ou master-tracker. |

### Administration et santé système (13 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `GET /api/v1/admin/console/bug-reports` | Admin list bug reports Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 2 | `GET /api/v1/admin/console/diagnostics` | Admin diagnostics Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 3 | `GET /api/v1/admin/console/export-diagnostics` | Admin export diagnostics Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 4 | `GET /api/v1/admin/console/funnel` | Admin funnel metrics Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 5 | `GET /api/v1/admin/console/health` | Admin health Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 6 | `GET /api/v1/admin/console/users` | Admin list users Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 7 | `POST /api/v1/admin/console/users/{user_id}/disable` | Admin disable user Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 8 | `POST /api/v1/admin/console/users/{user_id}/enable` | Admin enable user Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 9 | `POST /api/v1/admin/console/users/{user_id}/revoke-sessions` | Admin revoke user sessions Console operateur pour surveiller la beta, les utilisateurs, les erreurs et les diagnostics. |
| 10 | `GET /api/v1/health` | Vérifier que l'API repond Health check pour UI, launcher ou monitoring. |
| 11 | `GET /api/v1/infra/topology` | Inspecter la capacité serveur complète Vue admin: inference, accelerateur, concurrence possible. |
| 12 | `GET /api/v1/infra/topology/brief` | Savoir si le serveur peut automatiser maintenant Petit check avant d'activer une action lourde. |
| 13 | `GET /api/v1/settings` | Lire la configuration visible du produit Page reglages: chemins, API, workflow par défaut, Sheets, Ollama, docs. |

### Façade command center / jeu (10 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `POST /api/v1/game/commands/build-drafts` | Commande command center: build-drafts Bouton d'action dans une UI immersive ou un tableau de contrôle. |
| 2 | `POST /api/v1/game/commands/pause` | Commande command center: pause Bouton d'action dans une UI immersive ou un tableau de contrôle. |
| 3 | `POST /api/v1/game/commands/qualify` | Commande command center: qualify Bouton d'action dans une UI immersive ou un tableau de contrôle. |
| 4 | `POST /api/v1/game/commands/resume` | Commande command center: résumé Bouton d'action dans une UI immersive ou un tableau de contrôle. |
| 5 | `POST /api/v1/game/commands/scan` | Commande command center: scan Bouton d'action dans une UI immersive ou un tableau de contrôle. |
| 6 | `GET /api/v1/game/consent` | Lire ou modifier les consentements command center Toggles automation, envoi réel, données réelles. |
| 7 | `PUT /api/v1/game/consent` | Lire ou modifier les consentements command center Toggles automation, envoi réel, données réelles. |
| 8 | `GET /api/v1/game/session` | Lire ou modifier la session command center Mode demo/reel, première ouverture, reset preferences. |
| 9 | `PUT /api/v1/game/session` | Lire ou modifier la session command center Mode demo/reel, première ouverture, reset preferences. |
| 10 | `GET /api/v1/game/state` | Snapshot lisible par le command center Un seul appel pour peupler la vue: joueur, machine, opportunités, candidatures, sources, alertes. |

### Préparation entretien (10 endpoints)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `POST /api/v1/interview/schedule` | Planifier un entretien Depuis une candidature/offre/entreprise, créer une session d'entretien. |
| 2 | `GET /api/v1/interview/techniques` | Consulter les techniques d'entretien Bibliothèque conseils et detail d'une methode. |
| 3 | `GET /api/v1/interview/techniques/{technique_id}` | Consulter les techniques d'entretien Bibliothèque conseils et detail d'une methode. |
| 4 | `GET /api/v1/interview/upcoming` | Lister les entretiens à venir Agenda entretiens. |
| 5 | `GET /api/v1/interview/{interview_session_id}` | Voir une session d'entretien Fiche entretien avec réponses de simulation. |
| 6 | `GET /api/v1/interview/{interview_session_id}/company-brief` | Preparer le brief entreprise Aide avant entretien: ce que fait l'entreprise, points à réténir. |
| 7 | `POST /api/v1/interview/{interview_session_id}/salary-prep` | Preparer la negociation salariale Écran préparation salaire. |
| 8 | `POST /api/v1/interview/{interview_session_id}/simulate` | Démarrer une simulation d'entretien Mode entrainement: première question, conseils, questions suivantes. |
| 9 | `GET /api/v1/interview/{interview_session_id}/simulate/feedback` | Obtenir le feedback de simulation Bilan apres simulation. |
| 10 | `POST /api/v1/interview/{interview_session_id}/simulate/respond` | Repondre à une question de simulation L'utilisateur saisit sa réponse et obtient la question suivante. |

### Temps réel et états vivants (1 endpoint)
| # | Endpoint | Rôle produit |
|---:|---|---|
| 1 | `WEBSOCKET /ws` |  |


---

## 26. Checklist finale de validation produit

- [x] L'utilisateur peut commencer sans connaître l'application.
- [x] L'utilisateur peut uploader un CV.
- [x] L'utilisateur peut construire son profil sans CV, une question à la fois.
- [x] L'utilisateur qui revient reprend vite sans chargement interminable.
- [x] Le profil combine CV, dialogue, GitHub, formations et préférences.
- [x] Les compétences ont des sources/preuves.
- [ ] Les postes cibles sont validés par l'utilisateur.
- [x] Les préférences sont claires.
- [x] Le système découvre des sources.
- [x] Le système collecte des offres.
- [x] Le système collecte/enrichit aussi des entreprises pour candidatures spontanées.
- [ ] Les offres et entreprises sont qualifiées.
- [x] Les CV et lettres sont générés et consultables.
- [x] Les candidatures peuvent être créées depuis offres et entreprises.
- [x] Les envois réels exigent consentement.
- [x] Les preuves sont stockées.
- [x] Le suivi et les relances fonctionnent.
- [x] Les réponses recruteurs sont enregistrables.
- [x] L'apprentissage sur feedbacks existe.
- [x] Les entretiens peuvent être préparés.
- [x] Le chat reste le cockpit central.
- [x] Les menus inspectent, corrigent et auditent.
- [x] Le WebSocket rend les tâches longues visibles.
- [x] Le MCP ne contourne pas l'API ni la sécurité.
- [x] SQLite reste source de vérité.
- [x] Sheets reste projection/export.
- [x] Aucun endpoint n'est cité dans la spec sans exister dans le guide ou avoir été marqué `GAP_API`.
