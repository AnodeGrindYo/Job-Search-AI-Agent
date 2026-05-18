# EVO-0083 - Throughput génération candidatures : budget cycle + skip + mesure

## Metadata
- Status: NOT STARTED
- Phase: 15
- Branch: feature/evo-0083-candidate-generation-throughput
- Depends on: EVO-0081 (besoin de ≥ 200 offres disponibles pour mesurer réellement)
- Related docs: tracking/items/EVO-0080-product-scaling-diagnostic.md, tracking/items/EVO-MASTER.md

## Contexte

Sur 259 offres disponibles en DB, le nombre de candidatures draft générées par cycle autopilot n'est pas mesuré. La génération LLM séquentielle d'une lettre de motivation par offre est le goulot principal pour atteindre 200+ candidatures par cycle dans un délai raisonnable.

EVO-0079 a résolu le volume crawl. EVO-0081 amène les sources. Ce slice rend la génération exploitable à l'échelle.

## Scope

### Inspection obligatoire
- Lire `src/app/applier/candidate_generation.py` (ou équivalent EVO-0025) — comprendre le flux de génération d'une candidature depuis une offre.
- Lire `src/app/workers/continuous.py` step `candidate_generation` et `auto_apply`.
- Lire `src/app/applier/letter_engine.py` — comprendre comment le LLM est appelé et si des timeouts existent.
- Vérifier comment `--max-auto-applications` est transmis et utilisé par rapport à `candidate_generation`.
- Mesurer le temps réel de génération d'une lettre avec le modèle local configuré.

### Budget cycle génération
- Ajouter un paramètre `--max-letters-per-cycle` (entier, défaut = None = illimité) à `workflow run-continuously` et `workflow autopilot`.
- Le step `candidate_generation` doit respecter ce budget : générer au plus N lettres par cycle.
- Le budget doit être transmis jusqu'à `candidate_generation` via `CycleBudget` (analogie avec `max_auto_applications`).
- Si le budget est atteint, le step se termine proprement (pas d'exception) et rapporte combien de lettres ont été générées vs combien d'offres restaient.

### Mécanisme de skip cooldown
- Si une offre a déjà eu une tentative de génération de lettre échouée dans les dernières 24h (paramétrable), ne pas la retenter dans le cycle courant.
- Ajouter un champ `letter_generation_attempted_at` ou utiliser un champ existant pour tracer la dernière tentative.
- Le skip doit être auditable : logger les offres skippées avec la raison.

### Mesure et rapport de throughput
- Le step `candidate_generation` doit reporter dans son résumé :
  - `offers_eligible` : offres éligibles (sans lettre, hors cooldown, hors budget).
  - `letters_generated` : lettres effectivement générées.
  - `letters_failed` : tentatives échouées.
  - `letters_skipped_cooldown` : offres ignorées pour cooldown.
  - `letters_skipped_budget` : offres ignorées pour budget.
  - `elapsed_seconds` : temps total du step.
- Ces métriques doivent être disponibles dans la réponse API `GET /api/v1/workflow/status` après un cycle.

### Tests
- Tests unitaires couvrant :
  - Budget `--max-letters-per-cycle = 5` génère au plus 5 lettres même si 20 offres sont éligibles.
  - Skip cooldown : offre avec `letter_generation_attempted_at` < 24h n'est pas retentée.
  - Rapport de throughput contient les 6 champs.
  - Budget à 0 génère 0 lettre sans exception.

### Hors scope
- Parallélisation des appels LLM (risque de corruption DB si non géré — reporter en item dédié si nécessaire).
- Changement du modèle LLM.
- Génération de CV (séparé de la lettre).

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0083 - Throughput génération candidatures : budget cycle + skip + mesure
BRANCHE AUTORISEE : feature/evo-0083-candidate-generation-throughput

OBJECTIF : Rendre la génération de lettres de motivation exploitable à l'échelle en ajoutant un budget de cycle, un cooldown de skip, et un rapport de throughput mesurable.

INSPECTION OBLIGATOIRE :
- Lire src/app/applier/candidate_generation.py — flux génération depuis une offre.
- Lire src/app/workers/continuous.py step candidate_generation.
- Lire src/app/applier/letter_engine.py — comment le LLM est appelé, timeouts éventuels.
- Vérifier comment CycleBudget et max_auto_applications sont utilisés comme modèle.

SCOPE BORNE :
1. Ajouter --max-letters-per-cycle (entier, défaut None) à workflow run-continuously et autopilot, transmis via CycleBudget jusqu'à candidate_generation.
2. Ajouter un skip cooldown 24h pour les offres dont la génération a déjà échoué récemment (champ letter_generation_attempted_at ou équivalent).
3. Le step candidate_generation reporte : offers_eligible, letters_generated, letters_failed, letters_skipped_cooldown, letters_skipped_budget, elapsed_seconds. Disponible dans GET /api/v1/workflow/status.
4. Ajouter tests unitaires couvrant budget, skip cooldown, rapport.

HORS SCOPE :
- Parallélisation LLM.
- Changement modèle LLM.
- Génération de CV.

VALIDATION :
- Mesurer sur le DB diagnostique : temps pour générer 20 lettres, nombre de lettres générées avec budget = 20.
- Lancer tests cibles.
- Lancer python dev.py validate.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] `--max-letters-per-cycle` est reconnu par `workflow autopilot` et respecté par le step `candidate_generation`.
- [ ] Le skip cooldown 24h empêche la re-tentative des offres récemment échouées.
- [ ] Le rapport du step contient les 6 métriques de throughput.
- [ ] Budget à 0 génère 0 lettre sans exception.
- [ ] Tests unitaires budget + cooldown + rapport passent.
- [ ] `python dev.py validate` passe.
- [ ] Commit + push sur `feature/evo-0083-candidate-generation-throughput`.

## Work log
_(à remplir lors de l'exécution)_

## Verification notes
_(à remplir lors de la validation)_

## Follow-up notes
- Si le throughput reste insuffisant (<10 lettres/minute), évaluer la parallélisation LLM dans un item dédié post-EVO-0083.
