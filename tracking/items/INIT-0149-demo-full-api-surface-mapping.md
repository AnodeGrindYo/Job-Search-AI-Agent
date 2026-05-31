# INIT-0149 - demo.html : mapping complet de l'API (173+ endpoints → 5% actuellement)

## Metadata
- Status: IN PROGRESS
- Phase: commercial readiness / interface utilisable
- Branch: dev

## Constat
demo.html ne couvre que ~9 endpoints sur 173+. Tout le cœur du produit est
implémenté côté API/CLI mais totalement invisible dans l'UI.
Source : audit complet mené le 2026-05-31.

## Surfaces critiques pour la commercialisation (ordre de priorité)

### P0 — Sans ça, le produit ne peut pas être montré à un utilisateur

#### Offres d'emploi (section 3)
- [ ] `GET /openings` — liste paginée avec score, titre, entreprise, statut, filtre
- [ ] `GET /openings/{id}` — détail d'une offre : description, URL, salaire, remote
- [ ] Bouton "Générer candidature" sur chaque offre → `POST /cv/generate` + lettre

#### Candidatures (section 3/4)
- [ ] `GET /applications` — liste réelle avec statut, date, canal, score
- [ ] `GET /applications/{id}` — détail : lettre, CV, entreprise, historique
- [ ] `POST /applications` — créer une candidature depuis une offre
- [ ] `PATCH /applications/{id}` — mettre à jour le statut
- [ ] `PUT /applications/{id}/letter` — éditer/regénérer la lettre
- [ ] `POST /applications/{id}/send` — envoyer avec consentement dry-run
- [ ] `POST /applications/{id}/followup` — planifier un suivi

#### CV (section 7)
- [ ] `POST /cv/generate` — générer un CV adapté pour une offre spécifique
- [ ] `GET /cv/documents` — liste des CVs générés avec scores ATS
- [ ] `GET /cv/documents/{id}/pdf` — télécharger le PDF

#### Dashboard (section 5)
- [ ] `GET /dashboard` — snapshot complet : funnel, pipeline, compteurs réels
- [ ] `GET /analytics/funnel` — entonnoir avec taux de conversion réels
- [ ] `GET /analytics/pipeline` — performance workflow en temps réel

### P1 — Nécessaire pour démontrer la valeur aux bêta-testeurs

#### Qualification (section 2)
- [ ] `GET /qualification/queue` — offres en attente
- [ ] `GET /qualification/matched` — offres qualifiées
- [ ] `GET /qualification/rejected` — offres rejetées avec raisons
- [ ] `GET /qualification/stats` — métriques riches
- [ ] `GET /profile/skill-gaps` — analyse des écarts de compétences

#### Entreprises (nouveau panel)
- [ ] `GET /companies` — liste avec intelligence et statuts
- [ ] `GET /companies/{id}/intelligence` — résumé LLM, signaux tech, angle
- [ ] `GET /companies/{id}/openings` — offres ouvertes d'une entreprise
- [ ] `GET /companies/{id}/applications` — candidatures envoyées chez eux

#### Interview (section 6)
- [ ] `GET /interview/upcoming` — entretiens planifiés
- [ ] `POST /interview/schedule` — planifier un entretien après réponse positive
- [ ] `GET /interview/{id}/company-brief` — brief entreprise avant entretien
- [ ] `POST /interview/{id}/salary-prep` — préparation négociation salariale
- [ ] `POST /interview/{id}/simulate` — démarrer simulation LLM (INIT-0144)
- [ ] `POST /interview/{id}/simulate/respond` — répondre à une question
- [ ] `GET /interview/{id}/simulate/feedback` — feedback par réponse
- [ ] `GET /interview/techniques` — bibliothèque de techniques STAR

#### Apprentissage (section 8)
- [ ] `GET /learning/feedback/summary` — tendances réelles
- [ ] `POST /learning/feedback` — enregistrer un feedback de candidature
- [ ] `GET /learning/feedback` — historique des feedbacks

### P2 — Valeur ajoutée pour les utilisateurs avancés

#### Analytics détaillées
- [ ] `GET /analytics/sources` — métriques par source (yield, erreurs)
- [ ] `GET /analytics/discovery` — découverte de sources
- [ ] `GET /analytics/machine` — métriques ML scoring

#### Workflow avancé
- [ ] `GET /workflow/runs` — historique des runs
- [ ] `GET /workflow/runs/{id}` — détail d'un run avec steps
- [ ] `POST /workflow/artifacts/generate-letters` — générer toutes les lettres en batch
- [ ] `POST /workflow/artifacts/convert-letters-pdf` — convertir en PDFs

#### GitHub Skills
- [ ] `PUT /github/skills/token` — configurer le token GitHub
- [ ] `POST /github/skills/extract` — extraire les compétences des repos
- [ ] `GET /github/skills/skills` — compétences détectées avec scores

#### Onboarding wizard (beta)
- [ ] `GET /auth/onboarding` → afficher l'état du wizard avec progression
- [ ] Wizard identity → profile → consent dans l'UI (INIT-0133 backend existe)

## Critères de validation P0 (bloquants)
- [ ] Un utilisateur peut voir la liste de TOUTES ses offres qualifiées avec scores
- [ ] Un utilisateur peut générer un CV + lettre pour une offre en 1 clic
- [ ] Un utilisateur peut voir et mettre à jour le statut de ses candidatures
- [ ] Les analytics (section 5) montrent de vraies données depuis l'API, pas des mocks
- [ ] La section 4 (suivi en direct) utilise `GET /applications` avec filtres

## Implémentation suggérée

Ne pas réécrire demo.html from scratch. Approche :
1. Section 3 : remplacer le panel "Offres qualifiées" statique par `GET /openings` réel + bouton générer
2. Section 4 : `GET /applications` avec filtres, statuts, et actions inline
3. Section 5 : `GET /dashboard` + `GET /analytics/funnel` pour les vrais chiffres
4. Section 7 : `GET /cv/documents` + `POST /cv/generate` + download PDF
5. Section 6 : `GET /interview/upcoming` + simulation complète LLM
