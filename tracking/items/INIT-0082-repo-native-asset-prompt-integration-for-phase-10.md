# INIT-0082 - Repo-native asset prompt integration for phase 10

## Metadata
- Status: SUPERSEDED
- Phase: support
- Branch: -
- Related docs: docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/EVO-MASTER.md, tracking/items/EVO-0046-desktop-game-shell-and-local-host-launcher-bridge.md, tracking/items/EVO-0048-mobile-companion-control-surfaces.md, memories/session/evo-progress.md
- Depends on: INIT-0079, INIT-0080, INIT-0081

## Scope
- Absorber un catalogue externe de prompts/assets/tests dans le systeme repo-native du depot au lieu de le laisser comme zip parallele.
- Mettre a jour `docs/evolution/08_prompt_catalog.md` pour que les prompts executables restent dans le repo et soient relies aux items et tranches concernes.
- Ajouter les notes de dependance utiles dans les trackers phase 10 et dans la memoire de session.
- Rendre explicite comment les batches d'assets, les validations visuelles, et l'integration Codex/Copilot se rattachent aux items phase 10 sans casser le principe "un prompt borne, une tranche".

## Out of scope
- Aucune generation d'assets dans cet item support.
- Aucun merge d'un catalogue gigantesque brut dans le prompt catalog sans normalisation.
- Aucun remplacement du prompt catalog repo-native par un zip externe.

## Acceptance criteria
- [ ] Le prompt catalog repo-native decrit comment utiliser des prompts/batches externes comme intrants sans leur deleguer la source de verite.
- [ ] Les trackers phase 10 critiques mentionnent ou et comment les batches d'assets/validations se rattachent a leurs slices.
- [ ] La memoire de session et le master tracker exposent clairement la place de cette integration dans l'ordre d'execution.
- [ ] Le resultat reste borne et lisible, sans transformer `08_prompt_catalog.md` en dump ingerable.

## Prompt slices
- A: inspecter les catalogues externes existants et definir la strategie d'absorption repo-native.
- B: mettre a jour le prompt catalog, les trackers concernes, et la memoire de session.
- C: valider la coherence documentaire/tracking, commit, push, et confirmer CI.

## Work log
### Session 2026-05-01
- Tracker initialise pour eviter qu'un zip de prompts/assets vive durablement en dehors du systeme d'execution du repo.

### Session 2026-05-02
- Superseded by `INIT-0089`, which repairs the prompt catalog for the full corrective phase 10 game track and keeps prompts repo-native.

## Verification notes
- Superseded by the corrective docs/tracking integration, not executed as an implementation item.

## Follow-up notes
- Use `INIT-0089` as the active prompt catalog repair item.
