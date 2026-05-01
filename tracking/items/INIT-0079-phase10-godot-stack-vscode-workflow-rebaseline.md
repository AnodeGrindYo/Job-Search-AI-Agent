# INIT-0079 - Phase-10 Godot stack and VS Code workflow rebaseline

## Metadata
- Status: SUPERSEDED
- Phase: support
- Branch: -
- Related docs: AGENTS.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/EVO-MASTER.md, tracking/items/EVO-0046-desktop-game-shell-and-local-host-launcher-bridge.md, memories/session/evo-progress.md
- Depends on: INIT-0073, EVO-0042

## Scope
- Rebaseliner la suite de la phase 10 autour d'un client desktop **Godot 4** au lieu d'un simple renforcement du shell React existant.
- Garder le backend Python/FastAPI/SQLite local comme moteur metier et source de verite.
- Verrouiller un workflow honnete de travail et de test : VS Code, Codex/Copilot, terminal integre, Godot editor, Godot CLI/headless quand utile.
- Mettre a jour `docs/evolution/05_implementation_roadmap.md`, `docs/evolution/07_execution_system.md`, `docs/evolution/08_prompt_catalog.md`, `tracking/items/EVO-MASTER.md`, les trackers `EVO-0046` a `EVO-0049`, et `memories/session/evo-progress.md`.
- Rendre explicite que mobile reste un compagnon du desktop host et non une source de verite ni un hote de modeles local par defaut.

## Out of scope
- Aucun scaffold Godot runtime dans cet item support.
- Aucune implementation gameplay, aucune generation d'assets, et aucun packaging desktop final.
- Aucun changement de source de verite cote backend.

## Acceptance criteria
- [ ] La roadmap phase 10 restante est re-ecrite de maniere honnete autour d'un client desktop Godot 4.
- [ ] Le systeme d'execution documente explicitement le statut des zips externes comme intrants a absorber, pas comme source de verite autonome.
- [ ] Le prompt catalog contient des prompts support et phase-10 alignes sur Godot 4 + backend local + workflow VS Code/Codex/Copilot.
- [ ] Le master tracker et la memoire de session exposent clairement le nouvel ordre d'execution apres `EVO-0042`.
- [ ] Aucun historique existant n'est falsifie pour pretendre qu'un runtime Godot est deja implemente.

## Prompt slices
- A: inspecter les docs, le tracking phase 10, et verrouiller le nouveau contrat de stack.
- B: mettre a jour les docs d'evolution, le master tracker, la memoire de session, et les trackers phase-10 concernes.
- C: valider la coherence du patch documentaire/tracking, mettre a jour les notes de verification, commit, push, et confirmer CI.

## Work log
### Session 2026-05-01
- Tracker initialise pour absorber la rebaseline phase-10 en restant repo-native.

### Session 2026-05-02
- Superseded by `INIT-0083` because the first phase 10 rebaseline was too thin to drive the full Godot game track.

## Verification notes
- Superseded by the corrective docs/tracking integration, not executed as an implementation item.

## Follow-up notes
- Use `INIT-0084` to lock the concrete Godot topology and Python backend bridge.
