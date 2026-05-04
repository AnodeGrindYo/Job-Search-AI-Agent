# 07 - Systeme d'execution concret

## Objectif

Ce document transforme le plan d'evolution en systeme de travail persistant.
Si un nouveau chat s'ouvre, l'agent doit pouvoir reprendre depuis les fichiers
du depot sans reconstituer la strategie depuis zero.

Ce systeme repose sur 4 artefacts persistants :

1. `tracking/items/EVO-MASTER.md`
2. `tracking/items/EVO-XXXX-*.md`
3. `memories/session/evo-progress.md`
4. `docs/evolution/08_prompt_catalog.md`

## Source de verite

Ordre de priorite en cas de conflit :

1. `AGENTS.md`
2. `docs/evolution/00_vision.md`
3. `docs/evolution/02_target_architecture.md`
4. `docs/evolution/04_api_layer.md`
5. `docs/evolution/05_implementation_roadmap.md`
6. `tracking/items/EVO-MASTER.md`
7. `tracking/items/EVO-XXXX-*.md`
8. `memories/session/evo-progress.md`

Si un item ou un prompt diverge de la vision ou de l'architecture, il faut
mettre a jour le tracking ou la doc avant d'implementer.


## Autorité d'exécution anti-drift

- Le prochain travail ne se déduit jamais du plus grand numéro de phase ni du doc le plus détaillé.
- La seule autorité d'exécution est `tracking/items/EVO-MASTER.md` :
  - `Item en cours (autorité d'exécution)`
  - `Prochain prompt executable (PRIORITE)`
  - `Branche autorisée pour l'item en cours`
- Si `EVO-MASTER.md` dit qu'une chaîne est gelée, les prompts et docs de cette chaîne deviennent du contexte de design, pas une autorisation d'implémenter.
- Les branches historiques `feature/init-0042-universal-onboarding` et `feature/init-0072-discovery-traceability-review` ne doivent jamais être réutilisées pour du nouveau travail.
- Avant d'ouvrir un item, vérifier l'absence de doublons d'ID dans `tracking/items/` et exécuter la validation repo-native de gouvernance.

## Fichiers persistants obligatoires

### Master tracker

`tracking/items/EVO-MASTER.md` doit toujours contenir :

- phase active
- dernier item complete
- prochain prompt executable
- branche courante
- dernier etat de validation
- table des items
- notes d'ordre d'execution si la roadmap technique differe de la roadmap produit

### Item tracker

Chaque item `EVO-XXXX` doit avoir un fichier individuel avant son execution
effective, ou etre cree au moment ou il devient l'item courant.

Le fichier individuel doit contenir au minimum :

- metadata
- scope
- out of scope
- acceptance criteria
- prompt slices
- work log
- verification notes
- follow-up notes

### Memoire de session

`memories/session/evo-progress.md` est le resume ultra-court de reprise. Il doit
pouvoir etre lu en moins d'une minute.

Il contient :

- item courant
- tranche courante
- ce qui est fait
- ce qui reste
- blocages
- prochaines commandes ou validations

### Catalogue de prompts

`docs/evolution/08_prompt_catalog.md` contient des prompts copiables. Chaque
prompt doit rester borne et ne viser qu'un seul item ou une seule tranche.

Si un zip externe de planning, prompts, assets, ou validations est fourni par
l'utilisateur, il ne devient pas source de verite automatiquement. Son contenu
doit etre re-exprime dans `docs/evolution/08_prompt_catalog.md`, les trackers
concernes, et la memoire de session avant implementation.

## Regles anti-drift

### R1 - Un seul item actif

Un seul `EVO-XXXX` peut etre `IN PROGRESS`.

### R2 - Une seule tranche active

Chaque item est decoupe en tranches :

- `A` : inspection, contrats, scaffolding
- `B` : implementation bornee
- `C` : tests, validation, tracking, commit, push

Tranches additionnelles autorisees :

- `D` : schema DB, migration, ou contrat runtime/assets si l'item touche une stack jeu/native
- `E` : frontend, integration multi-couches, ou validation visuelle/gameplay si l'item touche une surface jouable

### R3 - Pas de tranche trop large

Une tranche doit etre redecomposee si elle touche :

- plus de 5 fichiers
- plus d'une table DB
- plus d'un endpoint REST
- plus d'un canal WebSocket
- plus d'une page UI

### R4 - Validation avant progression

On ne passe pas a la tranche suivante si la tranche courante n'a pas :

