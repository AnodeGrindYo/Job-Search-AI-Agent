# 01 — Audit de l'état actuel

## Ce qui existe

### Infrastructure
- Repository Python structuré, 62 tracking items (INIT-0001 à INIT-0062) — tous DONE
- ~1700 tests unitaires (unittest), tous passants
- CI GitHub Actions fonctionnel
- dev.py avec install / bootstrap / test / validate
- Virtualenv local (.venv), Python 3.13

### Base de données (SQLite, 11 tables)
| Table | Rôle |
|-------|------|
| `companies` | Entreprises découvertes (nom, domaine, HQ, type, secteur, scores) |
| `sources_registry` | Sources web enregistrées (URL, type, parseur, planning crawl) |
| `source_crawl_planning_overrides` | Overrides manuels de planification crawl |
| `job_openings` | Offres d'emploi détectées |
| `application_targets` | Points de candidature (URL carrières, formulaires) |
| `company_intelligence` | Snapshots d'intelligence entreprise (LLM) |
| `applications` | Candidatures tracées |
| `execution_logs` | Logs d'exécution |
| `source_candidates` | Candidats source découverts (pré-promotion) |
| `workflow_runs` | Journal des cycles autopilot |
| `workflow_run_steps` | Détail par étape de chaque cycle |

### Pipeline autopilot (9 étapes)
1. **seed_discovery** — Découverte depuis les graines curées
2. **source_expansion** — Expansion du registre de sources
3. **candidate_promotion** — Promotion des candidats en sources effectives
4. **crawl_openings** — Crawl des sources pour récupérer les offres
5. **company_evidence_harvest** — Récolte d'evidences sur les entreprises
6. **company_intelligence** — Analyse LLM des entreprises
7. **motivation_letters** — Génération de lettres de motivation (LLM)
8. **master_tracker_refresh** — Reconstruction de la vue maître
9. **sheets_sync** — Synchronisation vers Google Sheets

### CLI (commandes principales)
- `fastjobcrawler workflow autopilot` — Lance le pipeline complet
- `fastjobcrawler workflow build-proof-tracker` — Construction manuelle
- `fastjobcrawler openings list/inspect/export` — Gestion des offres
- `fastjobcrawler applications list/inspect/create/update/export` — Candidatures
- `fastjobcrawler companies list/inspect/update/export` — Entreprises
- `fastjobcrawler sources expand-registry` — Expansion sources
- `fastjobcrawler workflow generate-letters` — Lettres de motivation
- `fastjobcrawler workflow run-continuously` — Mode boucle continue

### LLM
- Ollama local (Qwen3:8b par défaut)
- Client HTTP dans `src/app/llm/ollama_client.py`
- Utilisé pour : classification de sources, intelligence entreprise, lettres de motivation
- Extraction LLM d'offres depuis pages non-structurées

### Google Sheets
- Synchronisation automatique de 4 worksheets :
  - master_tracker, openings, applications, companies
- Authentification via service account gspread

### Reporters console
- `live_console.py` : LiveReporter avec Rich (spinners, couleurs, formatage détaillé)
- Intégré dans le cycle autopilot via `--verbose`

---

## Forces

1. **Fondations solides** — Schema DB bien défini, persistence propre, séparation des concerns
2. **Pipeline complet end-to-end** — De la découverte → crawl → analyse → lettre → sync
3. **LLM intégré** — Classification, intelligence, génération réellement fonctionnels
4. **Test discipline** — 1700+ tests, validation stricte
5. **Tracking rigoureux** — 62 items de suivi, tous documentés

## Faiblesses actuelles

### F1 — Pas de visibilité temps réel
Le mode `--verbose` ne montre que des lignes horodatées. Impossible de comprendre
l'état global du système à un instant donné.

### F2 — Pas d'interactivité
Aucun moyen de modifier le comportement de l'agent pendant qu'il tourne.
Il faut l'arrêter, modifier la DB ou la CLI, et relancer.

### F3 — Google Sheets comme seule « UI »
Le Sheets est plat, peu visuel, ne montre pas les relations entre entités,
ne montre pas l'historique, ne montre pas les scores de manière intuitive.

### F4 — Pas d'API
La seule interface est la CLI. Impossible de construire une UI dessus directement.

### F5 — Pas de notifications
Si une offre disparaît ou qu'un crawl échoue, personne n'est prévenu.

### F6 — Pas de recommandations d'action
Le système ne dit pas « tu devrais postuler ici maintenant » ou « cette offre
va expirer ». Il faut interpréter le Sheets soi-même.

### F7 — Pas d'accès mobile
Le système ne fonctionne que sur le PC où il tourne.

---

## Conclusion

Les **fondations sont excellentes**. Le moteur (crawl + LLM + DB + pipeline) est
fonctionnel, bien testé et bien structuré. Ce qui manque est entièrement dans la
**couche de présentation, d'interaction et de pilotage**. L'architecture existante
supporte parfaitement l'ajout d'un serveur API et d'une UI sans modification
fondamentale du cœur.
