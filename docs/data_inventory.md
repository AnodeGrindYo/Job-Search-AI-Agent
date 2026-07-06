# Inventaire des informations recuperees par FastJob

Ce document decrit les donnees que FastJob peut collecter, deriver ou conserver
dans l'etat actuel du produit local-first. Il couvre les donnees saisies par
l'utilisateur, importees depuis ses documents ou comptes connectes, recuperees
sur des sources publiques, produites par les traitements d'enrichissement, et
enregistrees pour l'audit des actions.

La base SQLite locale reste la source de verite. Les projections externes
eventuelles, comme Google Sheets, ne sont pas considerees comme source primaire.

## 1. Informations recuperees sur l'utilisateur

### Compte, session et acces

- Identifiant interne utilisateur.
- Adresse e-mail du compte.
- Nom d'affichage.
- Statut du compte: actif, suspendu ou en attente.
- Role administrateur ou utilisateur standard.
- Type de compte, par exemple compte testeur.
- Dates de creation et de derniere mise a jour.
- Sessions API: libelle de session, date d'expiration, statut revoque ou non,
  date de creation.
- Hash du jeton de session. Le jeton brut n'est pas stocke en clair dans la
  table des sessions.

### Onboarding, consentements et preferences de mission

- Progression de l'onboarding: etape identite, etape profil, etape consentement.
- Donnees d'identite de l'assistant d'onboarding, par exemple nom d'affichage ou
  langue preferee.
- Profil cible compatible avec la recherche: roles vises, criteres, contraintes
  et preferences.
- Consentements explicites:
  - autorisation de crawling/scraping pour la recherche d'offres;
  - autorisation de stockage des donnees de CV;
  - autorisation d'envoi automatise de candidatures;
  - autorisation de telemetrie d'usage;
  - horodatage du consentement.
- Dates de debut et de completion du parcours d'onboarding.

### Identite, contact et profil candidat

- Prenom, nom, e-mail de contact, telephone, adresse.
- URL de portfolio.
- URL LinkedIn.
- Nom d'utilisateur GitHub.
- Zones de travail sur site acceptees.
- Niveau de teletravail souhaite ou accepte.
- Salaire minimum, salaire maximum et devise.
- Competences obligatoires.
- Competences souhaitees.
- Entreprises bloquees.
- Secteurs bloques.
- Mots-cles bloquants ou deal-breakers.

### CV, parcours, competences et reponses guidees

- Titre professionnel ou accroche.
- Resume de profil.
- Roles cibles.
- Competences principales.
- Experiences professionnelles structurees.
- Formations et diplomes.
- Langues.
- Certifications.
- Projets.
- Reponses guidees donnees pendant la construction du profil.
- Competences structurees extraites depuis le dialogue, le CV ou GitHub:
  nom de competence, categorie, source, annees d'experience, contexte,
  confiance et preuve eventuelle.
- Journal de dialogue de profil: question posee, reponse brute, faits extraits,
  identifiant de session et horodatage.
- Journal de recherche de formations/diplomes: diplome, ecole, URL explorees,
  competences extraites et statut.

### Documents de candidature generes ou importes

- Documents CV generes par utilisateur et par offre.
- Modele de CV, langue, statut et dates.
- Instantane du profil utilise au moment de la generation.
- Instantane de l'offre utilise au moment de la generation.
- Contenu structure du document.
- Score ATS, mots-cles ATS, mots-cles manquants et notes de generation.
- Lettres ou messages de candidature rattaches aux candidatures quand ils sont
  persistes.

### Donnees GitHub et portfolio technique

- Depot analyse: nom, nom complet, description, nombre d'etoiles, forks,
  langages, topics, competences detectees, resume, date du dernier push,
  indicateur fork ou non, date d'analyse.
- Competence GitHub detectee: nom, score, nombre de depots en preuve,
  preuves JSON, categorie, dates d'extraction et de mise a jour.
- Jetons GitHub ou autres secrets: stockes via le magasin de secrets par
  utilisateur avec valeur chiffree, algorithme et valeur masquee. Ils ne doivent
  pas etre conserves comme donnees ordinaires du profil ni retournes en clair
  par l'API ou la CLI.

## 2. Informations recuperees sur les offres

### Identification et provenance

