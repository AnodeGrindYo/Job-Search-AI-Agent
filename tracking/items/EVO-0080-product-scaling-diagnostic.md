# EVO-0080 - Diagnostic scaling chaine de candidature — promesse centaines d'un coup

## Metadata
- Status: DONE
- Phase: 15
- Branch: feature/evo-0080-product-scaling-diagnostic
- Depends on: EVO-0079
- Related docs: .tmp/volume_regression_diagnostic_20260518-140329/VOLUME_DIAGNOSTIC_REPORT.md, tracking/items/EVO-MASTER.md

## Contexte

EVO-0079 a levé le goulot de pagination du crawl. Le diagnostic volume du 2026-05-18 a prouvé que le moteur brut peut parser 377 offres et persister 259 offres uniques sur un runtime propre avec 7 sources actives.

La promesse produit complète — plusieurs centaines de candidatures soumises automatiquement en un seul cycle — reste hors de portée. Ce document est le diagnostic complet qui identifie les 5 couches de blocage, définit les sous-items exécutables EVO-0081 à EVO-0085, et fixe les conditions de succès vérifiables.

## Etat mesuré (2026-05-18)

| Métrique | Valeur observée | Source de vérité |
|---|---|---|
| Sources seed total | 59 | `sources catalog-summary` |
| Sources crawlables actives | 7 | `sources catalog-summary` |
| Candidats découverts (harvest) | 407 | `sources harvest-discovery --limit-sources 7 --limit-pages 20` |
| Candidats promus | 50 / 217 | `sources promote-candidates --limit 50` |
| Sources après promotion | 109 total | `sources catalog-summary` |
| Sources crawlables après promotion | 7 (inchangé) | `sources catalog-summary` |
| Offres uniques / cycle complet | 259 | `openings list --format count` |
| Candidatures draft générées | non mesuré | — |
| Candidatures soumises (toutes voies) | 0 réelle | `application_send_attempts` |
| Entreprises avec careers_url | 0 | `companies list` |
| Entreprises avec email spontané | 0 | `companies list` |

## Promesse produit ciblée

| Métrique | Cible EVO-0085 |
|---|---|
| Sources crawlables actives | ≥ 30 |
| Offres uniques / cycle | ≥ 500 |
| Candidatures draft générées / cycle | ≥ 200 |
| Candidatures soumises (email + webform) / cycle | ≥ 100 tracées en DB |
| Entreprises avec canal spontané détecté | ≥ 20 |
| Autopilot cycle complet sans timeout | oui |

---

## GAP-1 : Sources découvertes → sources crawlables (couche funnel entrée)

### Symptôme
`sources catalog-summary` reste à 7 sources crawlables après la découverte de 407 candidats et la promotion de 50 d'entre eux.

### Cause racine
Les sources promues ont `parser_name = null` et `status = pending`. Le moteur de crawl (`run_crawl_sources`) ne consomme que les sources dont `status = active` et `parser_name IS NOT NULL`. Il n'existe aucun chemin automatique "candidat promu → parser assigné → statut active".

### Sous-gap A — Qualité de la promotion
La commande `sources promote-candidates` promeut :
- Des pages d'offres individuelles (URLs avec `/job/`, `/offer/`, `/position/`).
- Des liens "Apply" ou "Browse all jobs" sans URL de listing réelle.
- Des pages marketing (Airbus, groupes de recrutement) non exploitables par un parser listing.

Ces candidats deviennent des sources `job_board` avec `parser_name = null` — ils encombrent le registre sans ajouter de capacité de crawl.

### Sous-gap B — Aucun parser générique ATS
Les 187 candidats `company_careers` pointent vers Workday, Greenhouse, Lever, SmartRecruiters, Welcome to the Jungle. Aucun parser générique pour ces plateformes n'existe dans `src/app/parsers/`. Le parser le plus proche est `aijobs_com_parser.py` et `aijobs_tech_parser.py`, tous deux spécifiques à leurs domaines.

### Sous-gap C — Aucun chemin activation automatique
Même si un parser générique existait, le chemin "assigner parser → passer status active" doit être automatique (règle de matching domain → parser) pour que la promotion soit utile sans intervention manuelle.

### Correction planifiée
→ **EVO-0081** : Filtre de qualité promotion + parser générique ATS/careers + règle d'assignation automatique.

---

## GAP-2 : Enrichissement entreprises → canaux de candidature spontanée

### Symptôme
219 entreprises créées depuis les offres crawlées. 0 `careers_url`. 0 email spontané. 0 URL de candidature spontanée. La commande `companies build-intelligence --only-missing --limit 5` produit 0 intelligence utile.

### Cause racine
Le step `harvest-intelligence` persiste un statut `evidence_harvested` mais ne stocke pas les URL/email de contact extraits des pages crawlées. Le step `build-intelligence` reçoit donc des lignes `company_intelligence` vides et les saute sans erreur.

### Sous-gap A — Post-traitement harvest
Les pages careers/about crawlées durant le harvest contiennent les URLs de candidature et les emails, mais aucun post-traitement ne les extrait et ne les persiste dans `companies.careers_url` ou `companies.spontaneous_application_email`.

### Sous-gap B — Prompts LLM build-intelligence
Les prompts `build-intelligence` ne reçoivent pas le texte brut des pages crawlées comme contexte. Sans contenu réel, le LLM ne peut pas produire de `summary_short`, de signaux techniques, ni de `fit_score`.

