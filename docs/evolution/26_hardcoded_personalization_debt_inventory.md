# 26 - Hardcoded personalization debt inventory (INIT-0125-A)

Audit réalisé le 2026-05-31. Pas de code produit modifié dans ce pass.

---

## Résumé exécutif

Le codebase contient **5 familles de dette** de personnalisation hardcodée qui
bloquent tout bêta-testeur n'ayant pas le même profil que l'auteur original
(développeur Python/AI/Data à Toulouse, cherchant un CDI). Chaque famille est
un risque commercial bloquant : un testeur de Paris cherchant un poste RH ou
un commercial à Berlin obtiendra zéro résultat pertinent, ou pire, des
rejections actives de ses offres.

---

## Famille 1 — Scoring géographique Toulouse-only

**Impact : BLOQUANT** — tout poste présentiel/hybride hors Toulouse est
rejeté, quelle que soit la ville cible du bêta-testeur.

| Fichier | Symbole / Ligne | Dette |
|---|---|---|
| `src/app/scoring/scorer.py:52-58` | `_TOULOUSE_AREA_PATTERN` | Regex de rejet hardcodée : présentiel/hybride hors zone Toulouse 31xxx → score 0.05 |
| `src/app/scoring/scorer.py:142-146` | `score_job_opening()` | Branche de rejet : `"Onsite/hybrid outside Toulouse area"` |
| `src/app/scoring/scorer.py:44` | `_POSITIVE_LOCATION_PATTERNS` | `"Toulouse location"` est le seul signal de localisation positif non-remote |
| `src/app/scoring/normalizer.py:50,70` | `_TOULOUSE_PATTERN` | Normalisation de ville limitée à Toulouse comme cas principal |
| `src/app/config/settings.py:8-17` | `DEFAULT_PRIMARY_GEOGRAPHIES` | 9 communes de l'agglomération toulousaine comme géographies par défaut du produit |

**Remplacement cible :** `TargetProfile.locations` + `TargetProfile.remote_policy`
alimentant la logique de scoring. Le rejet géographique doit consulter le
profil utilisateur, pas une constante produit.

---

## Famille 2 — Patterns de titres de rôles AI/Data/DevOps hardcodés

**Impact : BLOQUANT** — un utilisateur cherchant "Chef de projet", "Designer"
ou "Commercial" recevra des rejections actives sur tous ses postes cibles.

| Fichier | Symbole / Ligne | Dette |
|---|---|---|
| `src/app/scoring/scorer.py:20-29` | `_POSITIVE_TITLE_PATTERNS` | 9 patterns positifs hardcodés : Python, Data Engineer, Data Scientist, ML Engineer, Backend, Fullstack, DevOps, Software Engineer, Architect |
| `src/app/scoring/scorer.py:31-40` | `_NEGATIVE_TITLE_PATTERNS` | 8 patterns négatifs hardcodés : Sales, Finance, RH, Marketing, Design, PM/PO, Support, Stage — tous légitimes pour d'autres profils |
| `src/app/cv_generation.py:23-47` | `_KNOWN_ATS_TERMS` | 27 termes ATS fixés sur la stack Python/Cloud/AI — invisibles pour d'autres secteurs |

**Remplacement cible :** `TargetProfile.target_roles`, `TargetProfile.excluded_roles`,
`TargetProfile.required_skills`. Les patterns positifs/négatifs doivent être
générés depuis le profil. Le shim de compatibilité préserve le comportement
actuel si aucun profil n'est défini.

---

## Famille 3 — Intelligence entreprise couplée à Toulouse et AI/Data

**Impact : ÉLEVÉ** — le score de pertinence entreprise et les critères
d'inclusion sont construits autour de deux signaux fixes : présence à Toulouse
et secteur AI/Data.

| Fichier | Symbole / Ligne | Dette |
|---|---|---|
| `src/app/enrichment/company_intelligence.py:273` | `compute_ai_data_relevance()` | Score AI/Data calculé indépendamment de tout profil utilisateur |
| `src/app/enrichment/company_intelligence.py:350-362` | `compute_toulouse_relevance()` | Score Toulouse calculé indépendamment de tout profil utilisateur |
| `src/app/enrichment/company_intelligence.py:463-474` | `compute_inclusion_reason()` | Critères d'inclusion : `ai_data_relevance >= 0.3 OR toulouse_relevance >= 0.5` |
| `src/app/enrichment/company_intelligence.py:513-530` | `compute_priority_score()` | Boost de priorité si `ai_data_relevance >= 0.3` |
| `src/app/enrichment/company_evidence_harvest.py:93,198,315,322,393,437,444` | `_TOULOUSE_RE`, `toulouse_signals_found`, `has_toulouse_signal` | Détection de signal Toulouse embarquée dans la structure de résultat |
| `src/app/db/bootstrap.py:99-100` | colonnes schema | `has_toulouse_presence`, `toulouse_relevance_score` comme colonnes de premier rang |
| `src/app/reporting/master_tracker.py:48,110,243,249,262,266,268,571` | `intelligence_toulouse_relevance_score` | Colonne de reporting et logique de tri Toulouse |

