# Agent local de prospection emploi piloté par IA

## 1. Rôle de ce document

Ce document a deux fonctions complémentaires.

D’abord, il sert à définir précisément le projet pour ses concepteurs et à figer les hypothèses, objectifs, contraintes, composants centraux et règles de conception.

Ensuite, il sert de vue d’ensemble de référence pour les assistants qui devront implémenter, modifier ou prolonger le repository. Il doit donc être suffisamment précis pour transmettre l’intention du projet, l’architecture visée, les priorités, les choix techniques retenus et les critères de réussite.

Ce document n’est ni un journal de progression, ni une note temporaire, ni une simple liste d’idées. Il doit rester une base de cadrage durable.

---

## 2. Objet du projet

Construire un système local-first de prospection emploi piloté par IA, capable de réaliser en quelques jours l’équivalent de plusieurs mois de recherche d’emploi sérieuse pour un profil d’ingénieur IA / data scientist / développeur Python / profil technique orienté automatisation.

Le système doit reposer au cœur sur deux piliers techniques :

* un webcrawler capable d’explorer, collecter, revisiter et tenir à jour un grand volume de sources web ;
* un ou plusieurs modèles d’IA locaux capables d’analyser, qualifier, résumer, scorer, enrichir et orienter les décisions du système.

Le système ne doit pas se limiter à agréger des offres existantes. Il doit :

* découvrir un maximum d’entreprises pertinentes, en particulier à Toulouse et autour, mais aussi partout si le poste est full remote ;
* identifier précisément où postuler pour chaque entreprise ;
* détecter s’il existe des offres actives ;
* recommander une candidature spontanée pertinente même en l’absence d’offre ;
* constituer et maintenir un dossier d’intelligence recrutement par entreprise ;
* tenir à jour un suivi très détaillé dans Google Sheets ;
* rester exploitable avec un budget nul ou quasi nul ;
* s’appuyer sur des composants gratuits, locaux ou à API gratuite.

Ce projet doit être pensé comme un système de prospection et de veille recrutement à haute cadence, dont le cœur est un couple crawler + IA locale.

---

## 3. Contraintes et principes directeurs

### Contraintes principales

* Temps très limité : il faut obtenir rapidement un système crédible et utile.
* Budget quasi nul : pas d’API payante au cœur du produit.
* Local-first : la mémoire, l’orchestration, l’analyse et la logique décisionnelle doivent pouvoir tourner localement.
* Nécessité de mise à jour continue : le système doit rester vivant, pas produire un snapshot figé.
* Nécessité d’exhaustivité maximale : l’objectif est la liste la plus large et la plus longue possible, pas une sélection étroite.

### Principes directeurs

* inclure large, filtrer ensuite ;
* privilégier les sources structurées avant le crawl libre quand elles existent ;
* faire du crawler un composant central, pas un simple utilitaire ;
* faire des modèles locaux un composant central, pas un bonus ;
* garder la base de vérité en local ;
* utiliser Google Sheets comme vue opérationnelle et outil de suivi, pas comme base primaire ;
* viser un système simple, itératif, extensible et testable.

---

## 4. Hypothèse centrale de prospection

Le système ne doit pas cibler uniquement les entreprises “qui font de l’IA”.

En 2026, la cible pertinente est beaucoup plus large.

Le système doit inclure par défaut :

* toutes les ESN et sociétés de conseil technique ;
* toute entreprise qui emploie au moins un développeur ou qui a une activité logicielle identifiable ;
* toute entreprise data ;
* toute entreprise de produit numérique, SaaS, plateforme, automatisation, cloud ou ingénierie logicielle ;
* tout acteur industriel ou technique ayant des équipes logicielles, data, R&D, automatisation ou systèmes ;
* toute entreprise qui n’a pas encore formalisé son besoin IA mais qui devra intégrer l’IA, l’automatisation ou la data pour rester compétitive.

La bonne question n’est donc pas :

“cette entreprise fait-elle déjà de l’IA ?”

mais :

“cette entreprise emploie-t-elle déjà des développeurs, ou a-t-elle une structure technique ou produit qui en fait une cible réaliste pour un profil IA / data / Python / automatisation / dev ?”

### Règles d’inclusion fortes

