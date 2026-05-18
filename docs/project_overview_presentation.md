# FastJobCrawler — Vue exhaustive du projet (présentation)

> Toutes les fonctionnalités, commandes, et items de tracking — dans l'ordre chronologique de réalisation.  
> État : **mai 2026** — 2 205 tests, CI GitHub Actions verte, validation locale `python dev.py validate` verte.

---

## Qu'est-ce que FastJobCrawler ?

**FastJobCrawler est une plateforme locale de prospection emploi pilotée par IA** qui automatise l'intégralité du processus de recherche d'emploi — de la découverte de sources jusqu'à la détection de réponses, en passant par la génération de lettres, l'envoi, les relances, et la préparation aux entretiens.

**Le problème fondamental :**  
Le marché de l'emploi est déséquilibré en faveur des employeurs. Un candidat sérieux passe des semaines à chercher manuellement, à rédiger des lettres génériques, à relancer manuellement, à se préparer seul. FastJobCrawler renverse ce rapport de force.

**La vision :**  
Que chaque travailleur, quel que soit son niveau, puisse trouver un meilleur poste en quelques jours — sans effort, sans expertise technique préalable. Si des millions de candidats trouvent des opportunités plus rapidement, les conditions imposées par les employeurs s'améliorent mécaniquement.

---

## Principes architecturaux

| Principe | Détail |
|---|---|
| **Local-first** | Tout tourne sur votre machine, aucune donnée personnelle ne quitte votre poste |
| **Budget zéro** | Aucune API cloud payante au cœur du produit |
| **IA locale et évolutive** | Modèles LLM locaux via Ollama — indépendant de tout fournisseur, compatible avec tout modèle récent |
| **Base de vérité locale** | SQLite, jamais un service cloud |
| **Google Sheets = projection** | Suivi opérationnel uniquement, pas source primaire |
| **Crawl4AI** | Moteur de crawl principal pour parcourir le web (Playwright-backed) |

---

## Installation

```powershell
git clone <repo>
cd FASTJOBCRAWLER
python dev.py install     # Crée .venv, installe les dépendances, build l'UI
python dev.py bootstrap   # Pré-charge les sources et la DB
fastjobcrawler db init    # Initialise le schéma SQLite local
python dev.py serve       # Lance le serveur local → http://localhost:8420
```

---

## Phases INIT — Infrastructure et CLI (✅ TOUT IMPLÉMENTÉ)

Ces items constituent la fondation technique. Ils sont tous done sauf ceux explicitement marqués.

---

### Phase fondation (INIT-0001 → INIT-0010) — Base du système

**INIT-0001 — Fondation du repository** ✅  
Package Python sous `src/app/`, SQLite bootstrap, entrypoint CLI, tests de base, convention de tracking.

**INIT-0002 — Workflow de développement** ✅  
Convention `.venv`, install éditable, `dev.py` avec commandes `bootstrap/test/validate`, documentation de setup.

**INIT-0003 — Hardening Windows** ✅  
Routage de `dev.py` via `.tmp/` local pour survivre aux limitations TEMP/TMP Windows.

**INIT-0004 — Base de données locale** ✅  
Schéma SQLite aligné sur le brief projet, vérification de compatibilité au démarrage, tests de cohérence du schéma.

**INIT-0005 — Couche de persistance SQLite** ✅  
Chemins d'écriture et de lecture SQL pour `companies`, `sources_registry`, `job_openings` — create/read/upsert/déduplication.

**INIT-0006 — Wrapper de lancement des tests** ✅  
`launch_tests.py` exécute `dev.py install/bootstrap/test/validate` en séquence, stoppe au premier échec.

**INIT-0007 — Persistance des candidatures** ✅  
Chemins insert/read/upsert/update pour `application_targets` et `applications`.

**INIT-0008 — Persistance intelligence entreprises** ✅  
Insert/read/upsert pour `company_intelligence` — une fiche par entreprise.

**INIT-0009 — Domaine registre de sources** ✅  
Représentation normalisée des sources, wrapper de dépôt pour enregistrement et lecture.

**INIT-0010 — Seed des sources curatorées** ✅  
Premier jeu de sources prédéfinies, enregistrement via `SourceRegistryRepository`, re-seeding idempotent.

---

### Sources et crawl (INIT-0011 → INIT-0022) — Découverte d'offres

**INIT-0011 — Listing et inspection des sources** ✅  
Listing avec filtres par `source_type/status/access_mode`, inspection CLI.

**INIT-0012 — Expansion des sources IA** ✅  
Ajout de sources spécialisées en IA/ML/Data au registre curatoré.

**INIT-0013 — Métadonnées de planification de crawl** ✅  
Dérivation des métadonnées de planification depuis les métadonnées de source, avec surcharges curatorées.

**INIT-0014 — Surcharges de planification locales** ✅  
Store de surcharges par source pour personnaliser cadence/profondeur/comportement de crawl.

**INIT-0015 — Inspection et export d'une source** ✅  
Résolution d'une source par `source_id`, export du record complet avec métadonnées et surcharges.

**INIT-0016 — Sélection de cibles de crawl (dry-run)** ✅  
Helper de sélection réutilisant métadonnées de source et de planification, commande CLI dry-run.

**INIT-0017 — Préparation des inputs de crawl** ✅  
Représentation `CrawlRunInput` depuis les sources sélectionnées avec métadonnées de planification, export CLI.

**INIT-0018 — Stub runner de crawl** ✅  
Runner consommant `CrawlRunInput`, produisant un payload d'intention de run, sans appel réseau réel.

**INIT-0019 — Handoff des requêtes de tâches de crawl** ✅  
`CrawlTaskRequest` par source avec données de planification et surcharges.

**INIT-0020 — Stub de dispatch** ✅  
`dispatch_stub.py` avec CLI `crawl dispatch-stub` produisant des décisions de dispatch par tâche.

**INIT-0021 — Premier slice d'exécution Crawl4AI** ✅  
Crawl réel end-to-end et persistance via Crawl4AI pour au moins une source supportée.

```powershell
fastjobcrawler crawl execute-crawl4ai --source-id <ID>
```

**INIT-0022 — Commande crawl multi-sources** ✅  
`fastjobcrawler crawl run` itère toutes les sources sélectionnées, fetch via Crawl4AI, parse via registre de parseurs, persiste avec déduplication.

```powershell
fastjobcrawler crawl run
fastjobcrawler crawl run-stub
fastjobcrawler crawl task-requests
fastjobcrawler crawl dispatch-stub
```

---

### Normalisation et CLI de gestion (INIT-0024 → INIT-0045) — Qualité et opérations

> (INIT-0023 absent — numéro jamais utilisé)

