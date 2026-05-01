# EVO-0047 - Centre de modeles hote et doctrine de selection

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/INIT-0079-phase10-godot-stack-vscode-workflow-rebaseline.md, tracking/items/INIT-0081-visual-gameplay-validation-contract-for-phase-10.md
- Depends on: INIT-0079, INIT-0081, EVO-0046

## Scope
- Ajouter un centre de modeles cote hote desktop local, expose via le backend hote et le client desktop Godot.
- Couvrir inventaire local, catalogue distant, benchmarks dates et sources, profil materiel local, recommandation explicable, et orchestration d'installation/telechargement.
- Rendre la doctrine de selection inspectable et deterministic autant que possible.
- Conserver le desktop host comme execution node par defaut pour Ollama et ne pas inventer de runtime iPhone local.

## Out of scope
- Aucune recommandation opaque sans provenance/fraicheur visibles.
- Aucun contournement mobile du poste hote.
- Aucune pretention qu'un benchmark est valable localement sans rapprochement avec le profil materiel local.

## Acceptance criteria
- [ ] Slice A verrouille les contrats de donnees et les hypotheses de provenance/fraicheur/hardware matching.
- [ ] Slice B implemente les pieces backend/locales bornees et les surfaces de base cote client desktop.
- [ ] Slice C rend visible l'explication de selection/recommandation sans prompt opaque.
- [ ] Slice D ajoute les validations visibles et les captures/replays necessaires sur les ecrans/surfaces concernes.
- [ ] Slice E valide, tracke, commit, push, et confirme CI.

## Prompt slices
- A: inspecter les surfaces Ollama actuelles et verrouiller les contrats inventaire/catalogue/benchmarks/hardware/recommandation.
- B: implementer les pieces backend et client desktop bornees correspondant au contrat verrouille.
- C: exposer la doctrine de selection et les explications visibles cote produit.
- D: ajouter les tests/captures/replays/resize checks pertinents pour ce centre de modeles.
- E: valider, mettre a jour tracking, commit, push, et confirmer GitHub Actions.

## Work log
### Session 2026-05-01
- Tracker ajuste pour une integration backend + client desktop Godot au lieu d'un simple panneau React annexe.

## Verification notes
- Pending.

## Follow-up notes
- Les benchmarks et catalogues distants qui exigent du caching ou une politique de refresh complexe doivent ouvrir un support item dedie au lieu d'etre enterres dans l'implementation.