- Identifiant interne de l'offre.
- Entreprise rattachee.
- Source rattachee.
- Titre brut tel que collecte.
- Titre normalise.
- URL de publication.
- URL canonique.
- Source de la description.
- Dates de publication, de premiere collecte et de derniere observation.

### Contenu de l'offre

- Localisation brute.
- Localisation normalisee.
- Type de travail a distance: sur site, hybride, remote, ou valeur disponible
  depuis la source.
- Type de contrat.
- Salaire brut textuel.
- Salaire minimum et maximum quand l'information est extractible.
- Description textuelle de l'offre.
- Indice de seniorite.

### Analyse, tri et etat produit

- Score de pertinence.
- Raisons de pertinence.
- Raisons de rejet.
- Statut de l'offre, par exemple decouverte, retenue, rejetee ou traitee selon
  les workflows existants.
- Date de tentative de generation de lettre.
- Nombre ou presence de candidatures rattachees selon les vues API.

### Cible de candidature liee a l'offre

- Type de candidature recommande: formulaire, e-mail, candidature spontanee,
  route API ou autre chemin supporte.
- URL de candidature.
- E-mail de contact.
- Nom du contact.
- Score de confiance de la cible.
- Action recommandee.
- Contrat technique d'API ou de formulaire quand il est connu.
- Dates de decouverte et de validation.

## 3. Informations recuperees sur les entreprises

### Identite et referentiel entreprise

- Nom affiche.
- Nom canonique.
- Domaine web.
- Identifiant externe ou SIRET quand disponible.
- Type d'entreprise.
- Secteur.
- Bande de taille.
- Ville du siege.
- URL carriere.
- Type d'ATS detecte.
- Notes et raison d'inclusion dans le corpus.
- Dates de creation et de mise a jour.

### Candidature et canaux de contact

- Possibilite de candidature spontanee.
- URL de candidature spontanee.
- E-mail de candidature spontanee.
- Meilleur angle de positionnement.
- Angle secondaire.
- Score d'adequation.
- Score de priorite.
- Date de derniere investigation.
- Date de prochain rafraichissement.

### Intelligence entreprise

- Resume court.
- Resume long.
- Produits ou services.
- Signaux techniques.
- Signaux IA.
- Signaux data.
- Signaux logiciel.
- Signaux de recrutement.
- Details de presence locale ou geographique.
- Explication de pertinence pour l'utilisateur.
- Statut et confiance de l'investigation.
- Resume d'activite produit par LLM.
- Angle de positionnement produit par LLM.
- Score d'adequation produit par LLM.
- Signaux faibles produits par LLM.
- Date d'analyse LLM.

### Champs historiques ou de compatibilite

- Certains champs historiques mentionnent Toulouse, comme presence Toulouse ou
  score de pertinence Toulouse. Ils doivent etre traites comme donnees
  ordinaires de compatibilite ou de demonstration historique, pas comme valeur
  par defaut produit.

## 4. Autres informations recuperees ou produites

### Sources, crawling et decouverte

- Registre des sources: nom, URL racine, type, mode d'acces, template de requete,
  parseur, statut, taux de succes, dates de verification, notes.
- Rendement par source: nombre d'offres extraites, nombre d'offres pertinentes,
  score de rendement, date du calcul, nombre de crawls consecutifs vides.
- Overrides de planification: priorite, classification, type de page cible,
  portee cible, strategie de parsing, attente de pagination, notes et taches.
- Candidats sources decouverts: URL, cle de deduplication, domaine, titre,
  description, pays, langue, compatibilite remote, methode et requete de
  decouverte, URL d'origine.
- Evaluation des candidats sources: score de confiance, promotable ou non,
  raison de promotion ou rejet, source promue, doublons detectes, statut de
  revue, notes, score et raisonnement LLM, portee geographique, focus
  geographique, focus de ressource, date d'evaluation.
- Journaux d'execution crawler: type de run, dates, sources verifiees,
  entreprises ajoutees, offres ajoutees, entreprises mises a jour, erreurs,
  resume et statut.

### Candidatures, envois, relances et resultats

- Candidature: utilisateur, entreprise, offre, cible de candidature, date
  d'application, type, version de CV, version de message, contact utilise,
  statut, notes, preuve et corps de lettre si persiste.
