# EVO-0087 - Parseurs haute priorité et activation des sources pending

## Metadata
- Status: DONE
- Phase: 16
- Branch: feature/evo-0087-high-priority-parsers
- Depends on: EVO-0086
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le diagnostic EVO-0085 confirme que 3 sources ont des parseurs fonctionnels (We Work Remotely × 5 catégories, aijobs.com, aijobs.net/tech). Les 30+ sources dans `src/app/sources/seed.py` avec `status="pending"` restent non crawlées faute de parseur enregistré. Les 1846 sources promues ont `parser_name="generic_ats_parser"` mais ce parseur retourne quasi-zéro résultat sur des pages careers génériques avec JS.

**Volume bloqué :** La sélection `eligible[:max_sources]` dans `run_crawl_sources` ne peut retourner que les 7 sources actives en tête de file. Ajouter des parseurs pour les sources pending à fort volume (Indeed.fr, RemoteOK, Remotive, WTTJ, APEC) est le levier d'impact maximal sur le volume d'offres.

Les parseurs ATS natifs (Greenhouse JSON, Lever JSON, Ashby JSON) sont traités séparément en EVO-0088 pour cause de complexité distincte.

## Scope

### Inspection obligatoire
- Lire `src/app/parsers/registry.py` : parseurs enregistrés, interface commune (signature, valeur de retour).
- Lire `src/app/parsers/weworkremotely.py` ou `aijobs_com_parser.py` : pattern de parseur existant.
- Lire `src/app/sources/seed.py` lines 1-100 : `CURATED_SOURCE_DEFINITIONS` et champs `parser_name`, `status`.
- Lire `tests/test_aijobs_com_parser.py` : pattern de test existant (fixtures HTML statiques, interface attendue).
- Lire `src/app/crawlers/run_sources.py` : comment le parseur est sélectionné et appelé.

### Parseurs à implémenter (par ordre de priorité volume)
Chaque parseur doit :
- Accepter `html: str` et retourner une liste de dicts (`title`, `company`, `location`, `url`, `remote`, `description`).
- Retourner une liste vide (pas une exception) si la page ne contient pas d'offres.
- Ne pas faire d'appel réseau ni LLM.
- Être testable offline avec fixtures HTML statiques.

**1. RemoteOK** (`src/app/parsers/remoteok_parser.py`)
- URL pattern : `https://remoteok.com/remote-{tag}-jobs`
- HTML : balises `<tr class="job">` avec `data-slug`, `td.company`, `td.position`
- Volume potentiel : 500-2000 offres/jour

**2. Remotive** (`src/app/parsers/remotive_parser.py`)
- URL pattern : `https://remotive.com/remote-jobs/{category}`
- HTML : liste d'articles, titre en `<h2>`, company en `<span class="company">`, location
- Volume potentiel : 200-500 offres/jour

**3. Indeed.fr** (`src/app/parsers/indeed_fr_parser.py`)
- URL pattern : `https://fr.indeed.com/jobs?q={titre}&l={ville}`
- HTML : `<div class="job_seen_beacon">`, `<span class="jobTitle">`, `<span class="companyName">`
- Volume potentiel : 500-5000 offres/recherche
- Note : Indeed peut bloquer les crawlers ; le parseur doit retourner vide proprement si structure non trouvée.

**4. Welcome to the Jungle** (`src/app/parsers/wttj_parser.py`)
- URL pattern : `https://www.welcometothejungle.com/fr/jobs?refinementList%5Boffice_type%5D%5B%5D=remote`
- HTML : `<article>` avec `data-testid="job-list-item-wrapper"`, titre en `<h4>`, company en `<span>`
- Volume potentiel : 300-1000 offres/jour

**5. AI-Jobs.net** (`src/app/parsers/ai_jobs_net_parser.py`)
- Compatible avec le parseur `aijobs_tech` existant ? → vérifier d'abord via inspection. Si oui, enregistrer l'alias dans `_AIJOBS_TECH_COMPATIBLE_SOURCES`. Si non, implémenter séparément.

### Enregistrement dans le registry
- Enregistrer chaque nouveau parseur dans `src/app/parsers/registry.py`.
- Nommer les parseurs : `"remoteok"`, `"remotive"`, `"indeed_fr"`, `"welcometothejungle"`, `"ai_jobs_net"`.

### Activation des sources pending
- Dans `src/app/sources/seed.py`, mettre `status="active"` pour les entrées ayant un `parser_name` nouvellement enregistré.
- Ne pas modifier les sources dont le parseur n'est pas encore implémenté.