- ses tests de scope
- `python dev.py test`
- `python dev.py validate`
- son tracking mis a jour

Pour un item UI, jeu, ou natif, la validation ne peut pas se limiter a de la
plomberie. Elle doit aussi inclure, quand le scope le justifie :

- tests de scene/import/rendu deterministes
- tests de resize sur les resolutions desktop canoniques
- captures ou golden images avec assertions visibles par un humain
- replays d'interaction ou scenarii bornes quand le gameplay ou les etats UI changent
- notes de verification qui decrivent ce qu'un humain voit reellement a l'ecran

### R5 - Le CLI reste stable

Tout item d'evolution est additif tant que possible. Une regression CLI bloque
la progression.

### R6 - Pas de changement fantome

Toute modification code, doc, schema ou prompt doit apparaitre dans :

- un fichier suivi
- un item de tracking
- un commit

### R7 - Les prompts futurs restent repo-native

Les catalogues de prompts externes, listes d'assets, et plans de batch peuvent
servir de matiere d'entree, mais les prompts executables pour Codex/Copilot
doivent etre rattaches au depot via :

- `docs/evolution/08_prompt_catalog.md`
- les `Prompt slices` des items concernes
- `memories/session/evo-progress.md` si cela change le prochain prompt executable

## Ordre d'execution corrige

L'ordre suivant est impose pour eviter les contradictions entre les docs :

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 5
7. `EVO-0024`
8. `EVO-0030`
9. `EVO-0031`
10. `EVO-0032`
11. `EVO-0025`
12. `EVO-0026`
13. `EVO-0027`
14. `EVO-0028`
15. `EVO-0033`
16. `EVO-0029`
17. `EVO-0034`
18. `EVO-0035`
19. `EVO-0036`
20. `EVO-0037`
21. `EVO-0038`
22. `EVO-0039`
23. `EVO-0040`
24. `EVO-0041`
25. `EVO-0042`
26. `INIT-0079` a `INIT-0082` comme historique du premier rebaseline mince, maintenant supersede
27. `INIT-0083`
28. `INIT-0084`
29. `INIT-0085`
30. `INIT-0086`
31. `INIT-0087`
32. `INIT-0088`
33. `INIT-0089`
34. `EVO-0046`
35. `EVO-0047`
36. `EVO-0048`
37. `EVO-0049`
38. `EVO-0050`
39. `EVO-0051`
40. `EVO-0052`
41. `EVO-0053`
42. `EVO-0054`
43. `EVO-0055`
44. `EVO-0056`
45. `EVO-0057`
46. `EVO-0058`
47. `EVO-0059`
48. `EVO-0060`
49. `EVO-0061`
50. `EVO-0062`
51. `EVO-0063`
52. `EVO-0064`
53. `EVO-0065`
54. `EVO-0043`
55. `EVO-0044`
56. `EVO-0045`

Motif de correction :

- le CV cible doit exister avant une candidature autonome complete
- le profil utilisateur doit exister avant la qualification et les candidatures
- l'auto-apprentissage n'a de sens qu'apres production de resultats
- le premier rebaseline phase 10 (`INIT-0079` a `INIT-0082`) est historique
  mais insuffisant ; la corrective support chain `INIT-0083` a `INIT-0089`
  doit verrouiller la topologie Godot, les ecrans, les assets/import, la
  validation visuelle/gameplay, la parallelisation et les prompts repo-native
  avant la chaine `EVO-0050` a `EVO-0065`

## Protocoles de debut et de fin

### Debut de prompt

Lire dans cet ordre :

1. `AGENTS.md`
2. `tracking/items/EVO-MASTER.md`
3. l'item `EVO-XXXX` courant
4. `memories/session/evo-progress.md` si present
5. `docs/evolution/README.md`
6. `docs/evolution/07_execution_system.md`
7. `docs/evolution/08_prompt_catalog.md`
8. les docs de conception strictement necessaires a l'item
9. `git status --short --branch`
10. `git branch --show-current`

### Fin de prompt

Mettre a jour dans cet ordre :

1. `tracking/items/EVO-XXXX-*.md`
2. `tracking/items/EVO-MASTER.md`
3. `memories/session/evo-progress.md`
4. commit
5. push
6. rapport utilisateur

## Prompts de controle

### Prompt de reprise de session

```markdown
Lis `AGENTS.md`, `tracking/items/EVO-MASTER.md`, l'item EVO courant, `memories/session/evo-progress.md`, `docs/evolution/07_execution_system.md` et `docs/evolution/08_prompt_catalog.md`. Verifie `git status --short --branch` et `git branch --show-current`. Resume uniquement : item courant, tranche courante, blocages, prochaines validations, prochain prompt a executer. Ne code rien tant que l'etat n'est pas coherent.
```