- Suivi: prochaine relance, nombre de relances, date de derniere relance,
  date de detection de reponse, canal de reponse et resultat.
- Tentatives d'envoi: canal, destinataire, expediteur, sujet, statut,
  identifiant fournisseur, code/message d'erreur, date de tentative.
- Tentatives de relance: numero, canal, corps du message, statut, identifiant
  fournisseur et date de tentative.
- Feedback d'apprentissage: resultat, date, source, canal, template, versions,
  contact, score, notes et preuves.

### Formulaires, ATS et automatisation

- Templates de formulaires: plateforme, URL source, signature de formulaire,
  nom, statut appris ou non, score de confiance.
- Champs de formulaire detectes et mapping vers les donnees de profil.
- Notes d'echec de remplissage ou d'apprentissage.
- Les champs secrets, mots de passe, tokens, cookies, sessions et captchas ne
  doivent pas etre appris comme champs reutilisables de formulaire.

### Workflows, audit et protection des actions

- Runs de workflow: utilisateur, workspace, nom, statut, mode, dates, duree,
  declencheur, dry-run ou non, limites, snapshot de consentement, resume,
  artefacts, erreur, reprise ou retry.
- Etapes de workflow: run rattache, utilisateur, workspace, nom d'etape,
  statut, dates, duree, progression, resume, artefacts et erreur.
- Audit des actions live: utilisateur, type d'action, cible, mode dry-run,
  autorisation ou blocage, consentement verifie, statut, code/detail d'erreur,
  metadata et date.
- Idempotence API: utilisateur, methode, route, cle d'idempotence, hash du
  payload, statut HTTP et reponse JSON stockee.

### Usage LLM, telemetrie et diagnostics

- Ledger d'usage LLM: utilisateur, modele, operation, tokens prompt,
  tokens completion, total de tokens, run/etape de workflow, feature, nom et
  version du prompt, fournisseur, indicateur synthetique, correlation et date.
- Telemetrie UI consentie: evenement autorise, chemin, cible, valeur courte,
  duree, proprietes non sensibles et identifiant de correlation.
- La route de telemetrie filtre explicitement les proprietes nommees email,
  token, password et secret. L'evenement n'est persiste que si le consentement
  telemetrie est actif.

### Entretiens et coaching

- Sessions d'entretien: utilisateur, candidature, entreprise, offre, date
  planifiee, statut, type d'entretien, persona intervieweur, contexte, questions,
  score global, feedback resume, notes, dates de debut et completion.
- Reponses de simulation: ordre, question, reponse, feedback, score et date.

## 5. Donnees sensibles et points d'attention

- Les CV, lettres, messages, coordonnees, preferences de mission et historiques
  de candidature sont des donnees personnelles sensibles pour le produit.
- Les jetons de session ne doivent exister en clair qu'au moment de leur
  creation ou utilisation par le client; la persistence garde un hash.
- Les secrets de services externes doivent rester dans le magasin de secrets par
  utilisateur, avec valeur chiffree et valeur masquee.
- Les journaux et bundles de diagnostic ne doivent pas inclure de CV brut, de
  lettre brute, de token, de mot de passe, de cookie, de base locale ou de
  donnees privees non redigees.
- Les donnees derivees par LLM doivent etre considerees comme interpretations
  faillibles. Les preuves collectees et les deductions generees doivent rester
  distinguables.
- L'isolation multi-utilisateur doit etre appliquee au niveau API, workflow,
  secrets, actions live, documents et journaux rattaches a un utilisateur.

## 6. Schema detaille du modele de donnees

Cette section resume le modele relationnel persistant actuel. La source
principale est `src/app/db/schema.sql`. Certaines tables auxiliaires sont
creees de facon idempotente par leurs modules (`observability`, bug reports,
observabilite LLM) et sont listees a part.

### Vue relationnelle

