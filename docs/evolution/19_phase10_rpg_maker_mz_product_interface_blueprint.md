# 19 - Phase 10 RPG Maker MZ product interface blueprint — corrected agentic version


## Correction critique de cadrage

FastJobCrawler n'est pas une recherche d'emploi manuelle gamifiée.
FastJobCrawler est une machine agentique de prospection et candidature industrielle.

Le joueur ne doit pas traiter les candidatures une par une dans le flux normal.
Le flux normal est : stratégie -> campagne -> lots -> agents -> supervision -> exceptions -> apprentissage -> preuves.

Règle absolue : l'interface peut permettre le contrôle fin, mais elle ne doit jamais imposer une validation humaine candidature par candidature pour les cas de routine.
La revue humaine doit être réservée aux exceptions, aux risques, aux seuils faibles, aux conflits de règles et aux cas à forte valeur.


## 1. Interface product layer

The RPG Maker MZ prototype is an interface layer for an industrial agentic product.
It must expose and explain the machine, not replace the backend.

## 2. Main screens

| Screen | Primary question | Primary action |
|---|---|---|
| Status Hall | Is the machine safe/ready/running? | choose intervention |
| Strategy Room | What should the machine optimize for? | edit doctrine |
| Campaign Control | What campaign is running? | dry-run/launch/pause |
| Agent Operations | Which agent is blocked or overloaded? | inspect queues |
| Pipeline Floor | Where is the throughput bottleneck? | inspect stage |
| Exception Review | What needs human judgment? | resolve batch |
| Observability | What works and what fails? | tune policy |
| Proof Archive | What can be exported/proven? | generate proof |
| Consent Safety | What real-world powers are enabled? | grant/revoke permissions |

## 3. Information architecture

```text
Global status
  -> Active campaign
    -> Pipeline stage counters
      -> Agent workloads
        -> Exception groups
          -> Batch actions
            -> Proof/learning outcomes
```

## 4. Normal operation

In normal operation, the player launches or resumes campaigns and monitors machine throughput.
Individual detail views are available, but they are not mandatory to progress.

## 5. Consent operation

Actions that touch real external systems must remain explicit:

- network access;
- LLM usage;
- sending email;
- Google Sheets writes;
- personal data exports.

The prototype may show these as locked consoles until consent exists.