* toute ESN est incluse d’office ;
* toute entreprise qui embauche ou emploie au moins un développeur est incluse d’office ;
* toute entreprise à Toulouse ou dans sa périphérie technique est incluse si elle présente un signal logiciel, data ou technique même modeste ;
* les autres entreprises sont ajoutées si des signaux techniques, produit, data ou recrutement rendent une candidature réaliste.

Le système doit donc inclure les entreprises qui :

* recrutent explicitement en IA ;
* recrutent en data ;
* recrutent en Python / backend / cloud / plateforme / software engineering ;
* emploient ou recherchent au moins un développeur ;
* ont une activité logicielle ou data suffisamment proche ;
* présentent des signaux rendant une candidature spontanée pertinente.

---

## 5. Cadrage géographique

Le bassin principal de recherche, hors full remote, est :

* Toulouse ;
* sa périphérie technique et ses zones d’activité directement pertinentes.

La zone “autour de Toulouse” doit explicitement inclure, entre autres :

* Labège ;
* Balma ;
* Blagnac ;
* Colomiers ;
* Ramonville-Saint-Agne ;
* Tournefeuille ;
* Cugnaux ;
* Basso Cambo et zones assimilées ;
* plus généralement toute commune ou zone d’activité faisant partie du bassin d’emploi toulousain raisonnablement accessible.

En parallèle, le système doit aussi détecter et conserver :

* les offres full remote partout ;
* les entreprises hors bassin local si elles proposent du full remote ou si elles sont structurellement pertinentes.

---

## 6. Objectifs fonctionnels

### 6.1 Découverte massive d’entreprises

Le système doit découvrir un volume maximal d’entreprises pertinentes en combinant :

* annuaires officiels et bases publiques ;
* annuaires d’écosystèmes ;
* job boards et ATS ;
* pages carrières ;
* entreprises découvertes via les offres ;
* entreprises découvertes via crawl ciblé.

La logique d’inclusion doit être volontairement large.

Le système doit intégrer d’office :

* toutes les ESN détectées ;
* toute entreprise avec activité de développement logiciel ;
* toute entreprise avec présence de postes développeur, software engineer, backend, full stack, frontend, platform, devops, data engineer ou assimilés.

### 6.2 Découverte d’offres

Le système doit trouver les offres pertinentes :

* à Toulouse ;
* autour de Toulouse ;
* partout si le poste est full remote ;
* sur un périmètre de postes assez large pour couvrir les variantes du profil.

### 6.3 Investigation par entreprise

Pour chaque entreprise, le système doit produire une fiche riche indiquant :

* qui elle est ;
* où elle est située ;
* si elle est à Toulouse, proche ou distante ;
* ce qu’elle fait réellement ;
* si elle a une page carrière ;
* via quel ATS ou quel formulaire on postule ;
* quelles offres proches existent ;
* si une candidature spontanée est pertinente ;
* quel angle de positionnement est le meilleur.

### 6.4 Suivi de candidature

Le système doit alimenter un Google Sheet détaillé permettant de suivre :

* les entreprises ;
* les offres ;
* les chemins exacts de candidature ;
* les relances ;
* les pièces envoyées ;
* la date de dernier contrôle ;
* la prochaine action recommandée.

### 6.5 Veille continue

Le système doit pouvoir être relancé régulièrement pour :

* mettre à jour les offres ;
* redétecter les points de candidature ;
* enrichir ou corriger les fiches entreprises ;
* retrouver de nouvelles cibles.

---

## 7. Périmètre de postes à considérer

Le moteur de recherche et de scoring ne doit pas être limité à “ingénieur IA” au sens strict.

Le périmètre doit inclure au minimum :

* ingénieur IA ;
* AI engineer ;
* machine learning engineer ;
* data scientist ;
* LLM engineer ;
* engineer NLP / computer vision si pertinent ;
* data engineer ;
* MLOps engineer ;
* software engineer Python ;
* backend Python ;
* software engineer orienté plateforme / automatisation ;
* profils hybrides data / software ;
* postes proches où une candidature stratégique reste défendable.

---

## 8. Décisions techniques retenues à ce stade

### 8.1 Webcrawler principal retenu

Le crawler principal retenu à ce stade est **Crawl4AI**.

Raisons :

