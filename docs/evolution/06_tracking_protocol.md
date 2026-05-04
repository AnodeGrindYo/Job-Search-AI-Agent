# 06 — Protocole de tracking inter-prompts

## Objectif

Ce protocole garantit qu'aucun contexte ne se perd entre les sessions de travail,
quel que soit le nombre de prompts nécessaires. Chaque prompt commence par relire
l'état courant et termine par le mettre à jour.

---

## Fichiers de tracking

### 1. Fichier maître : `tracking/items/EVO-MASTER.md`

Ce fichier contient l'état global de l'évolution. Il est lu au début de chaque prompt.

```markdown
# EVO — Master Tracker

## État courant
- Phase active : 0
- Dernier item complété : aucun
- Item en cours : EVO-0001
- Branche : feature/evo-0001-fastapi-skeleton
- Tests : ✅ (1700 passent)
- Validation : ✅

## Items

| ID | Titre | Status | Branche | Commits |
|----|-------|--------|---------|---------|
| EVO-0001 | FastAPI skeleton | IN PROGRESS | feature/evo-0001-... | — |
| EVO-0002 | Event Bus | PLANNED | — | — |
| EVO-0003 | API Companies read | PLANNED | — | — |
| ... | ... | ... | ... | ... |
```

### 2. Fichiers individuels : `tracking/items/EVO-XXXX-*.md`

Un fichier par item, avec le format standard du projet :

```markdown
# EVO-0001 — FastAPI skeleton + commande serve

## Metadata
- Status: IN PROGRESS
- Phase: 0
- Branch: feature/evo-0001-fastapi-skeleton
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Créer src/app/server/__init__.py, app.py, config.py, dependencies.py
- Créer src/app/cli/serve.py
- GET /api/v1/health → 200
- Ajouter fastapi, uvicorn à pyproject.toml
- Tests unitaires

## Acceptance criteria
- [ ] Serveur se lance via `fastjobcrawler serve`
- [ ] GET /health retourne 200
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log
<!-- Ajouté à chaque session -->

### Session 2025-01-15 14:00
- Créé app.py avec factory pattern
- Créé routes/health.py
- Ajouté test_server_health.py
- Status: tests passent, prêt pour validation

## Verification notes
- `python dev.py test` : Ran 1712 tests, 0 failures
- `python dev.py validate` : OK
- Commits: abc1234, def5678
```

---


## Autorité d'exécution anti-drift

- Le prochain travail ne se déduit jamais du plus grand numéro de phase ni du doc le plus détaillé.
- La seule autorité d'exécution est `tracking/items/EVO-MASTER.md` :
  - `Item en cours (autorité d'exécution)`
  - `Prochain prompt executable (PRIORITE)`
  - `Branche autorisée pour l'item en cours`
- Si `EVO-MASTER.md` dit qu'une chaîne est gelée, les prompts et docs de cette chaîne deviennent du contexte de design, pas une autorisation d'implémenter.
- Les branches historiques `feature/init-0042-universal-onboarding` et `feature/init-0072-discovery-traceability-review` ne doivent jamais être réutilisées pour du nouveau travail.
- Avant d'ouvrir un item, vérifier l'absence de doublons d'ID dans `tracking/items/` et exécuter la validation repo-native de gouvernance.

## Protocole de début de prompt

**Chaque prompt de travail DOIT commencer par ces lectures** :

```
1. Lire tracking/items/EVO-MASTER.md
2. Lire le fichier EVO-XXXX individuel de l'item en cours
3. Lire docs/evolution/README.md (index des docs de conception)
4. Lire AGENTS.md (règles repo)
5. Vérifier git status + branche courante
```

**Si le résumé de conversation est présent**, il contient déjà le contexte.
Dans ce cas, lire uniquement `EVO-MASTER.md` + l'item en cours.

---

## Protocole de fin de prompt

**Chaque prompt de travail DOIT terminer par** :

1. **Mettre à jour l'item individuel** :
   - Ajouter une entrée au work log avec date/heure
   - Mettre à jour les acceptance criteria (cocher les cases faites)
   - Mettre à jour le status si changé

