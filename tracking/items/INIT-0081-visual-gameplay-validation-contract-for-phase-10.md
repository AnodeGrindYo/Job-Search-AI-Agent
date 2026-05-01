# INIT-0081 - Visual and gameplay validation contract for phase 10

## Metadata
- Status: SUPERSEDED
- Phase: support
- Branch: -
- Related docs: docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/EVO-0046-desktop-game-shell-and-local-host-launcher-bridge.md, tracking/items/EVO-0047-host-side-model-center-as-a-game-adjacent-surface.md, tracking/items/EVO-0048-mobile-companion-control-surfaces.md, tracking/items/EVO-0049-device-pairing-and-remote-command-security.md
- Depends on: INIT-0079, INIT-0080

## Scope
- Definir la couche de validation repo-native des items jeu/UI/natifs au-dela de la plomberie technique.
- Formaliser les familles de tests attendues : import/scene/runtime, resize, golden images, captures deterministes, replays d'interaction, changements d'etat visibles, lisibilite, feedback perceptible, et verification de ce qu'un humain voit reellement.
- Propager ces attentes dans `docs/evolution/07_execution_system.md`, `docs/evolution/08_prompt_catalog.md`, et les trackers phase 10.
- Poser le vocabulaire de verification pour Codex/Copilot : quelle capture produire, quel replay lancer, quelles assertions visibles documenter.

## Out of scope
- Aucune implementation complete du harness de replay/capture sur tous les ecrans dans cet item support.
- Aucun test de performance avance ou telemetrie produit a grande echelle.
- Aucun asset generation pass.

## Acceptance criteria
- [ ] Le systeme d'execution precise que les items jeu/UI/natifs doivent valider ce qu'un humain voit, pas seulement ce qui build.
- [ ] Le prompt catalog phase 10 mentionne explicitement les captures deterministes, golden images, resize tests, et replays d'interaction.
- [ ] Les trackers phase 10 concernes reprennent des `Acceptance criteria` et `Prompt slices` compatibles avec ces validations visibles.
- [ ] Le contrat reste borne et n'invente pas un framework de test deja present si ce n'est pas encore le cas.

## Prompt slices
- A: inspecter les besoins de verification de la stack jeu/native et definir la taxonomie de tests.
- B: injecter ce contrat dans les docs et trackers concernes.
- C: valider la coherence du tracking, commit, push, et confirmer CI.

## Work log
### Session 2026-05-01
- Tracker initialise pour empecher les futurs items phase 10 de se contenter d'assertions techniques non visibles.

### Session 2026-05-02
- Superseded by `INIT-0087`, which expands the visual/gameplay validation contract into deterministic captures, golden images, resize matrix, replay checks, readability, and human-visible assertions.

## Verification notes
- Superseded by the corrective docs/tracking integration, not executed as an implementation item.

## Follow-up notes
- Use `INIT-0087` and `EVO-0064` for the executable validation harness path.
