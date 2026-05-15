# EVO-0078 - Priorisation skills vers offres

## Metadata
- Status: PLANNED
- Phase: 14
- Branch: feature/evo-0078-skills-offer-prioritization
- Depends on: EVO-0073, EVO-0074, EVO-0075
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le scoring actuel trie surtout par titre et localisation. Les competences utilisateur enrichies par GitHub, CV, dialogue et recherche de formations doivent servir a ordonner les candidatures possibles pour traiter d'abord les plus pertinentes.

Cette priorisation ne doit pas devenir un filtre. Le produit vise le volume industriel : broad inclusion before filtering.

## Regle produit absolue

- Le score skills sert a classer, ordonner et prioriser.
- Il ne doit jamais filtrer, exclure, reduire le nombre de candidatures, empecher la generation de lettre, empecher l'entree en queue, ou empecher l'envoi.
- En cas d'egalite, d'absence de competences, ou de score inconnu, l'offre reste candidate ; elle est seulement classee plus bas avec une raison explicite.

## Scope

### Inspection obligatoire
- Lire `src/app/scoring/scorer.py`, `src/app/github_skills/persistence.py`, `src/app/profile/*`, `src/app/applier/letter_engine.py`, `src/app/applier/queue.py`.
- Verifier comment `job_openings.relevance_score` est calcule et trie aujourd'hui.
- Verifier les tests `test_scorer*`, `test_applier_candidate_generation_step.py` et les tests de queue.

### Priorisation
- Ajouter un score de priorisation skills/offre separe ou explicitement compose.
- Utiliser les competences utilisateur disponibles : GitHub skills, CV/profile skills, enrichissements phase 13 si presents.
- Stocker ou retourner des raisons auditables.
- Trier la generation de candidatures et/ou la queue par ce score.
- Preserver strictement le cardinal des candidatures eligibles.

### Hors scope
- Changer les canaux email/webform/api.
- Ajouter de nouvelles sources de crawl.
- Introduire un filtre exclusif ou un seuil bloquant.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0078 - Priorisation skills vers offres
BRANCHE AUTORISEE : feature/evo-0078-skills-offer-prioritization

OBJECTIF : Ordonner les candidatures possibles par correspondance competences utilisateur -> offre afin de traiter d'abord les meilleures opportunites.

REGLE PRODUIT ABSOLUE :
- Le score skills sert a classer, ordonner et prioriser.
- Il ne doit JAMAIS filtrer, exclure, reduire le nombre de candidatures, empecher la generation de lettre, empecher l'entree en queue, ou empecher l'envoi.
- En cas d'egalite, d'absence de competences, ou de score inconnu, l'offre reste candidate ; elle est seulement classee plus bas avec une raison explicite.

INSPECTION OBLIGATOIRE :
- Lire src/app/scoring/scorer.py, src/app/github_skills/persistence.py, src/app/profile/*, src/app/applier/letter_engine.py, src/app/applier/queue.py.
- Verifier comment job_openings.relevance_score est calcule et trie aujourd'hui.
- Verifier les tests test_scorer*, test_applier_candidate_generation_step.py et tests de queue.

SCOPE BORNE :
- Ajouter un score de priorisation skills/offre separe ou explicitement compose, auditables par raisons.
- Utiliser les competences utilisateur disponibles (GitHub skills, CV/profile skills, enrichissements phase 13 si presents).
- Trier la generation de candidatures et/ou la queue par ce score, sans changer le cardinal des candidatures eligibles.
- Ajouter des tests prouvant que le tri change l'ordre mais ne supprime aucune candidature eligible.

HORS SCOPE :
- Changer les canaux email/webform/api.
- Ajouter de nouvelles sources de crawl.
- Introduire un filtre exclusif ou un seuil bloquant.

VALIDATION :
- Lancer les tests unittest cibles incluant un test "no drop / same candidate count".
- Lancer python dev.py validate avant de revendiquer l'item pret.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] Un score de priorisation skills/offre existe avec raisons auditables.
- [ ] La generation de candidatures et/ou la queue utilise ce score pour l'ordre.
- [ ] Aucun candidat eligible n'est supprime par le score.
- [ ] Un test prouve que le tri change l'ordre sans changer le nombre de candidatures.
- [ ] Absence de seuil bloquant ou filtre exclusif lie au score skills.
- [ ] `python dev.py validate` passe.

## Work log
(en attente d'execution)