```mermaid
erDiagram
    users ||--o| user_profile : owns
    users ||--o| cv_profile : owns
    users ||--o{ user_sessions : authenticates
    users ||--o{ user_secrets : owns
    users ||--o| user_onboarding : configures
    users ||--o{ workflow_runs : launches
    users ||--o{ workflow_run_steps : owns
    users ||--o{ applications : owns
    users ||--o{ cv_documents : owns
    users ||--o{ github_skills : owns
    users ||--o{ github_repos : owns
    users ||--o{ learning_feedback : owns
    users ||--o{ interview_sessions : owns
    users ||--o{ live_action_audit_log : audits
    users ||--o{ api_idempotency_records : scopes
    users ||--o{ llm_usage : consumes
    users ||--o{ diagnostics_log : emits
    users ||--o{ bug_reports : opens

    companies ||--o{ job_openings : publishes
    companies ||--o{ application_targets : exposes
    companies ||--o| company_intelligence : enriched_by
    companies ||--o{ applications : receives
    companies ||--o{ interview_sessions : hosts
    companies ||--o{ learning_feedback : produces

    sources_registry ||--o{ job_openings : discovers
    sources_registry ||--o| source_crawl_planning_overrides : configured_by
    sources_registry ||--o{ source_candidates : promoted_from

    source_candidates ||--o{ source_candidates : duplicates

    job_openings ||--o{ application_targets : can_use
    job_openings ||--o{ applications : targeted_by
    job_openings ||--o{ cv_documents : adapts
    job_openings ||--o{ interview_sessions : prepares
    job_openings ||--o{ learning_feedback : measured_by

    application_targets ||--o{ applications : selected_for
    applications ||--o{ application_send_attempts : sends
    applications ||--o{ application_followup_attempts : follows_up
    applications ||--o{ learning_feedback : learns_from
    applications ||--o{ interview_sessions : prepares
    cv_documents ||--o{ learning_feedback : measured_by
    workflow_runs ||--o{ workflow_run_steps : contains
```

Notes de lecture:

- Les relations partant de `users` doivent etre traitees comme frontieres
  d'isolation de compte.
- `companies`, `sources_registry` et `source_candidates` sont des catalogues
  operationnels plus globaux, mais les actions, documents, secrets, runs et logs
  personnels restent rattaches a `users`.
- `user_skills`, `profile_dialogue_log` et `diploma_research_log` sont des
  tables historiques sans cle `user_id` dans le schema principal actuel; elles
  doivent etre traitees avec prudence dans tout flux multi-utilisateur.
- Les champs historiques `has_toulouse_presence`, `toulouse_relevance_score`,
  `llm_geography` et `llm_job_domain` restent des champs de compatibilite. Ils
  ne doivent pas redevenir des valeurs par defaut produit.

### Dictionnaire des tables principales

#### `users`

- Role: comptes beta / locaux.
- Colonnes: `id`, `email`, `display_name`, `status`, `is_admin`,
  `account_kind`, `created_at`, `updated_at`.
- Relations: parent de `user_profile`, `cv_profile`, `user_sessions`,
  `user_secrets`, `user_onboarding`, `applications`, `workflow_runs`,
  `workflow_run_steps`, `cv_documents`, `github_skills`, `github_repos`,
  `learning_feedback`, `interview_sessions`, `live_action_audit_log`,
  `api_idempotency_records`, `llm_usage`.

#### `user_sessions`

- Role: sessions API bearer.
- Colonnes: `id`, `user_id`, `token_hash`, `label`, `expires_at`, `revoked`,
  `created_at`.
- Relations: `user_id` reference `users.id`.
- Sensible: stocke un hash du token, pas le token brut.

#### `user_secrets`

- Role: magasin local de secrets par utilisateur.
- Colonnes: `id`, `user_id`, `secret_name`, `encrypted_value`, `algorithm`,
  `masked_value`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`; unique par
  `(user_id, secret_name)`.
- Sensible: `encrypted_value` reste une donnee secrete chiffree; seules les
  valeurs masquees doivent etre exposees.

#### `user_onboarding`

- Role: etat du wizard et consentements.
- Colonnes: `id`, `user_id`, `step_identity_done`, `step_profile_done`,
  `step_consent_done`, `identity_json`, `profile_json`, `consent_json`,
  `wizard_started_at`, `wizard_completed_at`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`.

#### `user_profile`

