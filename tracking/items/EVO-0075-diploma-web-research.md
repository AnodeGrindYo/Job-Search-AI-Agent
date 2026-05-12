# EVO-0075 — Recherche web étendue sur diplômes et formations (Crawl4AI)

## Metadata
- Status: PLANNED
- Phase: 13
- Branch: feature/evo-0075-diploma-web-research
- Depends on: INIT-0098 (user_profile), EVO-0074 (pour avoir les diplômes/formations déclarés via dialogue)
- Related docs: aucun — item autonome

## Contexte

Quand un utilisateur déclare "Licence Informatique — Université Paul Sabatier" ou "BTS SIO — Lycée Bellevue", il est souvent possible de retrouver le programme officiel en ligne. Ce programme contient la liste exacte des matières, langages, outils, et compétences enseignées.

Extraire ces informations permet d'enrichir le profil de compétences avec des données objectives et vérifiables, au lieu de dépendre uniquement de ce que l'utilisateur se souvient d'avoir appris.

Crawl4AI est le crawler principal du projet — c'est l'outil naturel pour ce cas.

## Scope

### Module de recherche
- Créer `src/app/profile/diploma_researcher.py` :
  - `search_diploma_program(diploma_name: str, school: str, year: int | None, llm_fn: Callable) -> list[SearchResult]` — construit des requêtes de recherche pertinentes et crawle les résultats
  - `extract_skills_from_program(page_content: str, llm_fn: Callable) -> list[str]` — extrait les compétences/matières depuis le contenu de la page programme
  - `research_all_diplomas(connection, llm_fn: Callable) -> ResearchReport` — orchestre la recherche pour tous les diplômes/formations du profil
- `SearchResult` : dataclass avec `url: str`, `title: str`, `skills_found: list[str]`, `confidence: float`, `source_text: str`
- `ResearchReport` : dataclass avec `diplomas_processed: int`, `skills_added: int`, `sources: list[SearchResult]`, `warnings: list[str]`

### Stratégie de recherche (Crawl4AI)
- Requêtes construites : `"{diploma_name} {school} programme matières"`, `"{diploma_name} syllabus compétences"`, `site:gouvernement.fr OR site:onisep.fr "{diploma_name}"`
- Priorité aux sources officielles : onisep.fr, gouvernement.fr, universités .fr, .edu
- Profondeur : 1 niveau (page programme direct, pas de navigation récursive)
- Timeout par requête : 15s
- Max pages crawlées par diplôme : 3
- Dégradation gracieuse si aucune page trouvée : warning, pas de crash

### Extraction LLM
- Prompt dédié : "Voici le contenu d'une page décrivant le programme de formation [X]. Liste uniquement les compétences techniques et les matières enseignées, une par ligne."
- Sortie normalisée : liste de strings courtes (ex: "Python", "Algorithmique", "Gestion de projet Agile")
- Pas d'hallucination : si le contenu est insuffisant, retourner liste vide + warning

### Persistance
- Skills trouvées → upsert dans `user_skills` avec `source = "diploma_research"` et `evidence_url TEXT`
- Journal de recherche → table `diploma_research_log` (id, diploma_name TEXT, school TEXT, searched_at TEXT, urls_crawled TEXT JSON, skills_extracted TEXT JSON, status TEXT)

### CLI
- Commande `fastjobcrawler profile research-diplomas` :
  - Affiche les diplômes trouvés dans le profil
  - Lance la recherche pour chacun
  - Affiche un rapport de ce qui a été trouvé et persisté

### Protection vie privée
- Aucune donnée personnelle nominative envoyée aux requêtes web (uniquement nom de diplôme + école)
- Les tokens/clés GitHub ou SMTP ne sont jamais inclus dans les requêtes web

## Acceptance criteria
- [ ] `diploma_researcher.py` implémenté avec les 3 fonctions principales
- [ ] `diploma_research_log` table créée via migration
- [ ] `user_skills` : colonne `source TEXT` et `evidence_url TEXT` ajoutées si absentes
- [ ] Tests unitaires : construction requête, extraction skills (mock LLM), recherche complète (mock Crawl4AI + mock LLM + DB in-memory)
- [ ] CLI `fastjobcrawler profile research-diplomas` fonctionnelle
- [ ] Dégradation gracieuse si crawl échoue (timeout, 404, etc.)
- [ ] Aucune donnée personnelle nominative dans les requêtes web
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