**Remplacement cible :** `TargetProfile.locations` et `TargetProfile.sectors`
alimentant `compute_location_relevance()` et `compute_sector_relevance()`
génériques. Les colonnes de schéma deviennent `location_relevance_score` et
`sector_relevance_score` avec migration additive.

---

## Famille 4 — Seeds de sources géographiques et sectorielles hardcodées

**Impact : ÉLEVÉ** — les URLs de crawl initiales encodent Toulouse + rôle
développeur. Un testeur à Lyon cherchant un poste finance commencera avec
zéro source pertinente.

| Fichier | Lignes | Dette |
|---|---|---|
| `src/app/sources/seed.py:315-373` | 7 sources Indeed/Glassdoor/LinkedIn/Monster/Talent/SimplyHired/Jooble | URLs hardcodées avec `l=Toulouse` et `q=développeur` |
| `src/app/sources/seed.py:407-413` | French Tech Toulouse | Source locale Toulouse uniquement |
| `src/app/sources/seed.py:551-578` | Airbus, Thales, Continental, CGI | Employeurs aéronautique/défense spécifiques à Toulouse |
| `src/app/sources/seed.py:110-173` | AIJobs.tech/com/net, DataJobs, HuggingFace | Sources AI/Data uniquement, sans équivalent pour d'autres secteurs |
| `src/app/sources/discovery.py:946-949` | `"toulouse"` dans la table de géographies | Ville hardcodée dans la logique de découverte |
| `src/app/sources/profile_query_builder.py:135` | `is_french_tech_city()` | Whitelist de 6 villes françaises hardcodées |

**Remplacement cible :** Seeds organisées en **packs de sources** (INIT-0129) :
`pack_fr_general`, `pack_toulouse_local`, `pack_ai_data`, `pack_aerospace`,
etc. Seuls les packs compatibles avec `TargetProfile` sont activés au bootstrap.
Les URLs avec géographie/rôle hardcodés passent en "source pack legacy" avec
flag `requires_profile_override=True`.

---

## Famille 5 — Profil utilisateur singleton et données demo non isolées

**Impact : CRITIQUE pour beta multi-utilisateurs** — une seule instance de
profil est possible, les données ne sont pas isolées par utilisateur.

| Fichier | Symbole / Ligne | Dette |
|---|---|---|
| `src/app/db/bootstrap.py:32,341,367,572,595` | table `user_profile` | Table singleton sans `user_id` / `workspace_id` |
| `src/app/llm/motivation_writer.py:33-50` | `build_user_context()` | Lit le profil depuis un fichier JSON user-specific ou depuis la table singleton |
| `src/app/applier/letter_engine.py` | `_build_user_context_from_db()` | Lecture profile singleton sans isolation |
| `src/app/interview_simulation.py` | `get_cv_profile()` calls | CV profile singleton sans `user_id` |
| Toutes les routes `src/app/server/routes/` | pas de `current_user` | Aucun middleware d'authentification ni résolution d'utilisateur courant |

**Remplacement cible :** `user_id` + `workspace_id` sur toutes les tables
possédées (INIT-0131, INIT-0132). Mode dev local avec `user_id=1` par défaut
(shim explicitement nommé `FASTJOBCRAWLER_LOCAL_DEV_MODE`).

---

## Récapitulatif des remplacements par item

| Dette | Item de correction | Priorité |
|---|---|---|
| `TargetProfile` domain manquant | INIT-0126 | 1 |
| Scoring géographique + titres hardcodés | INIT-0127 | 2 |
| Intelligence entreprise AI/Toulouse | INIT-0128 | 3 |
| Seeds de sources hardcodées | INIT-0129 | 4 |
| Reporting/export Toulouse-centré | INIT-0130 | 5 |
| Profil singleton + pas d'auth | INIT-0131, INIT-0132 | 6-7 |

---

## Shim de compatibilité obligatoire

Chaque refactor doit être accompagné d'un profil de compatibilité explicite :

```python
# Exemple — à implémenter dans INIT-0126
COMPATIBILITY_PROFILE = TargetProfile(
    target_roles=["Python developer", "Data Engineer", "ML Engineer", "Backend", "DevOps"],
    excluded_roles=["Sales", "HR", "Finance", "Marketing", "Design", "PM"],
    locations=["Toulouse"],
    remote_policy="hybrid_or_remote",
    country="FR",
    # ... autres champs avec les valeurs actuelles hardcodées
    _is_compat_default=True,  # flag explicite — jamais confondu avec un vrai profil
)
```

Ce shim est **le seul** endroit où Toulouse/AI/Data peut rester hardcodé.
Il doit disparaître dès qu'un vrai profil utilisateur existe.

---

## Ce qui n'est PAS dans cet audit

- Noms propres dans les données de test (fixtures) — hors scope produit.
- Références Toulouse dans les parsers de sources dédiées (ex : `indeed_fr_parser.py`) — ces parsers sont par définition spécifiques à une source.
- Contenu des fichiers de documentation (`docs/evolution/`) — pas du code produit.
