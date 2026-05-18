# EVO-0085 - Run de preuve volume : toutes les métriques prouvées simultanément

## Metadata
- Status: NOT STARTED
- Phase: 15
- Branch: feature/evo-0085-volume-proof-run
- Depends on: EVO-0081, EVO-0082, EVO-0083, EVO-0084
- Related docs: tracking/items/EVO-0080-product-scaling-diagnostic.md, tracking/items/EVO-MASTER.md

## Contexte

EVO-0080 a identifié que la promesse produit (plusieurs centaines de candidatures d'un coup) n'est pas encore mesurée de bout en bout. EVO-0081 à EVO-0084 corrigent les 4 couches de blocage. Ce slice est la preuve finale que toutes les corrections convergent.

Ce n'est pas un item de développement. C'est un item de validation et de documentation d'un run complet.

## Scope

### Pré-requis vérifiés avant le run
- EVO-0081 DONE : `sources catalog-summary` affiche ≥ 30 sources crawlables.
- EVO-0082 DONE : ≥ 20 entreprises ont `spontaneous_application_possible = True`.
- EVO-0083 DONE : `--max-letters-per-cycle` disponible et throughput rapport activé.
- EVO-0084 DONE : `--limit 0` correct, timeout par source, encodage Windows OK.
- Runtime propre : DB vide ou DB réinitialisée (`python dev.py bootstrap`).

### Script du run de preuve

Le run doit suivre cette séquence et capturer toutes les sorties :

```
# 1. Bootstrap propre
python dev.py bootstrap

# 2. Crawl complet avec toutes les sources actives
fastjobcrawler sources crawl-all --page-limit 5

# 3. Harvest discovery
fastjobcrawler sources harvest-discovery --source-timeout-seconds 120

# 4. Promote candidates (filtré)
fastjobcrawler sources promote-candidates --promotable-only --limit 200

# 5. Crawl des nouvelles sources promues
fastjobcrawler sources crawl-all --page-limit 3

# 6. Build intelligence entreprises
fastjobcrawler companies harvest-intelligence --limit 100
fastjobcrawler companies build-intelligence --only-missing --limit 100

# 7. Génération candidatures (avec budget)
fastjobcrawler workflow run-step candidate_generation --max-letters-per-cycle 200

# 8. Auto-apply queue
fastjobcrawler workflow run-step auto_apply --max-auto-applications 150

# 9. Mesure des métriques
fastjobcrawler sources catalog-summary
fastjobcrawler openings list --format count
fastjobcrawler applications list --format count --status draft
fastjobcrawler applications list --format count --status sent
fastjobcrawler companies list --filter spontaneous_application_possible=true --format count
```

### Proof pack à produire
- Fichier `artifacts/proof_pack_EVO-0085/` contenant :
  - `run_summary.md` : métriques mesurées vs cibles EVO-0080.
  - `master_tracker_full.csv` exporté depuis la DB (≥ 200 lignes).
  - `openings_full.csv` exporté depuis la DB (≥ 500 lignes).
  - `applications_sent.csv` exporté depuis la DB (≥ 100 lignes avec status=sent).
  - Logs du cycle autopilot (ou stdout capturés).
  - Screenshot / terminal output de `sources catalog-summary` affichant ≥ 30 sources actives.

### Rapport de preuve
`artifacts/proof_pack_EVO-0085/run_summary.md` doit contenir un tableau :

| Métrique | Cible EVO-0080 | Valeur observée | Atteint ? |
|---|---|---|---|
| Sources crawlables actives | ≥ 30 | ? | ? |
| Offres uniques / cycle | ≥ 500 | ? | ? |
| Candidatures draft générées / cycle | ≥ 200 | ? | ? |
| Candidatures soumises (email + webform) / cycle | ≥ 100 | ? | ? |
| Entreprises avec canal spontané | ≥ 20 | ? | ? |
| Autopilot cycle sans timeout | oui | ? | ? |

### Si une métrique n'est pas atteinte
- Documenter la cause dans `run_summary.md`.
- Ne pas modifier le statut de cet item à DONE.
- Ouvrir un item de suivi ciblé (EVO-0086+) si nécessaire.
- Ne pas prétendre que la promesse est atteinte si une métrique est manquante.

### Hors scope
- Optimisations post-preuve.
- Déploiement cloud.
- Intégrations tierces.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0085 - Run de preuve volume : toutes les métriques prouvées simultanément
BRANCHE AUTORISEE : feature/evo-0085-volume-proof-run

PRÉ-REQUIS : EVO-0081, EVO-0082, EVO-0083, EVO-0084 doivent être DONE avant d'exécuter ce prompt.

OBJECTIF : Exécuter le run de preuve complet sur runtime propre et produire le proof pack documentant les 6 métriques EVO-0080 simultanément.

SÉQUENCE :
1. Vérifier que les 4 pré-requis sont DONE dans les fichiers tracking.
2. Lancer python dev.py bootstrap pour un runtime propre.
3. Exécuter la séquence complète définie dans le scope EVO-0085 en capturant toutes les sorties.
4. Mesurer les 6 métriques avec les commandes CLI de mesure.
5. Produire artifacts/proof_pack_EVO-0085/ avec run_summary.md + CSV exports.
6. Si une métrique n'est pas atteinte, documenter la cause et NE PAS marquer EVO-0085 DONE.

VALIDATION :
- Le proof pack existe et est complet.
- run_summary.md contient le tableau avec les 6 métriques renseignées.
- Toutes les métriques ≥ cibles EVO-0080 (sauf si documenté comme bonne raison de non-atteinte).
- python dev.py validate passe.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] `sources catalog-summary` affiche ≥ 30 sources crawlables actives après le run.
- [ ] `openings list --format count` affiche ≥ 500 offres uniques.
- [ ] ≥ 200 candidatures draft générées dans le cycle.
- [ ] ≥ 100 lignes dans `application_send_attempts` avec `status = sent`.
- [ ] ≥ 20 entreprises avec `spontaneous_application_possible = True`.
- [ ] Le cycle autopilot complet se termine sans timeout.
- [ ] `artifacts/proof_pack_EVO-0085/run_summary.md` existe avec le tableau des 6 métriques renseignées.
- [ ] `artifacts/proof_pack_EVO-0085/master_tracker_full.csv` contient ≥ 200 lignes.
- [ ] `artifacts/proof_pack_EVO-0085/applications_sent.csv` contient ≥ 100 lignes.
- [ ] `python dev.py validate` passe.
- [ ] Commit + push sur `feature/evo-0085-volume-proof-run`.

## Work log
_(à remplir lors de l'exécution)_

## Verification notes
_(à remplir lors de la validation)_

## Follow-up notes
- Si les métriques sont atteintes, ce proof pack constitue la preuve de faisabilité pour les partenaires et les financements.
- Post-EVO-0085, ouvrir une phase 16 pour optimiser (parallélisation, déduplication, qualité des lettres, monitoring).
