# EVO - Master Tracker

## Etat courant
- Items totaux : 49 (12 phases, 0 -> 11)
- Phase active : 10
- Dernier item complete : EVO-0041
- Item en cours : EVO-0042
- Prochain prompt executable : EVO-0042-B-ui
- Branche : feature/init-0042-universal-onboarding
- Tests : `.\.venv\Scripts\python.exe dev.py test` OK on EVO-0042 backend foundation
- Validation : `.\.venv\Scripts\python.exe dev.py validate` OK; UI slice remains pending
- Systeme d'execution : en place

## Documents de conception
- [00 Vision](../../../docs/evolution/00_vision.md)
- [01 Audit etat actuel](../../../docs/evolution/01_current_state_audit.md)
- [02 Architecture cible](../../../docs/evolution/02_target_architecture.md)
- [03 Specification UI](../../../docs/evolution/03_ui_specification.md)
- [04 Couche API](../../../docs/evolution/04_api_layer.md)
- [05 Roadmap implementation](../../../docs/evolution/05_implementation_roadmap.md)
- [06 Protocole tracking](../../../docs/evolution/06_tracking_protocol.md)
- [07 Systeme d'execution](../../../docs/evolution/07_execution_system.md)
- [08 Catalogue de prompts](../../../docs/evolution/08_prompt_catalog.md)

## Continuite inter-chats
- Memoire de session : `memories/session/evo-progress.md`
- Reprise : lire `docs/evolution/07_execution_system.md`
- Prompts copiables : lire `docs/evolution/08_prompt_catalog.md`
- Gate evolution : utiliser toujours le Python de la repository `.venv` pour toute validation

## Notes d'ordre d'execution
- Executer `EVO-0024` avant la chaine candidature autonome.
- Executer `EVO-0030`, `EVO-0031`, `EVO-0032` avant `EVO-0025` et `EVO-0026`.
- Traiter `EVO-0022` comme responsive + dark mode, sans faire de la PWA une cible produit principale.
- Garder `EVO-0047` aligne sur un hote desktop Ollama par defaut ; ne pas elargir implicitement le scope iPhone vers une execution locale de modeles.
- Garder `EVO-0048` read-first tant que `EVO-0049` n'a pas ferme le pairing, l'auth, l'audit, et la securite des commandes distantes.
- Apres `EVO-0042`, executer `INIT-0079`, `INIT-0080`, `INIT-0081`, puis `INIT-0082` avant d'ouvrir `EVO-0046` a `EVO-0049`.
- Pour la suite de la phase 10, la cible produit principale est un client desktop Godot 4 branche au backend Python local ; les surfaces mobile restent des compagnons du poste desktop.

## Gaps techniques a ne pas oublier
- `INIT-0070` : le depot persiste maintenant un `description_text` baseline, mais pas une architecture garantie de detail-fetch complet par offre. Si une future phase exige des descriptions exhaustives source-par-source, ouvrir un item dedie au fetch detail par annonce.
- `INIT-0066` : l'API workflow n'expose pas encore `POST /api/v1/workflow/pause` ni `POST /api/v1/workflow/resume`. Ce point doit etre traite avant toute extension de l'orchestration autopilot qui pretendra supporter un vrai pause/resume.
- `INIT-0067` : l'API applications n'expose pas encore `POST /api/v1/applications/:id/followup`. Ce point doit etre traite avant `EVO-0027` et avant toute promesse de planification de relance directement depuis la fiche candidature.
- `INIT-0067` : la persistence applications ne stocke toujours pas un corps complet de lettre editable. Ce point doit etre traite avant `EVO-0025` et avant tout scope qui pretendra persister ou reediter une lettre complete.
- `INIT-0068` : `POST /api/v1/candidates/bulk-promote` n'applique pas encore les filtres `domain` et `promoted` cote backend. Ce point doit etre traite avant tout scope qui pretend qu'une promotion en lot respecte tous les filtres visibles de la page Sources.
- `INIT-0071` : le profil de prospection ne dispose toujours pas de sous-sections backend riches ni de sous-routes dediees (`/profile/geography`, `/profile/skills`, `/profile/process-preferences`, etc.). Ce point doit etre traite avant tout scope qui pretendra qu'un profil de prospection riche est persiste et edite section par section.
- `INIT-0072` : aucun contrat ne permet encore de pretendre qu'un iPhone execute Ollama localement ou qu'un mobile emet des commandes ecriture distantes de maniere securisee.
- `INIT-0079` : la stack phase-10 restante n'est pas encore rebasee dans le repo sur Godot 4 + workflow VS Code/Codex/Copilot + Godot editor/CLI tant que ce support item n'est pas execute.
- `INIT-0080` : le contrat de resolution/redimensionnement/pixel-scaling/assets du client jeu n'est pas encore source de verite tant que ce support item n'est pas execute.
- `INIT-0081` : les validations visuelles/gameplay repo-natives ne sont pas encore verrouillees tant que ce support item n'est pas execute.
- `INIT-0082` : un catalogue externe de prompts/assets ne doit pas etre traite comme source de verite tant que son contenu n'a pas ete absorbe dans le repo.
- `EVO-0029` : un probe live borne a crawle les 7 sources `seed` parser-backed et a produit 401 offres uniques locales, mais la preuve "3+ continents crawled" reste non revendiquee tant que la verification region/continent n'est pas implementee.

## Notes de validation
- Les faux echecs observes hors `.venv` n'expliquaient pas la CI.
- Un vrai echec Linux CI a ete diagnostique sur `tests/test_letter_pdf.py` via fallback `Helvetica`.
- Correctif applique, valide localement et confirme par GitHub Actions run `#97`.
- Validation de reference : `.\.venv\Scripts\python.exe dev.py validate`

## Items

| ID | Titre | Phase | Status | Branche | Commits |
|----|-------|-------|--------|---------|---------|
| EVO-0001 | FastAPI skeleton + commande serve | 0 | DONE | feature/evo-0001-fastapi-skeleton | 6a4edaf |
| EVO-0002 | Event Bus interne | 0 | DONE | feature/evo-0002-event-bus | d96ebea |
| EVO-0003 | API Companies (read) | 1 | DONE | feature/evo-0003-api-companies-read | 3f4aa31 |
| EVO-0004 | API Openings (read) | 1 | DONE | feature/evo-0004-api-openings-read | 40738e3 |
| EVO-0005 | API Applications (read) | 1 | DONE | feature/evo-0005-api-applications-read | db80068 |
| EVO-0006 | API Sources + Candidates (read) | 1 | DONE | feature/evo-0006-api-sources-candidates-read | c89d952 |
| EVO-0007 | API Dashboard + Analytics (read) | 1 | DONE | feature/evo-0007-api-dashboard-analytics-read | 25eaf92 |
| EVO-0008 | API Workflow (read) | 1 | DONE | feature/evo-0008-api-workflow-read | 4e1238b |
| EVO-0009 | API mutations Companies | 2 | DONE | feature/evo-0009-api-companies-mutations | 9281879 |
| EVO-0010 | API mutations Applications | 2 | DONE | feature/evo-0010-api-applications-mutations | e7319ac |
| EVO-0011 | API mutations Sources + Candidates | 2 | DONE | feature/evo-0011-api-sources-candidates-mutations | 0a2c798 |
| EVO-0012 | API Workflow control | 2 | DONE | feature/evo-0012-workflow-control | 3491937 |
| EVO-0013 | WebSocket endpoint | 2 | DONE | feature/evo-0013-websocket-endpoint | e69b04a |
| EVO-0014 | React project setup | 3 | DONE | feature/evo-0014-react-setup | 7f22c38 |
| EVO-0015 | Dashboard page | 3 | DONE | feature/evo-0015-dashboard-page | 128ea4c |
| EVO-0016 | Machine page (pipeline 12 etapes) | 3 | DONE | feature/evo-0016-machine-page | ad7b52c |
| EVO-0017 | Companies page | 4 | DONE | feature/evo-0017-companies-page | 2c84fa4 |
| EVO-0018 | Openings page | 4 | DONE | feature/evo-0018-openings-page | 5b05f9f |
| EVO-0019 | Applications page (vue operationnelle) | 4 | DONE | feature/evo-0019-applications-page | cec9442 |
| EVO-0020 | Sources page | 4 | DONE | feature/evo-0020-sources-page | b763022 |
| EVO-0021 | Analytics page | 5 | DONE | feature/evo-0021-analytics-page | f33f020, 87c6af7 |
| EVO-0022 | Dark mode + responsive + PWA | 5 | DONE | feature/evo-0022-dark-mode-responsive | 8f8abe6 |
| EVO-0023 | Settings page | 5 | DONE | feature/evo-0023-settings-page | 9994351, 0e52fd0 |
| EVO-0024 | Profil utilisateur + qualification auto | 6 | DONE | feature/evo-0024-profile-qualification | 99077a2, 2e04940, 8850326 |
| EVO-0025 | Generation de candidatures sur mesure | 6 | PLANNED | - | - |
| EVO-0026 | Envoi automatise de candidatures | 6 | PLANNED | - | - |
| EVO-0027 | Relance automatique + detection reponse | 6 | PLANNED | - | - |
| EVO-0028 | Page UI Profil de prospection | 6 | DONE | feature/evo-0028-prospecting-profile-page | ee2bc0e |
| EVO-0029 | Couverture sources mondiale | 6 | DONE | feature/evo-0029-worldwide-source-coverage | 57fe732, a85c707, 5f2d3ee, 3937072, 7ac1d49 |
| EVO-0030 | Profil CV et construction guidee | 7 | DONE | feature/evo-0030-cv-profile-guided-construction | 82ac6b4, 56f3df8 |
| EVO-0031 | Generation CV par offre | 7 | DONE | feature/evo-0031-cv-generation-per-opening | c52142f, 4789e89, d6ab599, 7b8defa |
| EVO-0032 | Rendu PDF professionnel | 7 | DONE | feature/evo-0032-pdf-rendering | 46981ab, 82a3657 |
| EVO-0033 | Page UI CV Builder | 7 | DONE | feature/evo-0033-cv-builder-page | 704b721, 3191b4b, c834c30 |
| EVO-0034 | Moteur de simulation d'entretien | 8 | DONE | feature/evo-0034-interview-simulation | 85b30c9, 5df8d42, aaac70b |
| EVO-0035 | Recherche entreprise et techniques | 8 | DONE | feature/evo-0035-company-research-techniques | 4436ab7, 6e19104, 5dff1aa, a1260c0, 3a7332d, 72051da, 0914c07 |
| EVO-0036 | Page UI Coaching entretien | 8 | DONE | feature/evo-0036-interview-coaching-page | 99307c1, b0143a6, 6c44f54, 79d9e29, a53eb21, eeae471, e381279 |
| EVO-0037 | Apprentissage par retour d'experience | 9 | DONE | feature/evo-0037-feedback-learning | da199e4, d4b8cb7, 1a00723, e186d0f |
| EVO-0038 | Remplisseur de formulaires adaptatif | 9 | DONE | feature/evo-0038-adaptive-form-filler | 0e2b97f, 75e5eb5, 9373c15, bc56900, ad8fb53, 0ccddf7, 12967ae |
| EVO-0039 | Adaptation automatique nouvelles plateformes | 9 | DONE | feature/evo-0039-platform-adaptation | dd4ab70, b7fa47b, 0a076f6, 441d93b, 7bbf088, a1ca691, 67858cb, 4cb7b55 |
| EVO-0040 | Application Android native | 10 | DONE | feature/evo-0040-android-native | add3d23, bf93359, f1b7fd4, fcf2de8, 8987326, 0fd7eec, 2a836cc |
| EVO-0041 | Application iPhone native | 10 | DONE | feature/evo-0041-iphone-native + feature/init-0042-universal-onboarding | c00411d, d6603fb, 2806275, 11d442d, 7f5e2d9 |
| EVO-0042 | Onboarding universel | 10 | IN PROGRESS | feature/init-0042-universal-onboarding | 6db67c8 |
| EVO-0043 | Architecture multi-utilisateur | 10 | PLANNED | - | - |
| EVO-0046 | Client desktop Godot 4 et fondation du jeu de commandement | 10 | PLANNED | - | - |
| EVO-0047 | Centre de modeles hote et doctrine de selection | 10 | PLANNED | - | - |
| EVO-0048 | Surfaces compagnon mobile du poste local | 10 | PLANNED | - | - |
| EVO-0049 | Pairing appareil et securite des commandes distantes | 10 | PLANNED | - | - |
| EVO-0044 | Modele freemium | 11 | PLANNED | - | - |
| EVO-0045 | Quotas et metriques usage | 11 | PLANNED | - | - |

## Support items

| ID | Titre | Phase | Status | Branche | Commits |
|----|-------|-------|--------|---------|---------|
| INIT-0066 | Evolution gap tracking | support | DONE | feature/init-0066-evolution-gap-tracking | - |
| INIT-0067 | Application gap tracking | support | DONE | feature/init-0067-application-gap-tracking | - |
| INIT-0068 | Candidate bulk-promote filter gap | support | DONE | feature/evo-0021-analytics-page | - |
| INIT-0069 | UI bundle splitting | support | DONE | fix/init-0069-ui-bundle-splitting | ce7e848 |
| INIT-0070 | Opening description persistence baseline | support | DONE | feature/init-0070-opening-description-persistence | 9634836, 0fae5dc |
| INIT-0071 | Prospecting profile rich API gap | support | DONE | feature/init-0071-prospecting-profile-api-gap | 6057376 |
| INIT-0072 | Desktop/mobile/models planning baseline | support | DONE | feature/init-0072-desktop-mobile-model-planning | 3700a99 |
| INIT-0073 | Desktop serve shortcut + phase-10 detailed trackers | support | DONE | feature/init-0073-desktop-launch-and-planning-items | - |
| INIT-0074 | UI asset MIME fix for local desktop host | support | DONE | fix/init-0074-ui-asset-mime | - |
| INIT-0079 | Phase-10 Godot stack + VS Code workflow rebaseline | support | PLANNED | - | - |
| INIT-0080 | Resolution, resizing, pixel scaling, and asset contract | support | PLANNED | - | - |
| INIT-0081 | Visual/gameplay validation contract for phase 10 | support | PLANNED | - | - |
| INIT-0082 | Repo-native asset prompt integration for phase 10 | support | PLANNED | - | - |
