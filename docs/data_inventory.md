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