### Prompt de verrouillage avant implementation

```markdown
Travaille uniquement sur la tranche indiquee dans `tracking/items/EVO-MASTER.md`. Refuse toute extension de scope. Si la tranche touche plus d'une couche, redecompose-la avant d'implementer. Mets a jour le tracking avant toute declaration de fin.
```

### Prompt de cloture de tranche

```markdown
Termine uniquement la tranche courante. Execute les validations requises, mets a jour l'item individuel, le master tracker et `memories/session/evo-progress.md`, puis commit et push. Ne passe pas a la tranche suivante dans ce meme prompt.
```

## Definition du prochain prompt

Le prochain prompt executable est le premier prompt dont toutes les conditions
suivantes sont vraies :

- item precedent termine ou explicitement bloque
- tranche precedente closee
- tracking a jour
- aucune validation requise manquante
- aucune contradiction de doc non resolue

Le master tracker doit toujours donner ce prochain prompt.

## Structure recommandee d'un item

Chaque item doit suivre cette structure :

```markdown
# EVO-XXXX - Titre

## Metadata
- Status:
- Phase:
- Branch:
- Related docs:

## Scope
- ...

## Acceptance criteria
- [ ]

## Prompt slices
- A:
- B:
- C:

## Work log
### Session YYYY-MM-DD HH:MM
- ...

## Verification notes
- ...

## Follow-up notes
- ...
```

## Notes de gouvernance

- `EVO-0022` ne doit pas reintroduire une cible PWA comme produit principal.
- Les noms `user_profile` et `user_profiles` doivent etre normalises avant la phase 6.
- Les noms `evidence_harvest` et `company_evidence_harvest` doivent etre normalises avant implementation d'API ou de pipeline autour de ces etapes.
## Phase 10 game-mode execution extension

### Why the default rules are extended

Phase 10 is no longer only backend + web UI + mobile planning. It now includes a true desktop game client with scenes, assets, room composition, interaction feedback, and human-visible validation. That requires stronger execution rules.

The persistent reference docs for this mode are:
- `docs/evolution/09_phase10_godot_game_architecture.md`
- `docs/evolution/10_phase10_screen_gameplay_spec.md`
- `docs/evolution/11_phase10_asset_pipeline_and_import.md`
- `docs/evolution/12_phase10_visual_gameplay_validation.md`

### Extended slice semantics for game items

The default slice letters remain valid, but for phase 10 game items they mean:

- `A` : contracts, topology, scaffolding, state ownership
- `B` : bounded runtime implementation or bridge implementation
- `C` : interaction logic, screen behavior, or scene wiring
- `D` : import/data/asset/runtime binding when needed
- `E` : visual validation, gameplay validation, tracking close, and final bounded polish

A phase 10 item may stop at `A/B/C` if `D/E` are honestly not needed yet, but it must say so explicitly.

### Additional anti-drift rules for phase 10

#### G1 - No final-screen claims without runtime ownership
A screen is not "done" if it only exists as a static mockup. The item must define:
- which scene owns it,
- where its state comes from,
- how it receives updates,
- how a human-visible interaction changes it.

#### G2 - No asset-driven drift
Art prompts, generated assets, and import rules must be linked back to tracked items. No important batch may float outside the repo-native planning system without a corresponding tracking reference.

#### G3 - No invisible validation claims
For phase 10 screens, validation is incomplete if it only proves:
- import success,
- no exception,
- API success.

It must also define what a human can visibly perceive.

#### G4 - Resize is part of correctness
A phase 10 screen item is not valid if it only works at one lucky desktop size. The item must define its expected behavior for the resize matrix.

#### G5 - Gameplay is not just plumbing
If an item claims gameplay, it must specify:
- player-visible inputs,
- player-visible outputs,
- visible feedback loops,
- success and failure cues.

### Validation classes for phase 10

Every phase 10 implementation item should specify which of these apply:

1. **contract tests**
2. **runtime smoke tests**
3. **visual capture tests**
4. **interaction replay tests**
5. **resize matrix tests**
6. **human-visible acceptance review**

### Phase 10 persistence and tracking expectations

In addition to the standard four persistent artifacts, phase 10 work should keep the new docs 09 through 12 aligned whenever the architecture, screen inventory, asset pipeline, or visual validation strategy changes materially.