- Role: preferences et donnees de contact operationnelles du candidat.
- Colonnes: `id`, `user_id`, `onsite_zones`, `remote_level`, `min_salary`,
  `max_salary`, `salary_currency`, `skills_required`,
  `skills_nice_to_have`, `blacklisted_companies`, `blacklisted_sectors`,
  `blacklisted_keywords`, `portfolio_url`, `linkedin_url`, `first_name`,
  `last_name`, `email`, `phone`, `address`, `github_username`,
  `github_token`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`.
- Sensible: identite, coordonnees, criteres de recherche. `github_token` est
  un champ legacy; les secrets doivent passer par `user_secrets`.

#### `cv_profile`

- Role: profil CV structure.
- Colonnes: `id`, `user_id`, `headline`, `summary`, `target_roles`,
  `core_skills`, `experiences`, `education_entries`, `languages`,
  `certifications`, `projects`, `guided_answers`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`.
- Sensible: parcours, competences, formations, projets.

#### `cv_documents`

- Role: CV generes ou adaptes par offre.
- Colonnes: `id`, `user_id`, `opening_id`, `template`, `language`,
  `profile_snapshot_json`, `opening_snapshot_json`, `content_json`,
  `ats_score`, `ats_keywords_json`, `ats_missing_keywords_json`,
  `generation_notes_json`, `status`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`; `opening_id` reference
  `job_openings.id`.

#### `github_skills`

- Role: competences deduites des depots GitHub.
- Colonnes: `id`, `user_id`, `skill`, `score`, `repo_count`,
  `evidence_json`, `category`, `extracted_at`, `updated_at`.
- Relations: `user_id` reference `users.id`.

#### `github_repos`

- Role: depots GitHub analyses.
- Colonnes: `id`, `user_id`, `repo_name`, `full_name`, `description`,
  `stars`, `forks`, `languages_json`, `topics_json`, `skills_json`,
  `summary`, `last_pushed_at`, `is_fork`, `analyzed_at`.
- Relations: `user_id` reference `users.id`.

#### `user_skills`

- Role: competences structurees extraites du dialogue, du CV ou de GitHub.
- Colonnes: `id`, `skill`, `category`, `source`, `years_experience`,
  `context_notes`, `confidence`, `evidence_url`, `created_at`, `updated_at`.
- Attention: table historique sans `user_id` dans le schema principal actuel.

#### `profile_dialogue_log`

- Role: journal des questions/reponses de construction de profil.
- Colonnes: `id`, `session_id`, `asked_at`, `question`, `raw_answer`,
  `facts_extracted`.
- Attention: table historique sans `user_id` dans le schema principal actuel.

#### `diploma_research_log`

- Role: journal de recherche web sur formations/diplomes.
- Colonnes: `id`, `diploma_name`, `school`, `searched_at`, `urls_crawled`,
  `skills_extracted`, `status`.
- Attention: table historique sans `user_id` dans le schema principal actuel.

#### `companies`

- Role: referentiel entreprise.
- Colonnes: `id`, `name`, `canonical_name`, `domain`, `siret_or_identifier`,
  `company_type`, `sector`, `size_band`, `headquarters_city`,
  `has_toulouse_presence`, `toulouse_relevance_score`, `careers_url`,
  `ats_type`, `spontaneous_application_possible`,
  `spontaneous_application_url`, `spontaneous_application_email`,
  `best_positioning_angle`, `secondary_positioning_angle`, `fit_score`,
  `priority_score`, `last_investigated_at`, `next_refresh_at`, `notes`,
  `inclusion_reason`, `created_at`, `updated_at`.
- Relations: parent de `job_openings`, `application_targets`,
  `company_intelligence`, `applications`, `interview_sessions`,
  `learning_feedback`.

#### `company_intelligence`

- Role: enrichissement entreprise et signaux d'analyse.
- Colonnes: `id`, `company_id`, `summary_short`, `summary_long`,
  `products_or_services`, `technical_signals`, `ai_signals`, `data_signals`,
  `software_signals`, `hiring_signals`, `local_presence_details`,
  `why_relevant_for_user`, `investigation_status`,
  `investigation_confidence`, `llm_summary_activity`,
  `llm_positioning_angle`, `llm_fit_score`, `llm_weak_signals`,
  `llm_analysis_at`.
- Relations: `company_id` reference `companies.id`.

#### `sources_registry`

- Role: registre des sources crawlees ou candidates.
- Colonnes: `id`, `source_name`, `root_url`, `source_type`, `access_mode`,
  `query_template`, `parser_name`, `status`, `success_rate`,
  `last_checked_at`, `next_check_at`, `notes`, `openings_extracted_count`,
  `openings_relevant_count`, `yield_score`, `last_yield_computed_at`,
  `consecutive_empty_crawls`.
- Relations: parent de `job_openings`; parent de
  `source_crawl_planning_overrides`; cible de promotion de
  `source_candidates`.

#### `source_crawl_planning_overrides`

- Role: configuration de planification/parsing par source.
- Colonnes: `source_id`, `crawl_priority`, `source_classification`,
  `target_page_type`, `target_scope`, `parser_strategy`,
  `pagination_expectation`, `notes_json`, `todos_json`.
- Relations: `source_id` reference `sources_registry.id`.

#### `source_candidates`

- Role: sources decouvertes avant promotion dans le registre.
- Colonnes: `id`, `discovered_url`, `dedupe_key`, `root_url`,
  `source_name`, `source_type_candidate`, `access_mode_candidate`,
  `discovery_method`, `discovery_query`, `discovered_from_url`, `domain`,
  `title_hint`, `description_hint`, `country_hint`, `language_hint`,
  `remote_friendly_hint`, `confidence_score`, `is_promotable`,
  `promotion_reason`, `rejection_reason`, `promoted_source_id`,
  `first_seen_at`, `last_seen_at`, `duplicate_of_candidate_id`,
  `duplicate_of_source_id`, `duplicate_match_method`,
  `duplicate_match_score`, `discovery_session_id`, `review_status`,
  `review_notes`, `reviewed_at`, `llm_score`, `llm_reasoning`,
  `llm_site_type`, `llm_geography`, `llm_job_domain`,
  `llm_geographic_scope`, `llm_geographic_focus`, `llm_resource_focus`,
  `llm_assessed_at`, `created_at`, `updated_at`.
- Relations: `promoted_source_id` reference `sources_registry.id`;
  `duplicate_of_candidate_id` reference potentiellement une autre ligne
  `source_candidates`; `duplicate_of_source_id` reference potentiellement
  `sources_registry.id`.

#### `job_openings`

- Role: offres collectees.
- Colonnes: `id`, `company_id`, `source_id`, `raw_title`,
  `normalized_title`, `raw_location`, `normalized_location`, `remote_type`,
  `contract_type`, `salary_raw`, `salary_min`, `salary_max`, `posting_url`,
  `canonical_url`, `published_at`, `last_seen_at`, `description_text`,
  `description_source`, `relevance_score`, `seniority_hint`,
  `relevance_reasons`, `rejection_reasons`, `status`,
  `letter_generation_attempted_at`, `created_at`, `updated_at`.
- Relations: `company_id` reference `companies.id`; `source_id` reference
  `sources_registry.id`; parent de `application_targets`, `applications`,
  `cv_documents`, `interview_sessions`, `learning_feedback`.

#### `application_targets`

- Role: chemin concret de candidature pour une entreprise/offre.
- Colonnes: `id`, `company_id`, `job_opening_id`, `apply_type`,
  `apply_url`, `contact_email`, `contact_name`, `confidence_score`,
  `recommended_action`, `api_contract_json`, `discovered_at`, `validated_at`.
- Relations: `company_id` reference `companies.id`; `job_opening_id`
  reference `job_openings.id`; parent possible de `applications`.

#### `applications`

- Role: candidature candidate -> entreprise/offre.
- Colonnes: `id`, `user_id`, `company_id`, `job_opening_id`,
  `application_target_id`, `applied_at`, `application_type`, `cv_version`,
  `message_version`, `contact_used`, `status`, `next_followup_at`,
  `followup_count`, `last_followup_at`, `response_detected_at`,
  `response_channel`, `result`, `evidence_path`, `notes`,
  `cover_letter_body`.
- Relations: `user_id` reference `users.id`; `company_id` reference
  `companies.id`; `job_opening_id` reference `job_openings.id`;
  `application_target_id` reference `application_targets.id`; parent de
  `application_send_attempts`, `application_followup_attempts`,
  `learning_feedback`, `interview_sessions`.

#### `application_send_attempts`

- Role: tentatives d'envoi de candidature.
- Colonnes: `id`, `application_id`, `channel`, `recipient`, `sender`,
  `subject`, `status`, `provider_message_id`, `error_code`, `error_message`,
  `attempted_at`.
- Relations: `application_id` reference `applications.id`.

#### `application_followup_attempts`

- Role: tentatives de relance.
- Colonnes: `id`, `application_id`, `followup_number`, `channel`,
  `message_body`, `status`, `provider_message_id`, `attempted_at`.
- Relations: `application_id` reference `applications.id`.

#### `application_clarification_tasks`

- Role: questions de clarification bloquant ou ameliorant les candidatures.
- Colonnes: `id`, `user_id`, `clarification_key`, `question`,
  `target_field`, `reason`, `application_ids_json`, `blocker_count`,
  `reusable`, `sensitive`, `status`, `answer_value`, `answer_source`,
  `evidence_json`, `created_at`, `updated_at`, `answered_at`.
- Relations: `user_id` reference logiquement `users.id`; les candidatures sont
  referencees par `application_ids_json`.

#### `learning_feedback`

- Role: retours et resultats servant a apprendre de la campagne.
- Colonnes: `id`, `user_id`, `application_id`, `company_id`,
  `job_opening_id`, `cv_document_id`, `outcome`, `outcome_at`, `source`,
  `channel`, `template`, `cv_version`, `message_version`, `contact_used`,
  `score`, `notes`, `evidence_json`, `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`; `application_id` reference
  `applications.id`; `company_id` reference `companies.id`; `job_opening_id`
  reference `job_openings.id`; `cv_document_id` reference `cv_documents.id`.

#### `form_templates`

- Role: signatures et mappings de formulaires/ATS.
- Colonnes: `id`, `platform`, `source_url`, `form_signature`, `form_name`,
  `learned`, `confidence_score`, `fields_json`, `mapping_json`,
  `failure_notes`, `created_at`, `updated_at`.
- Sensible: ne doit pas apprendre de champs secrets/captcha reutilisables.

#### `interview_sessions`

- Role: sessions de preparation entretien.
- Colonnes: `id`, `user_id`, `application_id`, `company_id`, `opening_id`,
  `scheduled_at`, `status`, `interview_type`, `interviewer_persona`,
  `context_snapshot_json`, `questions_json`, `overall_score`,
  `summary_feedback_json`, `notes`, `started_at`, `completed_at`,
  `created_at`, `updated_at`.
- Relations: `user_id` reference `users.id`; `application_id` reference
  `applications.id`; `company_id` reference `companies.id`; `opening_id`
  reference `job_openings.id`.

#### `simulation_responses`

- Role: reponses donnees pendant une simulation d'entretien.
- Colonnes: `id`, `interview_session_id`, `question_order`,
  `question_text`, `answer_text`, `feedback_json`, `score`, `created_at`.
- Relations: `interview_session_id` reference `interview_sessions.id`.

#### `workflow_runs`

- Role: ledger durable des runs de workflow.
- Colonnes: `id`, `user_id`, `workspace_id`, `workflow_name`, `status`,
  `mode`, `started_at`, `queued_at`, `claimed_at`, `finished_at`,
  `cancel_requested_at`, `duration_seconds`, `triggered_by`, `dry_run`,
  `limits_json`, `consent_snapshot_json`, `summary_json`,
  `artifact_links_json`, `error_message`, `retry_of_run_id`,
  `resume_of_run_id`.
- Relations: `user_id` reference `users.id`; parent de `workflow_run_steps`;
  `retry_of_run_id` et `resume_of_run_id` reference potentiellement
  `workflow_runs.id`.

#### `workflow_run_steps`

- Role: ledger des etapes d'un run.
- Colonnes: `id`, `workflow_run_id`, `user_id`, `workspace_id`,
  `step_name`, `status`, `started_at`, `finished_at`, `duration_seconds`,
  `progress_json`, `summary_json`, `artifact_links_json`, `error_message`.
- Relations: `workflow_run_id` reference `workflow_runs.id`; `user_id`
  reference `users.id`.

#### `execution_logs`

- Role: journal historique de runs crawler/operations.
- Colonnes: `id`, `run_type`, `started_at`, `finished_at`,
  `sources_checked`, `companies_added`, `jobs_added`, `companies_updated`,
  `errors_count`, `summary`, `status`.

#### `api_idempotency_records`

- Role: cache d'idempotence API par utilisateur/route/cle.
- Colonnes: `id`, `user_id`, `method`, `route_key`, `idempotency_key`,
  `payload_hash`, `status_code`, `response_json`, `created_at`,
  `updated_at`.
- Relations: `user_id` reference `users.id`.

#### `llm_usage`

- Role: ledger business d'usage tokens LLM.
- Colonnes: `id`, `user_id`, `model`, `operation`, `prompt_tokens`,
  `completion_tokens`, `total_tokens`, `workflow_run_id`,
  `workflow_step_id`, `workflow_step_name`, `feature_name`, `prompt_name`,
  `prompt_version`, `provider`, `is_synthetic`, `correlation_id`,
  `created_at`.
- Relations: `user_id` reference logiquement `users.id`; peut pointer vers
  `workflow_runs` / `workflow_run_steps`.

#### `live_action_audit_log`

- Role: journal append-only des actions reelles autorisees ou bloquees.
- Colonnes: `id`, `user_id`, `action_type`, `target_type`, `target_id`,
  `dry_run`, `allowed`, `consent_key`, `consent_value`, `status`,
  `error_code`, `error_detail`, `metadata_json`, `created_at`.
- Relations: `user_id` reference logiquement `users.id`.

### Tables auxiliaires creees hors `schema.sql`

#### `diagnostics_log`

- Source: `app.observability.diagnostics.ensure_diagnostics_table`.
- Role: journal local redige des evenements techniques et de telemetrie.
- Colonnes: `id`, `correlation_id`, `event_type`, `level`, `user_id`,
  `route`, `status`, `duration_ms`, `error_class`, `error_summary`,
  `detail_json`, `created_at`.
- Sensible: `detail_json` et `error_summary` sont rediges avant persistence.
  La telemetrie UI consentie est stockee ici avec `event_type='telemetry'`.

#### `bug_reports`

- Source: `app.observability.bug_report.ensure_bug_reports_table`.
- Role: rapports de bug rediges, rattaches a une correlation et a un
  instantane de diagnostics.
- Colonnes: `id`, `user_id`, `correlation_id`, `title`, `description`,
  `severity`, `route`, `visible_error`, `env_json`, `log_snapshot_json`,
  `codex_handoff`, `status`, `created_at`, `updated_at`.

#### `llm_observability_events`

- Source: `app.llm_observability.persistence.ensure_llm_observability_tables`.
- Role: observabilite locale des appels LLM, plus detaillee que le ledger
  business `llm_usage`.
- Colonnes: `id`, `user_id`, `model`, `provider`, `operation`,
  `prompt_tokens`, `completion_tokens`, `total_tokens`,
  `estimated_cost_usd`, `latency_ms`, `time_to_first_token_ms`, `status`,
  `error_class`, `error_summary`, `prompt_name`, `prompt_version`,
  `correlation_id`, `is_synthetic`, `created_at`.
- Sensible: les payloads d'observabilite doivent etre rediges avant stockage.

#### `prompt_versions`

- Source: `app.llm_observability.persistence.ensure_llm_observability_tables`.
- Role: catalogue local des versions de prompts.
- Colonnes: `id`, `name`, `version`, `description`, `active`,
  `metadata_json`, `created_at`, `updated_at`.

#### `prompt_evaluations`

- Source: `app.llm_observability.persistence.ensure_llm_observability_tables`.
- Role: evaluations de prompts.
- Colonnes: `id`, `prompt_name`, `prompt_version`, `evaluator`, `score`,
  `label`, `notes`, `metadata_json`, `created_at`.

### Contraintes de modele a respecter

- Toute nouvelle table contenant des donnees personnelles doit porter une
  frontiere d'isolation explicite (`user_id`, `workspace_id` ou justification
  documentee si catalogue global).
- Les donnees utilisateur, CV, documents, candidatures, secrets, runs,
  idempotence, audit live, usage LLM et diagnostics doivent etre filtrables par
  utilisateur avant exposition API.
- Les colonnes JSON doivent rester des instantanes inspectables, pas des
  sources de verite concurrentes qui remplacent les tables principales.
- Les projections externes ou exports ne doivent pas devenir des sources de
  verite et ne doivent pas reinjecter silencieusement des edits externes dans
  la base locale.