### Tests
- Créer un fichier de test par parseur (ou regrouper logiquement) avec fixtures HTML statiques.
- Chaque test couvre : extraction correcte d'offres, liste vide si HTML vide, pas de crash sur HTML malformé.
- Modèle : `tests/test_aijobs_com_parser.py` (fixtures dans `tests/fixtures/` ou inline).

### Hors scope
- ATS JSON API adapters (EVO-0088).
- Rotation sources (EVO-0089).
- Crawl4AI / Playwright (traité séparément).
- Parseurs nécessitant une authentification ou un compte.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0087 - Parseurs haute priorité et activation des sources pending
BRANCHE AUTORISEE : feature/evo-0087-high-priority-parsers

OBJECTIF : Implémenter des parseurs CSS/BeautifulSoup pour RemoteOK, Remotive, Indeed.fr et Welcome to the Jungle. Enregistrer chaque parseur dans registry.py. Activer les entrées correspondantes dans seed.py (status="active").

INSPECTION OBLIGATOIRE :
- Lire src/app/parsers/registry.py : interface commune et parseurs existants.
- Lire src/app/parsers/aijobs_com_parser.py : pattern de parseur existant.
- Lire src/app/sources/seed.py lines 1-150 : CURATED_SOURCE_DEFINITIONS, champs parser_name et status.
- Lire tests/test_aijobs_com_parser.py : pattern de test avec fixtures HTML statiques.
- Lire src/app/crawlers/run_sources.py : sélection et appel du parseur.

SCOPE BORNE :
1. Implémenter src/app/parsers/remoteok_parser.py : extraction depuis <tr class="job"> RemoteOK. Retourne liste vide si structure absente.
2. Implémenter src/app/parsers/remotive_parser.py : extraction depuis articles Remotive.
3. Implémenter src/app/parsers/indeed_fr_parser.py : extraction depuis job_seen_beacon Indeed. Doit retourner vide proprement si blocage ou structure non trouvée.
4. Implémenter src/app/parsers/wttj_parser.py : extraction depuis articles WTTJ avec data-testid.
5. Vérifier si AI-Jobs.net est compatible avec aijobs_tech ; si oui, ajouter l'alias ; si non, implémenter séparément.
6. Enregistrer les 4-5 nouveaux parseurs dans registry.py.
7. Mettre status="active" pour les entrées seed.py correspondantes.
8. Créer les tests unitaires offline pour chaque parseur (fixtures HTML inline ou dans tests/fixtures/).

HORS SCOPE :
- ATS JSON API adapters (EVO-0088).
- Rotation et sélection des sources (EVO-0089).
- Crawl4AI/Playwright.
- Authentification.

VALIDATION :
- Tous les nouveaux tests de parseurs verts.
- Aucune régression sur les parseurs existants (test_aijobs_com_parser, test_aijobs_tech_parser, test_generic_ats_parser si existant).
- python dev.py validate avant de revendiquer l'item prêt.
- Commit + push obligatoires sur feature/evo-0087-high-priority-parsers.
```

## Acceptance criteria
- [x] Parseur RemoteOK implémenté, testé, enregistré, source seed activée.
- [x] Parseur Remotive implémenté, testé, enregistré, source seed activée.
- [x] Parseur Indeed.fr implémenté, testé, enregistré (retour vide propre si blocage).
- [x] Parseur WTTJ implémenté, testé, enregistré, source seed activée.
- [x] AI-Jobs.net : alias ou parseur dédié, enregistré, source seed activée.
- [x] Tests unitaires offline avec fixtures HTML statiques pour chaque parseur.
- [x] `python dev.py validate` passe.

## Work log

### 2026-05-19 - Implementation slice

- Ajout de parseurs HTML offline pour RemoteOK, Remotive, Indeed France et Welcome to the Jungle.
- Alias `AI-Jobs.net` branché sur le parseur compatible `aijobs_tech`.
- Enregistrement registry par `source_name` et `parser_name` pour les nouveaux parseurs.
- Activation des seeds ciblées : RemoteOK, Remotive, Indeed France, Welcome to the Jungle, AI-Jobs.net.
- Tests offline ajoutés dans `tests/test_high_priority_parsers.py` et couverture seed ajoutée dans `tests/test_source_seed.py`.

## Verification notes

- `.\.venv\Scripts\python.exe -m unittest tests.test_high_priority_parsers tests.test_source_seed tests.test_aijobs_com_parser tests.test_aijobs_tech_parser tests.test_generic_ats_parser tests.test_weworkremotely_parser -v` : OK, 69 tests.
- `.\.venv\Scripts\python.exe dev.py validate` : OK, 2483 tests, 9 skipped, UI bundle build OK, bootstrap smoke OK.
- Implementation commit: `1a9ac14`.
