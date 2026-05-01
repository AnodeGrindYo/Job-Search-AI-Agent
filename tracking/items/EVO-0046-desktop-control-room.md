# EVO-0046 - Client desktop Godot 4 et fondation du jeu de commandement

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/INIT-0079-phase10-godot-stack-vscode-workflow-rebaseline.md, tracking/items/INIT-0080-resolution-resizing-pixel-scaling-and-asset-contract.md, tracking/items/INIT-0081-visual-gameplay-validation-contract-for-phase-10.md
- Depends on: EVO-0042, INIT-0079, INIT-0080, INIT-0081, INIT-0082

## Scope
- Fonder un vrai client desktop **Godot 4** repo-native pour FastJobCrawler, oriente jeu de commandement/QG.
- Garder le backend Python/FastAPI/SQLite local comme moteur metier et source de verite.
- Verrouiller le workflow reel : VS Code, Codex/Copilot, terminal, Godot editor, Godot CLI/headless quand pertinent.
- Poser le shell jeu/QG borne, la navigation principale, le bridge local vers le backend, et la premiere scene/surface jouable credible.
- Respecter le contrat de rendu : `640x360`, `16:9`, redimensionnable, integer scaling quand possible, letterboxing/pillarboxing acceptable.
- Poser une premiere couche de validation visuelle/gameplay deterministe au lieu d'en rester a un build/import green.

## Out of scope
- Aucun remplacement du backend source de verite par le client Godot.
- Aucune promesse que le shell React existant devient le produit final package a la place du client jeu.
- Aucune extension mobile write-capable avant `EVO-0049`.
- Aucun dump geant d'assets ou d'ecrans complets si les kits reutilisables ne sont pas deja verrouilles.

## Acceptance criteria
- [ ] Slice A inventorie honnetement la base actuelle du repo et verrouille la stack Godot 4 + backend local + workflow VS Code/Codex/Copilot.
- [ ] Slice B cree la fondation repo-native du client desktop Godot sans casser le backend ni la validation existante.
- [ ] Slice C branche une premiere surface jouable/QG bornee au backend local avec contrats explicites.
- [ ] Slice D ajoute une validation visuelle/gameplay bornee : imports/scenes, resize, captures deterministes, et au moins un scenario d'interaction visible par un humain.
- [ ] Slice E valide, met a jour le tracking, commit, push, et confirme CI sur le scope borne implemente.

## Prompt slices
- A: inspecter la base actuelle, verrouiller la stack Godot 4, le bridge backend, le workflow editor/CLI, et le contrat de rendu/redimensionnement.
- B: scaffold repo-native du client desktop Godot et des points d'entree/tooling minimaux sans pretendre qu'un produit complet existe deja.
- C: implementer une premiere scene/QG/shell borne coherente avec le backend local et les surfaces de donnees reelles disponibles.
- D: ajouter les tests/imports/captures/replays/resizes necessaires pour prouver ce qu'un humain voit reellement sur cette premiere surface.
- E: executer les validations pertinentes, mettre a jour tracking et memoire, commit, push, et confirmer GitHub Actions.

## Work log
### Session 2026-05-01
- Tracker reoriente depuis une logique de control room React dense vers une vraie fondation de client desktop Godot 4, tout en gardant le backend local comme source de verite.

## Verification notes
- Pending.

## Follow-up notes
- Les prompts/batches d'assets doivent etre absorbes via `INIT-0082` et relies aux slices de cet item au lieu de vivre durablement en dehors du repo.
- Les premieres scenes doivent rester structurellement reutilisables et testables, pas seulement belles en capture.
