# INIT-0080 - Resolution, resizing, pixel scaling, and asset contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/EVO-0046-desktop-control-room.md, tracking/items/EVO-0048-mobile-control-surfaces.md
- Depends on: INIT-0079

## Scope
- Verrouiller le contrat de rendu du client jeu desktop : base logique `640x360`, ratio `16:9`, fenetre redimensionnable, integer scaling quand possible, letterboxing/pillarboxing acceptable.
- Formaliser les consequences sur les assets : grille de `8 px`, UI modulaires, 9-slice quand pertinent, sprites et widgets a echelle stable, pas de texte bake par defaut, assets penses pour slicing/atlas/animation courte.
- Propager ce contrat dans la roadmap, les trackers phase 10, et le prompt catalog.
- Rendre explicites les tailles cibles, les zones sures, et les contraintes d'integrabilite pour Codex/Copilot.

## Out of scope
- Aucune generation d'assets dans cet item.
- Aucun import runtime reel dans Godot dans cet item support.
- Aucun choix de direction artistique detaillee hors du contrat d'integration et de redimensionnement.

## Acceptance criteria
- [ ] Le contrat `640x360` / `16:9` / redimensionnable est ecrit une seule fois et repris de maniere coherente dans les docs et trackers concernes.
- [ ] Les regles d'assets critiques (grille, slicing, 9-slice, texte, animations courtes, atlas) sont explicites.
- [ ] Les trackers phase 10 qui toucheront des assets ou des scenes reprennent ce contrat au lieu d'inventer leur propre logique.
- [ ] Le prompt catalog rappelle ce contrat avant toute phase jeu/UI/compagnon.

## Prompt slices
- A: inventorier les hypotheses de resolution/redimensionnement et verrouiller le contrat cible.
- B: injecter le contrat dans la roadmap, les trackers, et le prompt catalog.
- C: valider la coherence documentaire/tracking, commit, push, et confirmer CI.

## Work log
### Session 2026-05-01
- Tracker initialise pour eviter que les batches d'assets et l'integration Godot derivent vers des ecrans fixes ou une logique web responsive.

## Verification notes
- Pending.

## Follow-up notes
- `INIT-0082` doit reutiliser ce contrat pour absorber proprement les prompts d'assets dans le systeme repo-native.