* bon alignement avec un usage LLM-friendly ;
* bonne capacité à transformer des sites hétérogènes en contenu exploitable ;
* adapté à l’exploration de pages carrière, pages corporate, pages about, pages jobs et formulaires ;
* compatible avec une logique de revisite et de préparation du contenu pour analyse locale.

### 8.2 Option d’évolution côté crawl

Une option d’évolution retenue est **Crawlee** comme complément ou alternative si le projet a besoin d’une orchestration de crawl plus industrielle ou d’une montée en charge plus forte.

### 8.3 Modèle local principal retenu

Le modèle local principal retenu à ce stade est **Qwen3.5**.

Il est pressenti comme cerveau principal pour :

* résumé ;
* extraction de signaux ;
* classification ;
* scoring assisté ;
* recommandation d’action ;
* synthèse par entreprise.

### 8.4 Modèle local secondaire retenu

Le modèle local secondaire retenu à ce stade est **Nemotron-Cascade-2-30B-A3B**.

Il est envisagé comme modèle de second niveau pour :

* arbitrages plus complexes ;
* synthèses d’entreprises difficiles ;
* raisonnement plus approfondi ;
* validation ou contre-analyse sur des cas ambigus.

### 8.5 Décisions encore ouvertes

Les points suivants restent ouverts et devront être validés en phase de conception détaillée :

* backend exact d’inférence locale ;
* taille exacte des variantes de modèles selon la machine ;
* politique de fallback entre modèles ;
* fréquence de revisite des entreprises et des sources ;
* profondeur de crawl par type de site.

---

## 9. Vision architecture générale

L’architecture doit explicitement placer l’IA locale et le webcrawl au centre du système.

Le système repose sur quatre couches principales :

1. collecte web et collecte structurée ;
2. mémoire locale et normalisation ;
3. raisonnement et enrichissement par modèles locaux ;
4. synchronisation, pilotage et suivi de candidature.

Le crawler constitue le moteur d’exploration du système.

Les modèles locaux constituent le moteur d’analyse et de décision du système.

### 9.1 Base locale primaire

La source de vérité ne doit pas être Google Sheets.

La source de vérité doit être une base locale, de préférence SQLite pour aller vite, avec :

* entreprise ;
* site / source ;
* offre ;
* point de candidature ;
* enrichissement ;
* journal d’exécution ;
* actions de candidature.

Google Sheets doit être une vue de pilotage et de reporting.

### 9.2 Pipelines principaux

Le système doit comporter au moins les pipelines suivants :

1. découverte de sources ;
2. crawl web ciblé ;
3. découverte d’entreprises ;
4. collecte d’offres ;
5. investigation d’entreprise ;
6. normalisation / dédoublonnage ;
7. enrichissement LLM local ;
8. scoring et priorisation ;
9. synchronisation Google Sheets ;
10. génération d’actions / relances / rapports.

### 9.3 Agents / workers

L’expression “un agent par entreprise” est conservée conceptuellement, mais son implémentation doit rester pragmatique.

La bonne approche est :

* une file de tâches ;
* un worker de découverte de sources ;
* un worker de crawl ;
* un worker d’investigation entreprise ;
* un worker offres ;
* un worker d’enrichissement par modèle local ;
* un worker scoring ;
* un worker sync ;
* éventuellement un worker génération de notes / résumés.

Le worker d’enrichissement par modèle local fait partie du cœur du système : il transforme le contenu brut du webcrawl en connaissance exploitable.

---

## 10. Sources à exploiter

### 10.1 Sources structurées prioritaires

Le système doit privilégier en premier les sources les plus structurées et fiables :

* France Travail API pour les offres ;
* API ou job boards publics des ATS connus ;
* annuaires d’entreprises officiels ;
* annuaires écosystème ;
* pages carrières officielles.

### 10.2 Sources à détecter automatiquement

Le système doit savoir reconnaître ou déduire :

* Greenhouse ;
* Lever ;
* Ashby ;
* Teamtailor ;
* SmartRecruiters ;
* toute page carrière propriétaire exploitable.

### 10.3 Sources locales ciblées Toulouse / région

Le système doit accorder une priorité élevée aux sources permettant d’élargir la base toulousaine :

* annuaires startups / French Tech locale ;
* clusters et pôles de compétitivité ;
* réseaux industriels et numériques régionaux ;
* entreprises détectées à partir d’offres localisées.

