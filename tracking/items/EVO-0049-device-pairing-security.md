# EVO-0049 - Pairing appareil et securite des commandes distantes

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md, tracking/items/INIT-0081-visual-gameplay-validation-contract-for-phase-10.md, tracking/items/EVO-0048-mobile-control-surfaces.md
- Depends on: EVO-0048, INIT-0081

## Scope
- Ajouter le pairing appareil <-> poste desktop, l'authentification, l'autorisation, la rotation/revocation, l'audit, l'idempotence, la replay protection, les ack/retry, et la tracabilite des commandes distantes sensibles.
- Verrouiller les validations de bout en bout qui prouvent qu'une commande sensible est acceptable, rejetable, revocable, et observable.
- Couvrir autant la couche contrat que la visibilite produit de ces etats : ack, echec, retry, commande rejetee, appareil revoque.

## Out of scope
- Aucune confiance implicite basee seulement sur le reseau local.
- Aucun token brut non tracable comme solution suffisante.
- Aucune ouverture large des commandes sensibles sans preuves de validation et d'audit.

## Acceptance criteria
- [ ] Slice A verrouille le modele de pairing, auth, autorisation, audit, et ack/retry.
- [ ] Slice B implemente les pieces bornees necessaires cote host/backend et surfaces associees.
- [ ] Slice C couvre les commandes sensibles avec rejection/revocation/idempotence/replay protection explicites.
- [ ] Slice D ajoute les validations de bout en bout et les preuves visibles sur ce qu'un humain voit lors d'un ack, d'un refus, d'une revocation, et d'un retry.
- [ ] Slice E valide, tracke, commit, push, et confirme CI.

## Prompt slices
- A: inspecter les surfaces compagnon et verrouiller le modele de pairing/auth/autorisation/audit/ack-retry.
- B: implementer uniquement les contrats et pieces bornees necessaires a ce modele.
- C: brancher le traitement des commandes sensibles avec traces, rejections, revocations, et idempotence.
- D: ajouter les tests/captures/replays/resize checks visibles pour les flux de commande distants sensibles.
- E: valider, mettre a jour tracking, commit, push, et confirmer GitHub Actions.

## Work log
### Session 2026-05-01
- Tracker resserre pour traiter la securite des commandes distantes comme un sujet de contrat et de validation visible, pas comme un simple token local storage.

## Verification notes
- Pending.

## Follow-up notes
- Si plusieurs politiques de transport reseau entrent en concurrence, ouvrir un support item dedie au lieu d'elargir le scope de securite en silence.
