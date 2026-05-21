# 17 - Phase 10 RPG Maker MZ industrial agentic gameplay contract


## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## 1. Contrat gameplay

Le prototype RPG Maker MZ doit prouver que FastJobCrawler est une machine agentique industrielle.
Le joueur pilote des campagnes, pas des candidatures isolées.

## 2. Boucle cible

```text
Doctrine -> Campaign dry-run -> Risk/volume summary -> Real campaign -> Pipeline supervision -> Batch exceptions -> Policy tuning -> Responses/proofs/learning
```

## 3. Actions du joueur

| Action | Portée | API future |
|---|---|---|
| définir doctrine | stratégie | profile/settings/workflow payload |
| créer campagne | opération | workflow start payload |
| lancer dry-run | simulation | workflow dry_run |
| lancer réel | action externe consentie | workflow/game commands + consent gates |
| pause/resume | contrôle machine | `/game/commands/pause`, `/resume` |
| traiter exceptions | batch | applications/forms/learning/preflight future |
| ajuster règle | politique | settings/profile/campaign config future |
| générer preuves | administratif | proof-pack/exports/sheets |

## 4. Modèle de campagne

```yaml
campaign:
  id: string
  name: string
  mode: demo | dry_run | real
  status: draft | queued | running | paused | blocked | completed | failed
  target_roles: list[string]
  target_markets: list[string]
  volume_target: int
  budgets:
    max_sources_expand: int
    max_candidate_promotions: int
    max_sources_crawl: int
    max_cv_generations: int
    max_motivation_letters: int
    max_sends: int
  thresholds:
    min_relevance: float
    auto_send_min_score: float
    human_review_below_score: float
    max_risk: float
  cadence:
    max_sends_per_day: int
    delay_between_sends_seconds: int
  counters:
    sources: int
    openings_discovered: int
    qualified: int
    drafts: int
    ready_to_send: int
    sent: int
    blocked: int
    exceptions: int
    responses: int
```

## 5. Modèle d'exception

```yaml
exception:
  reason: duplicate | low_score | missing_consent | uncertain_recipient | risky_company | generic_letter | smtp_error | unknown_form | source_suspect
  count: int
  severity: info | warning | critical
  suggested_batch_actions:
    - accept_batch
    - reject_batch
    - apply_rule
    - rerun_agent
    - inspect_sample
```

## 6. Verticale jouable minimale

Le MVP doit contenir :

- map command center ;
- doctrine preset ;
- campagne dry-run stub ;
- pipeline counters animés ;
- agent board ;
- exception queue batch ;
- consent console ;
- proof archive stub ;
- journal d'événements.

## 7. Définition du succès

Le prototype est réussi si, en moins de 3 minutes, un testeur comprend :

- qu'il ne fait pas une recherche d'emploi manuelle ;
- qu'il pilote une campagne de masse ;
- que les agents travaillent pour lui ;
- qu'il intervient seulement sur les exceptions ;
- que les actions réelles sont protégées par consentement ;
- que les preuves/export sont une finalité majeure.
