# EVO-0048 - Surfaces compagnon mobile du poste local

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/INIT-0079-phase10-godot-stack-vscode-workflow-rebaseline.md, tracking/items/INIT-0080-resolution-resizing-pixel-scaling-and-asset-contract.md, tracking/items/INIT-0081-visual-gameplay-validation-contract-for-phase-10.md
- Depends on: INIT-0079, INIT-0080, INIT-0081, EVO-0046

## Scope
- Definir puis brancher les surfaces Android/iPhone comme compagnon du poste desktop Godot + backend local.
- Monitoring live, activity, surfaces CV/campagnes/modeles bornees, et controles read-first coherents avec le client desktop principal.
- Rendre explicites les contrats REST/WebSocket lies a ces surfaces sans pretendre que le pairing securise ou les commandes sensibles sont deja resolus.
- Garder mobile comme surface de consultation et de pilotage borne, pas comme nouvelle source de verite.

## Out of scope
- Aucune promesse de gameplay autonome mobile.
- Aucune commande write-capable sensible avant `EVO-0049`.
- Aucune logique qui ferait du mobile l'hote des modeles ou du moteur metier.

## Acceptance criteria
- [ ] Slice A verrouille la cartographie des surfaces compagnon et leurs contrats read-first.
- [ ] Slice B implemente un premier ensemble borne de surfaces mobile coherentes avec le desktop host.
- [ ] Slice C garde les controles mobiles dans un cadre strictement borne et honnetement non-securise tant que `EVO-0049` n'est pas ferme.
- [ ] Slice D ajoute les validations visibles, captures, resize checks, et replays/flows utiles sur les surfaces mobile concernees.
- [ ] Slice E valide, tracke, commit, push, et confirme CI.

## Prompt slices
- A: inspecter le desktop host/game client et definir les surfaces compagnon read-first ainsi que leurs contrats de donnees.
- B: implementer uniquement les surfaces compagnon bornees compatibles avec les contrats disponibles.
- C: exposer des controles bornes et honnetes sans faire semblant qu'un pairing securise complet existe deja.
- D: ajouter les validations visuelles/gameplay/resize/replay necessaires pour ces surfaces compagnon.
- E: valider, mettre a jour tracking, commit, push, et confirmer GitHub Actions.

## Work log
### Session 2026-05-01
- Tracker reoriente vers un vrai role de compagnon mobile du poste desktop Godot au lieu d'un simple appendice du shell desktop existant.

## Verification notes
- Pending.

## Follow-up notes
- Toute commande write-capable sensible doit etre rejetee comme hors-scope avant `EVO-0049`.