**INIT-0024 — Normalisation et scoring des offres** ✅  
Normalisation déterministe et scoring des offres stockées en DB, exposé via CLI et tests.

**INIT-0025 — Hardening du processus** ✅  
Discipline git stricte, docs de contexte agent, conventions de test, interdiction de pytest.

**INIT-0026 — CLI openings inspect** ✅  
`fastjobcrawler openings inspect` retourne JSON avec tous les champs dont scoring.

```powershell
fastjobcrawler openings inspect --id <ID>
```

**INIT-0027 — CLI applications upsert** ✅  
`fastjobcrawler applications upsert` pour candidatures liées à une offre ou à une entreprise seule, idempotent.

**INIT-0028 — CLI applications (gestion)** ✅  
`applications list/inspect/update`, sortie JSON déterministe, couverture des cas limites.

```powershell
fastjobcrawler applications list
fastjobcrawler applications list --status draft
fastjobcrawler applications inspect --id <ID>
fastjobcrawler applications update --id <ID> --status sent
```

**INIT-0029 — CLI companies (fondation)** ✅  
`companies list/inspect/update`, JSON déterministe.

```powershell
fastjobcrawler companies list
fastjobcrawler companies inspect --id <ID>
fastjobcrawler companies update --id <ID> --notes "..."
```

**INIT-0030 — CLI companies upsert** ✅  
`companies upsert` par nom canonique via `ON CONFLICT`.

```powershell
fastjobcrawler companies upsert --name "Acme Corp" --domain acme.com
```

**INIT-0031 — CLI companies sync-from-openings** ✅  
Scan des offres, rétro-alimentation des entreprises depuis les URLs d'offres, idempotent.

```powershell
fastjobcrawler companies sync-from-openings
```

**CLI companies import-csv** ✅  
Importe en masse des entreprises depuis un fichier CSV et enregistre automatiquement les sources careers associées. Mapping de colonnes configurable, valeurs par défaut (ville : Toulouse, type : ESN), option `--skip-sources`.

```powershell
fastjobcrawler companies import-csv --csv-file entreprises.csv
fastjobcrawler companies import-csv --csv-file entreprises.csv --default-city Toulouse --default-type ESN
fastjobcrawler companies import-csv --csv-file entreprises.csv --skip-sources
```

**INIT-0032 — CLI openings export** ✅  
Export des offres vers CSV ou JSON avec filtres et ordre déterministe.

```powershell
fastjobcrawler openings export --format csv --output offres.csv
fastjobcrawler openings export --format json --output offres.json
```

**INIT-0033 — CLI applications export** ✅  
Export des candidatures vers CSV/JSON avec filtres.

```powershell
fastjobcrawler applications export --format csv
```

**INIT-0034 — CLI applications export-sheets** ✅  
Export des candidatures vers Google Sheets via `gspread` avec credentials service-account.

```powershell
fastjobcrawler applications export-sheets
```

**INIT-0035 — CLI openings export-sheets** ✅  
Export des offres vers Google Sheets.

```powershell
fastjobcrawler openings export-sheets
```

**INIT-0036 — CLI applications sync-sheet** ✅  
Synchronisation des candidatures vers Google Sheets via clear+rewrite complet.

```powershell
fastjobcrawler applications sync-sheet
```

**INIT-0037 — CLI openings sync-sheet** ✅  
Synchronisation complète des offres vers Google Sheets.

```powershell
fastjobcrawler openings sync-sheet
```

**CLI companies sync-sheet** ✅  
Synchronise le registre des entreprises vers une feuille Google Sheets. Filtres optionnels par type d'entreprise (`--company-type`), présence toulousaine (`--has-toulouse-presence`) et limite de volume.

```powershell
fastjobcrawler companies sync-sheet --spreadsheet-id <ID>
fastjobcrawler companies sync-sheet --spreadsheet-id <ID> --worksheet-name companies --company-type ESN
```

**INIT-0038 — CLI workflow refresh-to-sheets** ✅  
Enchaîne `crawl run` + `openings sync-sheet` + `applications sync-sheet`, résumé JSON unique.

```powershell
fastjobcrawler workflow refresh-to-sheets
```

**INIT-0039 — CLI applications create-from-opening** ✅  
Transforme une offre existante en candidature suivie, idempotent.

```powershell
fastjobcrawler applications create-from-opening --opening-id <ID>
```

**INIT-0040 — CLI applications create-from-company** ✅  
Crée une candidature spontanée liée à une entreprise sans offre, idempotent.

```powershell
fastjobcrawler applications create-from-company --company-id <ID>
```

**INIT-0041 — CLI workflow company-to-sheet** ✅  
Enchaîne lookup entreprise + create-from-company + applications sync-sheet + openings sync-sheet.

```powershell
fastjobcrawler workflow company-to-sheet --company-id <ID>
```

**INIT-0042 — CLI workflow opening-to-sheet** ✅  
Enchaîne lookup offre + create-from-opening + applications sync-sheet + openings sync-sheet.

```powershell
fastjobcrawler workflow opening-to-sheet --opening-id <ID>
```

**INIT-0043 — CLI applications mark-status-and-sync** ✅  
Met à jour le statut d'une candidature puis synchronise vers Sheets, fail-fast.

```powershell
fastjobcrawler applications mark-status-and-sync --id <ID> --status sent
```

**INIT-0044 — CLI applications shortlist-export** ✅  
Shortlist priorisée des candidatures actionnables par statut avec scoring, filtres, CSV/JSON.

```powershell
fastjobcrawler applications shortlist-export
fastjobcrawler applications shortlist-export --format csv --output shortlist.csv
```

**INIT-0045 — CLI companies shortlist-export** ✅  
Shortlist actionnables des entreprises cibles avec scoring, agrégats LEFT JOIN, ordre de priorité.

```powershell
fastjobcrawler companies shortlist-export
```

---

### Découverte automatique et intelligence (INIT-0046 → INIT-0060) — Autonomie

**INIT-0046 — Pipeline de candidats sources** ✅  
Table `source_candidates` (25 colonnes), CRUD, classification URL, logique de découverte, commandes CLI candidates.

```powershell
fastjobcrawler sources discover-candidates
fastjobcrawler sources list-candidates
fastjobcrawler sources inspect-candidate --id <ID>
fastjobcrawler sources promote-candidate --id <ID>
```