### 10.4 Rôle du webcrawler

Le webcrawler doit être traité comme un composant central du projet.

Il doit pouvoir :

* explorer des sites d’entreprises ;
* suivre les pages carrières ;
* détecter les pages d’équipe, contact, about, jobs, hiring et formulaires ;
* revisiter périodiquement les sites déjà connus ;
* extraire le contenu utile même quand la structure du site varie ;
* préparer un contenu propre pour l’analyse par les modèles locaux.

Le crawler doit servir à la fois à la découverte et à la mise à jour continue.

---

## 11. Modèle de données conceptuel

### 11.1 Table companies

Une entreprise doit contenir au minimum :

* id
* name
* canonical_name
* domain
* siret_or_identifier
* company_type
* sector
* size_band
* headquarters_city
* has_toulouse_presence
* toulouse_relevance_score
* careers_url
* ats_type
* spontaneous_application_possible
* spontaneous_application_url
* spontaneous_application_email
* best_positioning_angle
* secondary_positioning_angle
* fit_score
* priority_score
* last_investigated_at
* next_refresh_at
* notes

### 11.2 Table job_openings

* id
* company_id
* source_id
* raw_title
* normalized_title
* raw_location
* normalized_location
* remote_type
* contract_type
* salary_raw
* salary_min
* salary_max
* posting_url
* canonical_url
* published_at
* last_seen_at
* relevance_score
* status

### 11.3 Table application_targets

* id
* company_id
* job_opening_id nullable
* apply_type
* apply_url
* contact_email
* contact_name
* confidence_score
* recommended_action
* discovered_at
* validated_at

### 11.4 Table company_intelligence

* id
* company_id
* summary_short
* summary_long
* products_or_services
* technical_signals
* ai_signals
* data_signals
* software_signals
* hiring_signals
* local_presence_details
* why_relevant_for_user
* investigation_status
* investigation_confidence

### 11.5 Table sources_registry

* id
* source_name
* root_url
* source_type
* access_mode
* query_template
* parser_name
* status
* success_rate
* last_checked_at
* next_check_at
* notes

### 11.6 Table applications

* id
* company_id
* job_opening_id nullable
* application_target_id nullable
* applied_at
* application_type
* cv_version
* message_version
* contact_used
* status
* next_followup_at
* result
* evidence_path
* notes

### 11.7 Table execution_logs

* id
* run_type
* started_at
* finished_at
* sources_checked
* companies_added
* jobs_added
* companies_updated
* errors_count
* summary

---

## 12. Taxonomie de pertinence entreprise

Chaque entreprise doit pouvoir recevoir plusieurs étiquettes.

Exemples :

* ai_native
* data_native
* software_company
* esn_consulting
* industrial_rnd
* digital_agency
* cloud_platform
* embedded_or_engineering
* product_company
* service_company
* other_but_relevant

### Règles fortes

* toute entreprise classée `esn_consulting` est incluse d’office ;
* toute entreprise classée `software_company` est incluse d’office ;
* toute entreprise présentant un signal robuste d’embauche ou d’emploi de développeur est incluse d’office ;
* les autres catégories sont filtrées par score seulement si la pertinence est plus incertaine.

Il faut aussi calculer :

* degré de proximité IA ;
* degré de proximité data ;
* degré de proximité software ;
* degré de proximité Python / backend / plateforme ;
* degré de pertinence candidature spontanée ;
* proximité géographique Toulouse / alentours ;
* plausibilité de recrutement à court terme.

---

## 13. Scoring de priorité

Le système doit calculer au moins trois scores séparés.

### 13.1 Fit score

Mesure à quel point l’entreprise correspond au profil.

Composants possibles :

* signaux Python ;
* signaux software ;
* signaux data ;
* signaux IA ;
* signaux cloud / automation / plateforme ;
* présence d’équipe technique.

### 13.2 Hiring likelihood score

Mesure la probabilité d’un besoin de recrutement.

Composants possibles :

* offres actives ;
* historique d’offres ;
* page carrière structurée ;
* ATS détecté ;
* pages team / growth / hiring ;
* fréquence de mise à jour carrière.

### 13.3 Action priority score

Mesure l’urgence pratique.