2. **Mettre à jour EVO-MASTER.md** :
   - Status de l'item courant
   - Dernier item complété
   - Résultat de la validation

3. **Git** :
   - Commiter les changements
   - Pousser vers le remote
   - Reporter la branche et les commits dans le fichier tracking

4. **Reporter à l'utilisateur** :
   - Format structuré (TARGET / INSPECTION / FILES CHANGED / VALIDATION / RESULT / NEXT STEP)
   - Ce qui a été fait
   - Ce qui reste
   - Prochain item à attaquer

---

## Règles anti-perte de contexte

### R1 : Pas de travail fantôme
Tout changement de code doit être reflété dans un fichier tracking.
Pas de "j'ai aussi fait X" sans mise à jour du tracking.

### R2 : Un item à la fois
Ne pas travailler sur EVO-0005 si EVO-0004 n'est pas DONE.
Exception : si deux items sont explicitement indépendants et dans la même phase.

### R3 : Validation avant DONE
Un item n'est DONE que quand :
- `python dev.py validate` a été exécuté sur l'état actuel
- Le résultat est reporté dans le fichier tracking
- Le code est commité ET poussé

### R4 : Branche par item
Chaque EVO-XXXX utilise sa propre branche `feature/evo-XXXX-short-name`.
La branche précédente doit être mergée (ou au moins validée) avant de commencer la suivante.

### R5 : Docs de conception = source de vérité
Si l'implémentation diverge d'un doc de conception (ex: `04_api_layer.md`),
le doc doit être mis à jour. Les docs ne doivent jamais devenir obsolètes.

### R6 : Session memory
À la fin de chaque prompt, sauver un résumé dans `/memories/session/evo-progress.md`
avec :
- Item courant
- Ce qui a été fait
- Ce qui reste
- Bloqueurs éventuels

---

## Séquence type d'un prompt de travail

```
┌─ DÉBUT DU PROMPT ──────────────────────────────────────┐
│                                                          │
│  1. Lire EVO-MASTER.md → identifier item courant         │
│  2. Lire EVO-XXXX individuel → scope et acceptance       │
│  3. Lire docs de conception pertinents si nécessaire     │
│  4. git status → vérifier branche et état                │
│                                                          │
├─ TRAVAIL ────────────────────────────────────────────────┤
│                                                          │
│  5. Implémenter le scope de l'item                       │
│  6. Écrire les tests                                     │
│  7. python dev.py test → vérifier                        │
│  8. python dev.py validate → valider                     │
│                                                          │
├─ FIN DU PROMPT ──────────────────────────────────────────┤
│                                                          │
│  9. Mettre à jour EVO-XXXX (work log, criteria, status)  │
│ 10. Mettre à jour EVO-MASTER.md                          │
│ 11. git add + commit + push                              │
│ 12. Mettre à jour /memories/session/evo-progress.md      │
│ 13. Reporter au format structuré                         │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

---

## Reprise après longue interruption

Si le contexte conversationnel est perdu (nouveau chat, crash, etc.) :

1. Lire `tracking/items/EVO-MASTER.md` — donne l'état global
2. Lire le fichier de l'item en cours — donne le scope et le work log
3. Lire `/memories/session/evo-progress.md` si existant — donne le dernier état
4. Lire `docs/evolution/README.md` — rappelle l'architecture globale du projet
5. `git log --oneline -10` — voir les derniers commits
6. `git status` — voir s'il y a du travail non commité
7. Reprendre là où ça s'est arrêté

Ce protocole est auto-suffisant : même sans conversation summary,
un agent peut reprendre le travail en lisant uniquement les fichiers tracking.

---

## Convention de nommage

- Branches : `feature/evo-XXXX-short-description`
- Commits : `EVO-XXXX: description courte`
- Tests : `tests/test_server_*.py` pour les tests API, `ui/src/**/*.test.tsx` pour le frontend
- Tracking files : `tracking/items/EVO-XXXX-short-description.md`