**INIT-0047 — Expansion curatorée + pipeline de promotion** *(EN COURS — promotion en masse en cours d'expansion)*  
Expansion de 7 à 55 sources curatorées, `bulk_promote_candidates()`, `build_catalog_summary()`.

```powershell
fastjobcrawler sources catalog-summary
fastjobcrawler sources promote-candidates
```

**INIT-0048 — Snapshot d'intelligence entreprise** ✅  
CLI `companies build-intelligence`, enrichissement déterministe depuis les preuves locales.

```powershell
fastjobcrawler companies build-intelligence --id <ID>
```

**INIT-0049 — Projection master tracker** ✅  
`reporting master-tracker-export`, projection 47-colonnes, 3 types de ligne, 6 règles de dérivation.

```powershell
fastjobcrawler reporting master-tracker-export --format csv
fastjobcrawler reporting master-tracker-export --format json
```

**INIT-0050 — Sync master tracker vers Sheets** ✅  
`reporting master-tracker-sync-sheet` synchronise la projection consolidée vers Google Sheets.

```powershell
fastjobcrawler reporting master-tracker-sync-sheet
```

**INIT-0051 — Harvest de sources web** ✅  
`harvest.py` avec classification URL, scoring de confiance, follow de profondeur 1, CLI `sources harvest-discovery`.

```powershell
fastjobcrawler sources harvest-discovery
```

**INIT-0052 — Harvest de preuves entreprises** ✅  
CLI `companies harvest-intelligence`, `CompanyEvidenceResult` (22 champs), fetcher injectable, merge additif vers `company_intelligence`.

```powershell
fastjobcrawler companies harvest-intelligence --id <ID>
```

**INIT-0053 — Expansion du registre de sources** ✅  
`sources expand-registry`, `ExpandRegistryConfig` (19 champs), itération multi-source avec déduplification globale.

```powershell
fastjobcrawler sources expand-registry
```

**INIT-0054 — Workflow build-proof-tracker** ✅  
Pipeline 5 étapes (expand→promote→harvest→intelligence→tracker sync), résumé de preuves complet.

```powershell
fastjobcrawler workflow build-proof-tracker
```

**INIT-0055 — Scheduler de runs récurrents et ledger** ✅  
Tables `workflow_runs` + `workflow_run_steps`, CLI `recurring-proof-run/list-runs/inspect-run`.

```powershell
fastjobcrawler workflow recurring-proof-run
fastjobcrawler workflow list-runs
fastjobcrawler workflow inspect-run --id <ID>
```

**INIT-0056 — Export pack de preuves** ✅  
`reporting build-proof-pack` produit 5 fichiers : `master_tracker.csv/json`, `applications_only.csv`, `proof_summary.json`, `prospects_ready_to_apply.csv`.

```powershell
fastjobcrawler reporting build-proof-pack
```

**INIT-0057 — Worker continu / mode daemon** ✅  
CLI `run-continuously` + `stop-worker`, lock/stop par fichier, cycle 8 étapes.

```powershell
fastjobcrawler workflow run-continuously
fastjobcrawler workflow stop-worker
```

**INIT-0058 — Pipeline autopilot** ✅  
CLI `workflow autopilot`, `run_sources.py`, seed discovery + crawl openings dans le worker continu.

```powershell
fastjobcrawler workflow autopilot
fastjobcrawler workflow autopilot --max-auto-applications 5
```

**INIT-0059 — Chemin Google Sheets réel + parseur WWR** ✅  
Parseur HTML We Work Remotely, CLI `reporting init-sheet`, 59 sources curatorées.

```powershell
fastjobcrawler reporting init-sheet
```

**INIT-0060 — Scripts launcher autopilot** ✅  
`scripts/setup_google_sheets.py` et `scripts/run_autopilot.ps1` — scripts utilisateur.

```powershell
python scripts/setup_google_sheets.py  # configure le compte de service Sheets
.\scripts\run_autopilot.ps1            # lance l'autopilot en mode script
```

---

### LLM et évolution (INIT-0061 → INIT-0075) — Intelligence augmentée

**INIT-0061 — Découverte de sources pilotée par LLM** ✅  
Remplacement du pipeline regex-only par découverte augmentée Ollama (modèle local compatible) pour trouver de nouveaux job boards de manière autonome.

```powershell
fastjobcrawler sources discover-active
```

**INIT-0062 — Upgrade intelligence LLM** *(EN COURS)*  
Recherche auto-correctrice, analyse d'entreprise par LLM, parsing universel d'offres, learning par feedback.

**INIT-0063 — Système d'exécution évolution** ✅  
Protocole d'exécution persistant, catalogue de prompts, mémoire de session par fichier, continuité cross-conversation via fichiers repo.

**INIT-0064 — Repair baseline validation** ✅  
Restauration de `python dev.py validate` vert ; correction imports fpdf2/beautifulsoup4 et code de retour CLI Google Sheets.

**INIT-0065 — Fallback unicode PDF CI** ✅  
Fallback de police cross-platform pour éviter les échecs CI Linux sur la ponctuation unicode dans les PDF de lettres.

**INIT-0066 — Gap tracking évolution** ✅  
Documentation des gaps de persistance des descriptions d'offres et de pause/reprise de workflow comme prérequis.

**INIT-0067 — Gap tracking candidatures** ✅  
Documentation du gap de mutation de suivi et du gap de persistance du corps de lettre.

**INIT-0068 — Gap bulk-promote filter** ✅  
Documentation du manque de support backend pour les filtres domain/promoted dans l'endpoint bulk-promote.

**INIT-0069 — Bundle splitting UI** ✅  
Chargement lazy des routes + splitting Vite pour éliminer l'avertissement >500 kB.

**INIT-0070 — Persistance des descriptions d'offres** ✅  
Champs de description additifs dans `job_openings`, intégration crawler, exposition API côté lecture.

**INIT-0071 — Gap API profil de prospection** ✅  
Documentation des sous-routes `/profile/*` manquantes et des sous-sections de profil structuré.

**INIT-0072 — Planning desktop/mobile/modèles** ✅  
Baseline UI desktop existante documentée, plans pour client Godot, centre de modèles Ollama, companion mobile.

**INIT-0073 — Shortcut dev.py serve + trackers phase 10** ✅  
Raccourci `python dev.py serve` ajouté ; trackers détaillés EVO-0046/0047/0048/0049 créés.

**INIT-0074 — Fix MIME assets UI** ✅  
Assets `.js` buildés servis en `application/javascript` (était `text/plain` sur Windows), tests ciblés ajoutés.

> *INIT-0075 → INIT-0078 : numéros absents (jamais attribués)*

---

### Phase 10 — Contracts Godot (INIT-0079 → INIT-0100)

> Note : INIT-0079 à INIT-0082 ont été supersédés par la chaîne corrective INIT-0083.

**INIT-0079 à INIT-0082 — SUPERSÉDÉS** par INIT-0083.

**INIT-0083 — Expansion corrective + carte de supersession** ✅  
Créé docs 09-12, chaîne corrective INIT-0083→0089, chaîne d'implémentation EVO-0050→0065.

**INIT-0084 — Contrat topologie projet Godot + bridge backend** ✅  
Topologie dossier `game/`, 6 autoloads définis, carte de propriété par couche, portée du slice vertical verrouillée.

**INIT-0085 — Inventaire écrans + graphe de navigation** ✅  
13 écrans catalogués (5 Tier 1, 5 Tier 2, 2 Tier 3, 1 shell), propriété EVO et dossiers de scènes documentés par écran.

**INIT-0086 — Contrat pipeline d'assets** ✅  
Familles d'assets, nommage, découpage, regroupement atlas, métadonnées d'animation, règles texte/texture, attentes d'import Godot.

**INIT-0087 — Contrat de validation visuelle et gameplay** *(PLANIFIÉ)*  
Capture déterministe, images de référence (golden), validation replay-driven, matrice de resize, assertions lisibles par humain.

**INIT-0088 — Plan d'exécution parallèle art/dev/intégration** *(PLANIFIÉ)*  
Flux parallélisables art/dev/intégration, règles de placeholder, points de gate entre art et code.

**INIT-0089 — Réparation catalogue de prompts phase 10** *(PLANIFIÉ)*  
Répare le catalogue de prompts pour que la piste game phase 10 puisse être exécutée item par item.

**INIT-0090 — Gate slice vertical honnête** *(PLANIFIÉ)*  
Slice player unique et borné (QG→Quêtes→Forge→Campagnes→Journal) prouvant que la phase 10 est réelle.

**INIT-0091 — Contrat ressources gameplay** *(PLANIFIÉ)*  
8 ressources core phase 10 (couverture/pression/précision/rendement/élan/préparation/preuve/endurance) liées au backend réel.

**INIT-0092 — Lexique produit + règles de microcopy** *(PLANIFIÉ)*  
Noms officiels côté joueur pour les écrans/systèmes, règles de ton, liste de jargon technique interdit.

**INIT-0093 — Bible de production pixel-art** *(PLANIFIÉ)*  
Règles de production pour scènes/props/personnages pixel-art, taille des tuiles, résolution de référence, budgets d'animation.

**INIT-0094 — Contrat d'interaction écran par écran** *(PLANIFIÉ)*  
Mission par écran, CTA primaires/secondaires, drill-downs, matrice d'états (loading/empty/success/warning/error/live).

**INIT-0095 — Validation UX non-joueur et sécurité émotionnelle** *(PLANIFIÉ)*  
Règles de cold-read, sécurité UX émotionnelle pour refus/attente/surcharge, vérifications de compréhension non-gamer.

**INIT-0096 — Contrat de mapping backend→fiction gameplay** *(PLANIFIÉ)*  
Mapping de référence entre capacités/signaux backend réels et fiction joueur, mécanique, comportements de scène.

**INIT-0097 — Contrat audio/SFX minimal phase 10** *(PLANIFIÉ)*  
Couche de feedback bornée (clics/scans/découvertes/lancements/alertes) avec règles anti-fatigue.

**INIT-0098 — Migration schéma identité profil utilisateur** ✅  
Ajout de 5 colonnes d'identité nullables (`first_name/last_name/email/phone/address`) à `user_profile` pour débloquer EVO-0025/0026.

**INIT-0099 — Endpoint REST POST /applications/:id/send** ✅  
Endpoint d'envoi manuel d'email pour une candidature individuelle, lit les variables SMTP d'environnement, débloque le bouton "Envoyer maintenant" dans l'UI.

**INIT-0100 — Réparation autorité tracking et gouvernance branches** ✅  
Rétablit un EVO-MASTER.md unique et autoritaire, gèle la chaîne Godot phase 10, supprime les alias dupliqués, ajoute `scripts/validate_tracking_governance.py`.

```powershell
python scripts/validate_tracking_governance.py
```

---

## DISC — Track découverte (✅ TOUT IMPLÉMENTÉ)

**DISC-0001 — Traçabilité de découverte + revue humaine optionnelle** ✅  
Session IDs additifs et état de revue sur `source_candidates`, logs d'exécution durables, exposition API/CLI, préservation des décisions de revue à la redécouverte.

**DISC-0002 — Hardening déduplication découverte** ✅  
Métadonnées de correspondance de doublons sur `source_candidates`, détection de quasi-doublons contre candidates et registre, promotion durcie contre la création de sources dupliquées.

**DISC-0003 — Feedback de scoring de découverte** ✅  
Score de priorité de découverte déterministe dérivé depuis confidence/revue/doublon/session ; `bulk_promote_candidates()` ordonné par score décroissant.

**DISC-0004 — Monitoring et alertes découverte** ✅  
Snapshot de monitoring read-only depuis `execution_logs` et `source_candidates`, heuristiques d'alerte, exposition dashboard/API.

---

## EVO — Interface, moteur autonome, et vision (phases 1-10)

---

### Phase 1 — API REST + Event Bus (EVO-0001 → EVO-0013) — ✅ OPÉRATIONNEL

**EVO-0001 — Squelette FastAPI + commande serve** ✅  
Package `src/app/server/`, factory `create_app()`, `GET /api/v1/health`, `fastjobcrawler serve` sur le port 8420.

```powershell
fastjobcrawler serve
# → http://localhost:8420
```

**EVO-0002 — Event Bus interne** ✅  
Pub/sub asyncio `EventBus`, enum `EventType` couvrant workflow/discovery/intelligence/applications, intégration dans l'état FastAPI.

**EVO-0003 — API Companies (lecture)** ✅  
`GET /api/v1/companies` (paginé, search, min_score, has_intelligence), `/companies/:id`, `/companies/:id/intelligence`, `/companies/:id/openings`, `/companies/:id/applications`.

**EVO-0004 — API Openings (lecture)** ✅  
`GET /api/v1/openings` (paginé, filtres : `company_id/remote_type/contract_type/min_relevance/status/search`), `/openings/:id`.

**EVO-0005 — API Applications (lecture)** ✅  
`GET /api/v1/applications` (paginé, filtres : `status/company_id/opening_id`), `/applications/:id`.

**EVO-0006 — API Sources + Candidates (lecture)** ✅  
`GET /api/v1/sources`, `/sources/{id}`, `/candidates`, `/candidates/{id}` avec filtrage/tri/pagination.

**EVO-0007 — API Dashboard + Analytics (lecture)** ✅  
`GET /api/v1/dashboard` + 5 endpoints analytics (discovery/pipeline/sources/funnel/machine).

**EVO-0008 — API Workflow (lecture)** ✅  
`GET /api/v1/workflow/status`, `/workflow/runs`, `/workflow/runs/:id`, `/workflow/runs/latest`.

**EVO-0009 — API Companies (mutations)** ✅  
`PUT /api/v1/companies/{id}` (mise à jour partielle), `POST /companies/{id}/recrawl` (refresh ciblé evidence/intelligence).

**EVO-0010 — API Applications (mutations)** ✅  
`POST /api/v1/applications`, `PATCH /applications/{id}`, `PUT /applications/{id}/letter`.

**EVO-0011 — API Sources + Candidates (mutations)** ✅  
`POST/PUT/PATCH /api/v1/sources`, crawl d'une source, upsert/suppression de surcharge de planification, promotion de candidat et bulk-promote.

**EVO-0012 — Contrôle du workflow (API)** ✅  
`POST /api/v1/workflow/start`, `/workflow/stop`, `/workflow/step` avec gestion des threads.

**EVO-0013 — Endpoint WebSocket** ✅  
`ws://localhost:8420/ws`, manager multi-client avec abonnements aux canaux, bridge EventBus→WebSocket pour le temps réel.

---

### Phase 2 — Interface web React (EVO-0014 → EVO-0023) — ✅ OPÉRATIONNEL

> Accessible après `python dev.py serve` → `http://localhost:8420`

**EVO-0014 — Setup projet React** ✅  
Scaffold React/Vite sous `ui/`, router côté client, clients REST et WebSocket, bundle statique servi par FastAPI, build repo-natif via `dev.py`.

**EVO-0015 — Page Dashboard** ✅  
Dashboard réel lié à `GET /api/v1/dashboard` : compteurs de stat, statut machine, résumé dernier cycle, flux d'activité live via WebSocket.

**EVO-0016 — Page Machine (Pipeline)** ✅  
Route `/machine` avec contrôles workflow (start/stop/step), timeline des étapes, flux de logs live filtrables depuis WebSocket.

**EVO-0017 — Page Companies** ✅  
Route `/companies` avec table triable/filtrable, panneau de détail latéral, intelligence LLM intégrée, édition de notes, action recrawl.

**EVO-0018 — Page Openings** ✅  
Route `/openings` avec table filtrable, panneau de détail, candidature rapide via l'API applications create.

**EVO-0019 — Page Applications** ✅  
Route `/applications` avec vue tableau kanban groupé par statut, panneau de détail, édition des champs opérationnels (statut/notes/canal), édition des métadonnées de lettre.

**EVO-0020 — Page Sources** ✅  
Route `/sources` avec inventaire des sources, panneau détail/actions (rendement/fraîcheur/surcharge de planification), section candidats en attente avec promote/bulk-promote.

**EVO-0021 — Page Analytics** ✅  
Route `/analytics` avec graphiques responsive réels pour discovery, pipeline, sources, funnel, et métriques machine.

**EVO-0022 — Dark mode + shell responsive** ✅  
Toggle de thème clair/sombre persistant, améliorations shell responsive pour tablette/mobile.

**EVO-0023 — Page Settings** ✅  
API settings read-only bornée (config runtime, statut Ollama, statut projection Sheets, version/docs), page `/settings` réelle.

---

### Phase 3 — Moteur autonome (EVO-0024 → EVO-0027) — ✅ OPÉRATIONNEL

C'est le cœur du produit. Il tourne en **autonomie complète** sans intervention humaine.

**EVO-0024 — Qualification profil et offres** ✅  
Singleton `user_profile` en SQLite, filtres de qualification (géographie/salaire/blacklist), `GET/PUT /api/v1/profile`, endpoints API de qualification (queue/matched/rejected/stats), étape de qualification dans l'autopilot.

**EVO-0025 — Génération de candidatures sur mesure** ✅  
`letter_engine.py` avec génération de lettres par LLM (profil + offre + intelligence), injection du portfolio FastJobCrawler comme preuve de compétence, étape `candidate_generation` dans le pipeline.

**EVO-0026 — Dispatch automatique des candidatures** ✅  
Adapter SMTP email, adapter web form, adapter API, `dispatcher.py` (sélection de canal optimal), `queue.py` (rate limiting), étape `auto_apply` dans le pipeline.

**EVO-0027 — Suivi automatique et détection de réponse** ✅  
`scheduler.py` (relances J+7/J+14), génération LLM des messages de relance, détection de réponse, escalade vers entretien, étape `follow_up` dans le pipeline.

```powershell
# Tout déclencher avec une seule commande
fastjobcrawler workflow autopilot --max-auto-applications 10
fastjobcrawler workflow stop-autopilot

# Générer les lettres uniquement
fastjobcrawler workflow generate-letters

# Convertir les lettres en PDF professionnels
fastjobcrawler workflow convert-letters-pdf

# Aperçus email style Gmail
fastjobcrawler workflow screenshot-emails
```

---

### Phase 4 — Profil de prospection UI (EVO-0028) — ✅ OPÉRATIONNEL

**EVO-0028 — Page profil de prospection** ✅  
Route UI `/profile` liée à `GET/PUT /api/v1/profile` + données qualification stats/queue/matched/rejected.

---

### Phase 5 — Sources mondiales (EVO-0029) — ✅ OPÉRATIONNEL

**EVO-0029 — Couverture de sources mondiale** ✅  
Expansion de la couverture sources dans le monde entier, sources remote-first et spécialisées developer/IA/data, sources avec parseurs et fixtures.

```powershell
fastjobcrawler sources list
fastjobcrawler sources readiness    # Vérifier quels parseurs sont actifs
fastjobcrawler sources planning-override --source-id <ID> --cadence daily
```

---

### Phase 6 — CV et documents (EVO-0030 → EVO-0033) — ✅ OPÉRATIONNEL

**EVO-0030 — Construction guidée du profil CV** ✅  
`cv_profile` persisté en SQLite (séparé de `user_profile`), Q&A guidé pour expériences/formations/langues/certifications, `GET/PUT /api/v1/cv/profile`.

**EVO-0031 — Génération CV par offre** ✅  
Persistance `cv_documents` (lien offre, template/langue, payload contenu, score ATS), `POST /api/v1/cv/generate`, `GET /api/v1/cv/documents`, étape `cv_generation` dans le workflow.

**EVO-0032 — Rendu PDF professionnel** ✅  
Renderer PDF consommant les enregistrements `cv_documents` stockés, `GET /api/v1/cv/documents/{id}/pdf` (application/pdf) ; supporte les templates modern/classic/minimal en FR/EN/ES.

**EVO-0033 — Page CV Builder UI** ✅  
Entrée de navigation `/cv` et route lazy, résumé profil CV, galerie de documents CV, flux generate-from-opening, aperçu PDF inline et téléchargement.

---

### Phase 7 — Préparation entretiens (EVO-0034 → EVO-0037) — ✅ OPÉRATIONNEL

**EVO-0034 — Moteur de simulation d'entretien** ✅  
Tables `interview_sessions` et `simulation_responses`, génération de questions déterministe depuis le contexte stocké, feedback structuré et score numérique.

**EVO-0035 — Techniques de recherche entreprise** ✅  
Fiches entreprise depuis les preuves locales stockées, bibliothèque de techniques STAR/storytelling/mirroring, préparation salariale, routes API coaching entretien.

**EVO-0036 — Page Interview Coach UI** ✅  
Entrée de navigation `/interview`, sessions à venir, planification d'entretien, fiche entreprise, drill de simulation, bibliothèque de techniques, préparation salariale, flux WebSocket entretien live.

**EVO-0037 — Boucle d'apprentissage par feedback** ✅  
Table `learning_feedback` en SQLite, catégories de résultat bornées (reply/silence/refusal/interview/offer/withdrawn/unknown), événements `learning.feedback.recorded`, agrégation déterministe et recommandations.

---

### Phase 8 — Formulaires adaptatifs (EVO-0038 → EVO-0039) — ✅ FONDATION OPÉRATIONNELLE

**EVO-0038 — Remplisseur de formulaires adaptatif** ✅  
Persistance `form_templates` (plateforme/URL source, statut appris, confiance, champs JSON, mapping JSON), analyse de formulaire depuis les preuves locales, `GET /api/v1/forms/known`, `POST /api/v1/forms/analyze`.

> Note : remplissage live via navigateur automatisé (Playwright) n'est pas encore implémenté — c'est la prochaine étape.

**EVO-0039 — Adaptation plateforme et qualité de parsing** ✅  
Profils de plateforme/disponibilité depuis signaux source/parseur/crawl/discovery/rendement persistés ; matrice de statut de support parseur (déterministe/LLM/métadonnées-only/non-supporté) ; recommandations de qualité.

---

### Phase 9 — Mobile (EVO-0040 → EVO-0042) — ✅ CONTRATS POSÉS

**EVO-0040 — Application Android native** ✅  
Direction React Native établie en tant que client des API FastAPI REST+WebSocket existantes. `mobile/android-scaffold-contract.json` définit le contrat de scaffold borné. Aucun projet natif généré dans le slice A — ce contrat ouvre la voie à l'implémentation.

**EVO-0041 — Application iPhone native** ✅  
Même approche que Android pour iPhone, avec support APNs pour les notifications push. `mobile/iphone-scaffold-contract.json` et `mobile/iphone-notifications-contract.json` définissent les contrats.

**EVO-0042 — Onboarding universel** ✅  
Wizard d'onboarding universel accessible à tout type d'utilisateur. `POST /api/v1/onboarding/step/:n` par étape. LLM reconstruit le profil structuré depuis les réponses brutes. Support multilingue FR/EN/ES. Page React `/onboarding` intégrée.

```powershell
# Après python dev.py serve, ouvrir dans un navigateur
# http://localhost:8420/onboarding
```

---

### Phase 10 — Interface desktop "jeu" Godot (EVO-0046 → EVO-0065) — 🔒 CONÇUE, IMPLÉMENTATION GELÉE

> **État actuel** : tous les contrats de conception sont posés et documentés. L'implémentation Godot réelle est **gelée intentionnellement** jusqu'à ce que le gate suivant soit levé : au moins un envoi réel tracé en base locale (le code backend est prêt — l'envoi manuel via INIT-0099 existe, il faut maintenant valider un vrai envoi de bout en bout en production).

Cette phase transforme l'interface en **jeu desktop pixel-art** où la recherche d'emploi devient une aventure visuelle et interactive. L'architecture est entièrement spécifiée.

**EVO-0046 — Shell desktop Godot + bridge launcher local** *(PLANIFIÉ)*  
Coexistence et partage d'autorité entre l'UI React existante et le futur client Godot, chemin de lancement local honnête.

**EVO-0047 — Centre de modèles IA côté hôte** *(PLANIFIÉ)*  
Gestion des modèles LLM locaux restant fermement côté hôte ; contrats d'inventaire/benchmark/provenance/classement réutilisables par les consommateurs desktop/mobile.

**EVO-0048 — Surfaces de contrôle mobile companion** *(PLANIFIÉ)*  
Surfaces companion mobile read-first ; hôte desktop reste autoritaire ; contrats d'écriture bornés gérés par EVO-0049.

**EVO-0049 — Couplage appareil + sécurité commandes distantes** *(PLANIFIÉ)*  
Couplage, auth, audit, protection replay, révocation, ack/retry, et traçabilité des commandes pour le contrôle distant sécurisé.

**EVO-0050 — Scaffold projet Godot + bridge backend + launcher honnête** *(PLANIFIÉ — GELÉ)*  
Scaffold borné `game/`, shell bridge backend, chemin de lancement local honnête avec validation niveau smoke.

**EVO-0051 — Design system Godot + widgets runtime core** *(PLANIFIÉ — GELÉ)*  
HUD/panneaux/cartes/badges/onglets/barres/anneaux/KPI réutilisables ; stabilisation du thème/espacement/resize.

**EVO-0052 — State de session, navigation et orchestration de scènes** *(PLANIFIÉ — GELÉ)*  
Routage des écrans/propriété de scènes ; contrats selected/alert/live-state ; comportement de drill-down et retour.

**EVO-0053 — Scène QG et boucle de commandement principale** *(PLANIFIÉ — GELÉ)*  
QG comme scène hub principale ; campagnes en cours, opportunités élite, fil journal live, rappels entretiens.

**EVO-0054 — Scène Carte Mondiale et scanner** *(PLANIFIÉ — GELÉ)*  
Carte avec régions/hubs/routes/superpositions scanner ; feedback couverture/densité ; sélection de région et drill-down détail.

**EVO-0055 — Scènes Quêtes, Opportunités, et Intelligence Entreprise** *(PLANIFIÉ — GELÉ)*  
Cartes d'opportunités avec filtres ; détail sélectionné et bridge intelligence entreprise ; visibilité rareté/priorité/urgence.

**EVO-0056 — Scène Forge et vues de construction de documents** *(PLANIFIÉ — GELÉ)*  
Salle Forge avec variantes de documents/visibilité ATS/queue/états de compilation ; préparation de documents comme workflow équipement/loadout.

**EVO-0057 — Scène Campagnes et vues d'orchestration auto** *(PLANIFIÉ — GELÉ)*  
Cartes de campagnes/lancements en vague/pipeline d'état ; visibilité intensité/personnalisation/ressource/activation source.

**EVO-0058 — Scène Journal, notifications et live-ops** *(PLANIFIÉ — GELÉ)*  
Timeline d'événements ; états lu/non-lu ; panneaux de gravité/highlight ; activité machine live.

**EVO-0059 — Arène d'entretien, drills et feedback boss** *(PLANIFIÉ — GELÉ)*  
Scène recruteur/drill avec prompts/réponses/timer/score préparation/faiblesses/feedback ; surface de répétition boss-fight.

**EVO-0060 — Laboratoire, doctrines et règles d'autonomie** *(PLANIFIÉ — GELÉ)*  
Graphe de doctrines ; presets/seuils/règles d'autonomie ; états lock/unlock/select/actif comme scène interactive.

**EVO-0061 — Construction profil et bridge onboarding** *(PLANIFIÉ — GELÉ)*  
Fiche de construction candidat avec framing classe/spécialisation, compétences, langues, géographie, salaire, et préférences d'autonomie.

**EVO-0062 — Base agent et simulation de salle** *(PLANIFIÉ — GELÉ)*  
Vue base multi-salles ; staffing/activité salle/KPI par salle/alertes localisées ; logique de simulation bornée.

**EVO-0063 — Import d'assets, binding runtime et composition de scènes** *(PLANIFIÉ — GELÉ)*  
Presets d'import/regroupement atlas/binding d'animation ; remplacement de placeholders ; connexion des batches d'assets à la propriété de scènes.

**EVO-0064 — Automatisation visuelle gameplay + tests de régression lisibles** *(PLANIFIÉ — GELÉ)*  
Capture déterministe/golden images/interactions replay-driven/matrice resize/assertions lisibles par humain.

**EVO-0065 — Packaging desktop, launcher et distribution** *(PLANIFIÉ — GELÉ)*  
Chemin de packaging/launcher borné ; diagnostics d'échec ; attentes de distribution honnêtes.

---

### Phase 12 — Extraction de compétences GitHub (EVO-0066 → EVO-0072) — 🔴 PLANIFIÉ

> Prioritaire avant toute reprise du moteur autonome ou du client Godot. Pas d'UI React — interface = jeu Godot + CLI. Prérequis : merge de `fix/init-0100` vers main, puis création de la branche `feature/evo-0066-github-skills-db`.

**EVO-0066 — DB schema github_skills + github_repos + migration user_profile** *(EN COURS DE PLANIFICATION)*  
Tables `github_skills` (skill_name, confidence, evidence_count, channel_hits JSON) et `github_repos` (repo_name, language, stars, topics JSON, readme_excerpt) ; colonnes `github_username` / `github_token` ajoutées à `user_profile` ; package `src/app/github_skills/persistence.py`.

**EVO-0067 — Module d'extraction GitHub** *(PLANIFIÉ)*  
Port du moteur d'extraction multi-canal : 8 canaux asynchrones (langages, topics, README, commits, issues, bio, gists, pinned repos), ~400 règles de compétences dans `rules.py`, analyseur `analyzer.py`, orchestrateur `miner.py`.

**EVO-0068 — API REST GitHub skills** *(PLANIFIÉ)*  
5 endpoints : `POST /api/v1/github/extract`, `GET /api/v1/github/skills`, `GET /api/v1/github/repos`, `GET /api/v1/github/status`, `PUT /api/v1/github/token`.

**EVO-0069 — CLI GitHub skills** *(PLANIFIÉ)*  
Commandes `fastjobcrawler github-skills extract / show / sync-profile`.

```powershell
fastjobcrawler github-skills extract --username <USERNAME>
fastjobcrawler github-skills show
fastjobcrawler github-skills sync-profile
```

**EVO-0070 — Intégration scoring GitHub skills** *(PLANIFIÉ — OPTIONNEL)*  
Signal `_skill_overlap_score()` dans le scorer, +0.15 max bonus sur les offres dont les compétences détectées se recoupent avec le profil GitHub.

**EVO-0071 — Intégration letter engine GitHub repos** *(PLANIFIÉ — OPTIONNEL)*  
Injection des 3 repos les plus pertinents dans le contexte LLM de génération de lettre (`_build_profile_text()` dans `letter_engine.py`).

**EVO-0072 — Résumés LLM des repos GitHub** *(PLANIFIÉ — OPTIONNEL)*  
Canal Ollama dans `analyzer.py` pour générer des résumés sémantiques de repos ; désactivé par défaut (`use_llm=False`), timeout + fallback explicites.

---

### Phase 13 — Enrichissement du profil de compétences (EVO-0073 → EVO-0075) — 🔴 PLANIFIÉ

> Trois vecteurs complémentaires pour construire un profil de compétences riche depuis des sources existantes. Prérequis commun : schéma `user_profile` (INIT-0098 DONE). EVO-0073 et EVO-0074 peuvent être conduits en parallèle ; EVO-0075 suit pour exploiter les formations déclarées.

**EVO-0073 — Import de CV existant via markitdown** *(PLANIFIÉ)*  
Conversion de CV PDF/DOCX/HTML/image → Markdown via la librairie Microsoft `markitdown` ; extraction des champs structurés (nom, email, compétences, expériences, formations) par LLM local ; upsert profil avec preview + confirmation CLI.

```powershell
fastjobcrawler profile import-cv cv.pdf
fastjobcrawler profile import-cv cv.docx --force
```

**EVO-0074 — Extraction de compétences par dialogue LLM interactif** *(PLANIFIÉ)*  
Boucle de dialogue adaptatif (Ollama/Qwen3) : identifie les lacunes du profil existant, pose des questions ciblées (une à la fois), parse les réponses en faits structurés, persiste en temps réel dans `user_skills` + journal `profile_dialogue_log`. L'utilisateur peut taper `stop` ou `skip` à tout moment.

```powershell
fastjobcrawler profile enrich-skills
```

**EVO-0075 — Recherche web étendue sur diplômes et formations (Crawl4AI)** *(PLANIFIÉ)*  
Dépuis les diplômes/formations déclarés dans le profil, Crawl4AI cherche les programmes officiels (onisep.fr, universités .fr/.edu, gouvernement.fr) et extrait les matières/compétences enseignées ; persistance dans `user_skills` avec source `diploma_research` + URL de preuve ; journal `diploma_research_log`. Aucune donnée personnelle nominative dans les requêtes web.

```powershell
fastjobcrawler profile research-diplomas
```

---

## Vue d'ensemble : ce qui est utilisable aujourd'hui

### Commandes essentielles de bout en bout

```powershell
# 1. Installation (une seule fois)
python dev.py install
python dev.py bootstrap
fastjobcrawler db init

# 2. Configurer le profil (UI ou CLI)
# http://localhost:8420/onboarding

# 3. Sources — hardcodées + découverte autonome LLM
fastjobcrawler sources seed                  # charger les sources curatorées
fastjobcrawler sources discover-active       # découverte autonome : LLM génère des requêtes,
                                             # cherche sur DuckDuckGo, classe les URLs trouvées,
                                             # persiste les nouvelles sources candidates
fastjobcrawler sources discover-candidates   # harvesting par suivi de liens depuis les seeds
fastjobcrawler sources promote-candidates    # valider et promouvoir les candidates vers le registre

# 4. Crawler les offres
fastjobcrawler crawl run

# 5. Voir les meilleures offres
fastjobcrawler openings list

# 6. Lancer l'autopilot complet
fastjobcrawler workflow autopilot --max-auto-applications 5

# 7. Suivre depuis l'UI ou Sheets
# http://localhost:8420/applications
fastjobcrawler workflow refresh-to-sheets
```

### Ce que le moteur fait de manière autonome

**Découverte autonome de sources (INIT-0061)**

0. Génère des requêtes de recherche ciblées via LLM local (Ollama/Qwen3)
0. Interroge DuckDuckGo pour trouver des job boards et sites employeurs inconnus
0. Classe chaque URL découverte via LLM : type de site, pertinence, géographie, domaine
0. Persiste les nouvelles sources candidates pour revue et promotion

> Le moteur n'est pas limité aux sources hardcodées — il peut trouver un job board qui n'existe dans aucune seed.

**Candidatures et suivi (EVO-0024 à EVO-0027)**

1. Qualifie chaque offre contre le profil utilisateur
2. Génère une lettre de motivation personnalisée par LLM local
3. Envoie par email (SMTP) ou web form
4. Planifie et envoie les relances J+7, J+14
5. Détecte les réponses par polling IMAP
6. Classifie : entretien / refus / inconnu
7. Alerte l'utilisateur si entretien proposé

### Pages disponibles dans l'UI web (`http://localhost:8420`)

| Route | Fonctionnalité |
|---|---|
| `/` | Dashboard temps réel |
| `/machine` | Contrôle du pipeline, logs live |
| `/companies` | Table entreprises + intelligence |
| `/openings` | Offres crawlées + candidature rapide |
| `/applications` | Kanban des candidatures |
| `/sources` | Registre des sources + découverte |
| `/analytics` | Graphiques et métriques |
| `/settings` | Configuration système |
| `/profile` | Profil de prospection |
| `/cv` | CV Builder |
| `/interview-coach` | Simulation d'entretiens |
| `/onboarding` | Wizard d'onboarding |

---

## Ce qui reste à implémenter

| Priorité | Item | Description |
|---|---|---|
| **Prochaine** | EVO-0066 — DB schema GitHub skills | Tables github_skills + github_repos, migration user_profile |
| **Prochaine** | EVO-0067 — Module d'extraction GitHub | 8 canaux async, ~400 règles compétences, miner.py |
| **Prochaine** | EVO-0068 — API REST GitHub skills | 5 endpoints extract/show/repos/status/token |
| **Prochaine** | EVO-0069 — CLI GitHub skills | `github-skills extract/show/sync-profile` |
| **Prochaine** | EVO-0073 — Import CV via markitdown | PDF/DOCX/HTML → champs profil structurés |
| **Prochaine** | EVO-0074 — Dialogue LLM extraction compétences | Q&A adaptatif Ollama/Qwen3, persistance en temps réel |
| **Prochaine** | EVO-0075 — Recherche web diplômes (Crawl4AI) | Programmes officiels → extraction compétences enseignées |
| **Court terme** | Remplissage de formulaires live | Playwright + Crawl4AI pour remplir les ATS web |
| **Court terme** | Expansion multi-plateformes | Adaptation automatique à Lever, Workday, Greenhouse... |
| **Court terme** | INIT-0062 LLM Intelligence Upgrade | Recherche auto-correctrice, parsing universel d'offres |
| **Moyen terme** | Application Android réelle | React Native sur contrats EVO-0040 |
| **Moyen terme** | Application iPhone réelle | React Native + APNs sur contrats EVO-0041 |
| **Vision** | Interface Godot desktop | Phase 10 — débloquée dès que gate levé |
| **Vision** | Multi-utilisateurs / cloud | PostgreSQL, auth JWT/OAuth2 |

---

## Chiffres clés (mai 2026)

| Métrique | Valeur |
|---|---|
| Tests automatisés | **2 205** |
| CI GitHub Actions | ✅ verte |
| Version schéma DB | 20 |
| Items INIT implémentés | ~95 sur ~100 |
| Items EVO implémentés | 42 sur 75 |
| Items EVO planifiés | 33 (phase 10 Godot + mobile + phase 12 GitHub skills + phase 13 profil enrichi) |
| Items DISC implémentés | 4 sur 4 |
| Pages UI React | 12 |
| Endpoints API REST | 40+ |

---

## Stack technique

| Composant | Technologie |
|---|---|
| Backend | Python 3.11+, FastAPI, uvicorn |
| Base de données | SQLite (local-first, zéro serveur) |
| Crawler | Crawl4AI (Playwright-backed) |
| LLM | Ollama (modèles locaux — compatible avec tout modèle récent open-source) |
| Frontend | React + TypeScript + Vite + shadcn/ui + Tailwind CSS |
| Temps réel | WebSocket (asyncio) |
| PDF | WeasyPrint / Markdown → PDF |
| Tests | unittest (Python), 2 200+ tests |
| CI | GitHub Actions |
| Sync externe | Google Sheets API (gspread) |
| Email sortant | SMTP (transport injecté, configurable) |
| Email entrant | IMAP (polling de réponses) |
| Mobile futur | React Native (client des API existantes) |
| Desktop futur | Godot 4 (bridge vers l'API locale) |

---

## Pourquoi c'est différent

LinkedIn, Indeed, Welcome to the Jungle sont des **vitrines passives**. L'utilisateur doit tout faire à la main.

FastJobCrawler est la première plateforme qui :

1. Cherche activement à votre place (crawl autonome de centaines de sources)
2. Analyse et score chaque opportunité avec l'IA
3. Génère une candidature sur mesure (pas un template générique — une lettre adaptée à l'offre, l'entreprise, et la langue)
4. Envoie les candidatures automatiquement avec rate limiting intelligent
5. Relance automatiquement aux bons moments
6. Détecte les réponses et alerte quand un entretien est proposé
7. Prépare à l'entretien avec simulation IA personnalisée basée sur l'offre réelle
8. Tourne entièrement en local — **aucune donnée personnelle ne sort de votre machine**

Le tout pour un coût d'infrastructure : **zéro**.

---

*Document généré depuis l'état réel du repository (tracking/ et code source) — mai 2026.*  
*Toutes les fonctionnalités ✅ sont implémentées, testées, et validées en CI.*  
*Les items *(PLANIFIÉ)* ont leurs contrats de conception complets mais aucun code d'implémentation.*