### Correction planifiée
→ **EVO-0082** : Post-traitement harvest entreprises + prompts build-intelligence avec contenu réel.

---

## GAP-3 : Génération de candidatures à l'échelle (couche throughput)

### Symptôme
Sur 259 offres disponibles, le nombre de candidatures draft générées par cycle n'est pas mesuré. Avec des appels LLM séquentiels pour chaque lettre, un cycle de 200 candidatures prendrait entre 30 minutes et plusieurs heures selon le modèle local.

### Cause racine
`candidate_generation` (EVO-0025) génère les lettres de façon séquentielle. Il n'existe pas de budget de cycle explicite limitant le nombre d'offres traitées par run ni de mécanisme de skip pour les offres déjà traitées dans un cycle récent (sauf `status != pending`).

### Sous-gap A — Pas de budget cycle génération
Aucun paramètre `--max-letters` équivalent au `--max-auto-applications` de la queue auto-apply n'existe pour le step `candidate_generation`. Sur 259 offres, chaque relance regénère toutes les offres sans lettre.

### Sous-gap B — Pas de cooldown inter-cycles
Une offre traitée sans succès dans un cycle précédent (lettre échouée) n'est pas marquée "à ignorer temporairement". Elle est retentée à chaque cycle.

### Correction planifiée
→ **EVO-0083** : Budget cycle génération + cooldown + mesure de throughput.

---

## GAP-4 : Fiabilité de l'autopilot (couche orchestration)

### Symptôme
Dans le test du 2026-05-18, l'autopilot a :
- Timeout pendant le step `harvest-discovery`.
- Promu des sources malgré `--max-sources-to-promote 0`.
- Rencontré une erreur `UnicodeEncodeError` sous PowerShell sans `PYTHONIOENCODING=utf-8`.

### Cause racine A — Limite --limit 0 non respectée
`sources promote-candidates --promotable-only --limit 0` devrait promouvoir 0 candidat. Le comportement observé suggère que la limite à 0 est interprétée comme "illimitée" ou ignorée.

### Cause racine B — Timeout harvest par source manquant
`sources harvest-discovery` n'a pas de timeout par-source. Une source lente peut bloquer le step indefiniment.

### Cause racine C — Encodage Windows non injecté
Sous PowerShell Windows, les sous-processus Python héritent d'une locale cp1252. Les chaînes UTF-8 provenant des offres (accents, emojis) provoquent des `UnicodeEncodeError` dans `sys.stdout.write`. Le fix `PYTHONIOENCODING=utf-8` n'est pas injecté automatiquement.

### Sous-gap D — Letter CLI ignore --root-dir
La commande de génération de lettres ignore `--root-dir`, ce qui empêche les tests isolés (DB temporaire) de fonctionner correctement.

### Correction planifiée
→ **EVO-0084** : Fix limites autopilot + timeout par source + encodage Windows + --root-dir CLI lettre.

---

## GAP-5 : Preuve mesurée manquante

### Symptôme
Aucun run de bout en bout complet et documenté sur runtime propre ne mesure les 6 métriques de la promesse produit simultanément. Le diagnostic 2026-05-18 a mesuré le volume crawl (259 offres), mais pas les candidatures générées ni les soumissions.

### Correction planifiée
→ **EVO-0085** : Run complet mesuré + proof pack documenté avec toutes les métriques.

---

## Ordre d'exécution obligatoire

```
EVO-0081 (qualité sources + parser ATS)
    ↓
EVO-0082 (enrichissement entreprises)
    ↓
EVO-0083 (throughput génération candidatures)
    ↓
EVO-0084 (fiabilité autopilot + encodage Windows)
    ↓
EVO-0085 (preuve volume run complet)
```

EVO-0081 est la priorité absolue car sans ≥ 30 sources crawlables, les offres restent insuffisantes pour atteindre 200+ candidatures.

EVO-0082 peut être parallélisé avec EVO-0083 si EVO-0081 est en cours de validation.

EVO-0084 doit précéder EVO-0085 pour garantir un run propre.

---

## Conditions de succès globales (gate EVO-0085)

Les 6 métriques suivantes doivent être prouvées par un run local sur runtime propre, documenté dans un proof pack :

1. `sources catalog-summary` affiche ≥ 30 sources crawlables actives.
2. `openings list --format count` affiche ≥ 500 offres uniques après un cycle de crawl.
3. ≥ 200 candidatures draft générées dans le même cycle (mesurées avant soumission).
4. ≥ 100 lignes dans `application_send_attempts` avec `status = sent` après le cycle auto-apply.
5. Le cycle autopilot complet se termine sans timeout et sans promotion non bornée.
6. Un proof pack exportable est produit avec `master_tracker ≥ 200 lignes`, `openings ≥ 500`, résumé des soumissions ≥ 100.

---

## Work log
- 2026-05-18 : Diagnostic établi depuis VOLUME_DIAGNOSTIC_REPORT.md (run propre 259 offres, 7 sources actives, 0 candidature soumise, 0 canal spontané).
- 2026-05-18 : 5 gaps documentés. Sous-items EVO-0081 à EVO-0085 créés et versionnés.
- 2026-05-18 : EVO-MASTER.md mis à jour — phase 15 ouverte, EVO-0081 défini comme prochain item exécutable.

## Verification notes
- Item diagnostique — aucun code modifié dans cette slice.
- `python dev.py validate` non relancé (aucun code touché).
- Commit + push sur `feature/evo-0080-product-scaling-diagnostic`.