Composants possibles :

* proximité Toulouse ;
* présence dans la périphérie technique de Toulouse ;
* offre active très pertinente ;
* candidature spontanée facile ;
* contact direct identifié ;
* entreprise fortement compatible ;
* signal récent ;
* doublon ou non.

### 13.4 Règles d’inclusion absolue

Ces règles priment sur les seuils de scoring :

* toute ESN détectée doit être conservée dans la base ;
* toute entreprise identifiée comme employant au moins un développeur doit être conservée dans la base ;
* toute entreprise située à Toulouse ou dans sa périphérie technique doit être conservée si elle présente un signal logiciel, data ou technique même faible ;
* une entreprise non retenue doit l’être pour une raison explicite et traçable, pas par oubli ou filtrage implicite.

---

## 14. Enquête par entreprise

Le worker d’investigation d’entreprise doit suivre un protocole standard.

### Étapes minimales

1. Résoudre le domaine principal.
2. Lancer ou relancer le crawl ciblé de l’entreprise.
3. Trouver la page carrière.
4. Détecter l’ATS si présent.
5. Chercher les offres ouvertes ou proches.
6. Chercher une possibilité de candidature spontanée.
7. Résumer l’activité de l’entreprise.
8. Relever les signaux techniques.
9. Relever les signaux de présence locale Toulouse / région.
10. Déterminer le meilleur angle de positionnement candidature.
11. Mettre à jour la fiche d’intelligence.

### Signaux à extraire

* métiers visibles ;
* stack visible ;
* termes data / AI / ML / LLM / Python / API / cloud ;
* présence de produit logiciel ;
* présence de R&D ;
* localisation des bureaux ;
* clients ou secteurs ;
* historique de recrutement si observable ;
* formulaire de contact ;
* e-mail RH si accessible publiquement.

### Place des modèles locaux dans l’enquête

Les modèles locaux doivent être utilisés pour :

* résumer le contenu crawlé ;
* détecter les signaux faibles utiles ;
* classer l’entreprise ;
* évaluer si elle emploie ou recrute des développeurs ;
* évaluer la pertinence d’une candidature spontanée ;
* proposer le meilleur angle de candidature ;
* générer une synthèse exploitable dans le suivi.

Le modèle local transforme l’exploration web en intelligence actionnable.

---

## 15. Rôle des composants centraux

### 15.1 Modèles locaux

Les modèles locaux constituent un composant central du système.

Ils ont pour rôle de :

* analyser les pages extraites par le crawler ;
* résumer les entreprises et leurs activités ;
* classifier les entreprises ;
* extraire les signaux techniques et recrutement ;
* estimer si une entreprise emploie ou recherche des développeurs ;
* scorer la pertinence par rapport au profil ;
* recommander une action ;
* aider à prioriser les candidatures.

### 15.2 Webcrawler

Le webcrawler est l’autre composant central du système.

Il a pour rôle de :

* découvrir les entreprises et leurs pages utiles ;
* collecter les contenus ;
* revisiter les cibles ;
* détecter les changements ;
* alimenter les modèles locaux avec de la matière fraîche.

Sans le crawler, l’agent ne peut pas constituer une base large et vivante.

### 15.3 Base locale

La base locale conserve la mémoire opérationnelle du système.

Elle doit permettre :

* la persistance ;
* la déduplication ;
* le suivi des refresh ;
* l’historisation ;
* la synchronisation vers les vues externes.

### 15.4 Google Sheets

Google Sheets sert de cockpit opérationnel.

Il doit permettre :

* de filtrer ;
* de trier ;
* d’annoter ;
* de suivre les actions ;
* de démontrer l’effort de prospection réalisé.

---

## 16. Architecture logicielle recommandée

### Répertoires suggérés

* src/app/config
* src/app/db
* src/app/models
* src/app/sources
* src/app/crawlers
* src/app/parsers
* src/app/enrichment
* src/app/scoring
* src/app/workers
* src/app/sync
* src/app/reporting
* src/app/cli
* src/app/llm
* tests
* tracking
* docs

### Principes

* séparation claire des responsabilités ;
* chaque source possède un adaptateur ;
* chaque étape du pipeline est testable indépendamment ;
* toute normalisation est centralisée ;
* aucun couplage direct fort entre crawl, scoring et synchronisation ;
* la source de vérité reste locale ;
* le crawler et les modèles locaux sont des composants de premier rang de l’architecture ;
* le système doit rester utile même si certains enrichissements LLM sont temporairement désactivés, mais l’architecture doit être pensée pour les intégrer nativement.

---

## 17. Roadmap détaillée

## Phase 0 — cadrage et socle

### Objectifs

* définir l’architecture initiale ;
* figer le schéma de base SQLite ;
* créer le squelette du projet ;
* préparer la configuration ;
* préparer la synchronisation Google Sheets.

### Livrables

* structure du repo ;
* fichiers de config ;
* schéma de base ;
* script d’initialisation ;
* script de sync Google Sheets minimal.

### Critères d’acceptation

* la base SQLite peut être créée localement ;
* les tables principales existent ;
* une commande initialise l’environnement ;
* un test simple confirme que l’écriture et la lecture fonctionnent ;
* un premier onglet Google Sheets peut être alimenté automatiquement.

## Phase 1 — collecte d’offres structurées

### Objectifs

* récupérer des offres pertinentes depuis les sources les plus propres ;
* normaliser et stocker les données ;
* dédupliquer les offres.

### Livrables

* connecteur France Travail ;
* normaliseur de postes ;
* moteur de dédoublonnage ;
* insertion en base ;
* export vers `job_openings` dans Sheets.

### Critères d’acceptation

* une exécution produit une liste d’offres exploitables ;
* les champs essentiels sont normalisés ;
* les doublons évidents sont fusionnés ou marqués ;
* les offres Toulouse / autour / remote sont filtrables ;
* les logs d’exécution sont enregistrés.

## Phase 2 — découverte d’entreprises massives

### Objectifs

* construire une base large d’entreprises ;
* prioriser Toulouse et alentours ;
* enrichir par annuaires et sources locales.

### Livrables

* pipeline d’ingestion entreprises ;
* table `companies` alimentée ;
* gestion des identifiants et des domaines ;
* premières règles de scoring géographique et métier.

### Critères d’acceptation

* le système peut insérer massivement des entreprises ;
* les entreprises toulousaines ou proches sont marquées ;
* les ESN sont conservées systématiquement ;
* les entreprises avec signaux d’emploi de développeur sont conservées systématiquement ;
* les entreprises sont dédoublonnées correctement à un niveau acceptable ;
* une liste triée par priorité peut être générée.

## Phase 3 — moteur “où postuler exactement”

### Objectifs

* trouver les pages carrières ;
* détecter les ATS ;
* trouver les liens exacts de candidature ;
* identifier les chemins de candidature spontanée.

### Livrables

* détecteurs ATS ;
* résolution automatique des pages carrières ;
* table `application_targets` ;
* logique de confiance sur les points de candidature.

### Critères d’acceptation

* pour un sous-ensemble significatif d’entreprises, le système trouve un chemin de candidature ;
* les types de chemin sont distingués ;
* les liens exacts sont stockés ;
* les cas incertains sont marqués comme tels sans casser le pipeline.

## Phase 4 — investigation d’entreprise

### Objectifs

* produire une fiche d’intelligence recrutement par entreprise ;
* résumer les signaux utiles ;
* recommander un angle de candidature.

### Livrables

* worker d’investigation ;
* extraction de signaux techniques ;
* table `company_intelligence` ;
* résumé court et long ;
* recommandation d’angle de positionnement.

### Critères d’acceptation

* une entreprise prioritaire peut être investiguée de bout en bout ;
* la fiche générée contient des informations utiles et vérifiables ;
* le système indique si une candidature spontanée est pertinente ;
* le meilleur angle de positionnement est proposé.

## Phase 5 — scoring et priorisation d’actions

### Objectifs

* trier les entreprises et offres ;
* produire une file d’actions concrètes ;
* distinguer l’urgent du secondaire.

### Livrables

* calcul des trois scores principaux ;
* règle de priorisation ;
* vues prêtes à l’emploi dans Google Sheets.

### Critères d’acceptation

* les entreprises peuvent être classées par priorité d’action ;
* les entreprises très compatibles remontent de façon cohérente ;
* les offres actives et les candidatures spontanées pertinentes ressortent clairement ;
* le scoring est compréhensible et modifiable.

## Phase 6 — veille continue

### Objectifs

* pouvoir réexécuter le système régulièrement ;
* mettre à jour les données ;
* détecter les nouveautés ;
* conserver un historique.

### Livrables

* planification locale simple ;
* gestion des dates de dernier contrôle ;
* historique de runs ;
* refresh sélectif des entreprises et sources.

### Critères d’acceptation

* le système peut être relancé sans dupliquer massivement ;
* les éléments nouveaux sont distingués des anciens ;
* les fiches entreprises peuvent être rafraîchies ;
* les logs permettent de prouver l’activité du système.

## Phase 7 — pilotage candidature

### Objectifs

* transformer la veille en actions ;
* suivre les candidatures ;
* documenter la preuve d’effort.

### Livrables

* onglet `applications` complet ;
* génération de recommandations de relance ;
* export de rapports journaliers ou hebdomadaires ;
* vue “next best actions”.

### Critères d’acceptation

* le Google Sheet permet de piloter réellement les candidatures ;
* les prochaines actions sont visibles ;
* l’historique des actions est conservé ;
* le système peut produire un rapport synthétique crédible de l’effort fourni.

---

## 18. Risques principaux

### Risque 1 — vouloir trop d’autonomie trop vite

Un agent navigateur trop autonome dès le début ferait perdre du temps.

### Risque 2 — dépendre d’un seul modèle pour tout

Le système doit pouvoir continuer à fonctionner partiellement si un modèle est indisponible, mal calibré ou trop lent.

### Risque 3 — données sales et doublons

Le dédoublonnage et la normalisation doivent être traités tôt.

### Risque 4 — trop de sources instables

Il faut commencer par les sources structurées et ne crawler agressivement qu’ensuite.

### Risque 5 — Google Sheets comme base primaire

À éviter absolument. Sheets est une vue de pilotage, pas le cœur du système.

---

## 19. Principes de réussite

* prioriser le fonctionnel visible rapidement ;
* viser le volume mais avec une base propre ;
* favoriser les sources structurées avant le crawl libre ;
* garder une architecture simple ;
* séparer collecte, normalisation, enrichissement, scoring et sync ;
* stocker localement avant tout ;
* produire des preuves concrètes d’activité ;
* préférer l’inclusion large à l’exclusion prématurée ;
* traiter Toulouse et sa périphérie technique comme un bassin principal explicite ;
* ne jamais perdre une ESN ni une entreprise qui emploie des développeurs à cause d’un filtrage trop agressif.

---

## 20. Définition de done du MVP crédible

Le MVP est considéré comme crédible quand :

* il alimente automatiquement une base locale d’entreprises et d’offres ;
* il trouve pour une partie importante des entreprises un point de candidature exact ou une voie spontanée plausible ;
* il produit des fiches entreprises enrichies ;
* il alimente un Google Sheet utilisable ;
* il peut être relancé sans repartir de zéro ;
* il permet d’identifier les prochaines actions concrètes ;
* il démontre un effort sérieux, structuré et extensible.

---

## 21. Contraintes AGENTS.md à intégrer pour la suite

Le document doit être utilisé en tenant compte des règles de l’AGENTS.md fourni par l’utilisateur, notamment :

* l’intégrité du repository est prioritaire ;
* l’état green exige l’exécution réelle et réussie de `pnpm build`, `pnpm test` et `pnpm eval` sur l’état courant avant toute affirmation de conformité ;
* aucun artefact généré parasite ne doit être conservé ou commité ;
* aucun commit direct sur `main` ;
* travail systématique sur feature branches ;
* pas d’auto-merge ;
* pas de réécriture d’historique ;
* toute auto-amélioration doit rester bornée, avec hypothèse, plan de patch, résultats de vérification et état d’approbation ;
* si AGENTS.md doit être modifié, cela devra être fait explicitement.

Ces règles devront être reflétées dans la future spécification de repo et dans le workflow de développement.

---

## 22. Suite attendue

Le prochain document à produire après celui-ci doit être une spécification de repo opérationnelle, avec :

* arborescence figée ;
* conventions ;
* modules ;
* commandes CLI ;
* stratégie de tests ;
* stratégie de validation ;
* et découpage de travail compatible avec les contraintes du projet.
