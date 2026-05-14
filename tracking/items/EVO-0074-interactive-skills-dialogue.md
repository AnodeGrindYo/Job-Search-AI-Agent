# EVO-0074 — Extraction compétences par dialogue interactif (LLM)

## Metadata
- Status: DONE
- Phase: 13
- Branch: feature/evo-0074-interactive-skills-dialogue
- Depends on: INIT-0098 (user_profile schema), optionnellement EVO-0073 (profil partiellement rempli = meilleur contexte)
- Related docs: aucun — item autonome

## Contexte

Le questionnaire statique actuel couvre les informations de base du profil. Mais pour extraire finement les compétences techniques et comportementales, il faut un dialogue adaptatif : le système identifie les lacunes du profil actuel, pose des questions ciblées, reformule si nécessaire, et persiste ce qu'il apprend.

L'objectif est d'alimenter un profil de compétences riche qui sera utilisé pour :
1. générer des CV optimisés par offre (EVO-0025 et chaîne lettre)
2. scorer les offres (EVO-0070 : skill overlap)
3. alimenter les prompts LLM de lettre de motivation

## Scope

### Module dialogue
- Créer `src/app/profile/skills_dialogue.py` :
  - `analyse_profile_gaps(connection) -> list[str]` — identifie les domaines peu renseignés (compétences techniques, soft skills, secteurs, outils) à partir du profil existant
  - `generate_question(gap: str, context: dict, llm_fn: Callable) -> str` — génère une question naturelle ciblée via LLM
  - `parse_answer(question: str, answer: str, llm_fn: Callable) -> dict` — extrait des faits structurés de la réponse (compétences, années d'expérience, contexte)
  - `run_skills_session(connection, llm_fn: Callable, max_questions: int = 10) -> SessionResult` — boucle dialogue complète
- `SessionResult` : dataclass avec `skills_added: list[str]`, `fields_updated: list[str]`, `questions_asked: int`

### Comportement attendu
- Le système commence par analyser ce qui manque dans le profil actuel
- Il pose une question à la fois (jamais de liste de questions d'un coup)
- Il reformule si la réponse est ambiguë (max 1 reformulation par question)
- Il persiste les faits extraits en temps réel (pas en batch à la fin)
- L'utilisateur peut taper "stop" ou "skip" pour interrompre ou sauter une question
- Nombre de questions configurable, défaut = 10

### Domaines couverts par les questions
- Langages de programmation et frameworks
- Outils DevOps / Cloud
- Soft skills et méthodes de travail
- Secteurs et domaines métier
- Diplômes et formations non encore renseignés
- Langues

### Persistance
- Compétences extraites → table `user_skills` (à créer si absente, sinon upsert)
- Faits bruts → journal `profile_dialogue_log` (id, asked_at TEXT, question TEXT, raw_answer TEXT, facts_extracted TEXT JSON) pour auditabilité et reprise

### CLI
- Commande `fastjobcrawler profile enrich-skills` :
  - Lance la session dialogue en mode interactif terminal
  - Affiche un résumé en fin de session

### API (optionnel dans cet item)
- `POST /api/v1/profile/skills-session` pour lancer/reprendre une session
- Peut être différé

## Acceptance criteria
- [x] `skills_dialogue.py` implémenté avec les 4 fonctions principales
- [x] `profile_dialogue_log` table créée via migration
- [x] `user_skills` table créée si absente
- [x] Tests unitaires : analyse des gaps, génération question (mock LLM), parsing réponse (mock LLM), session complète (mock LLM + DB in-memory)
- [x] CLI `fastjobcrawler profile enrich-skills` fonctionnelle
- [x] Interruption propre sur "stop" / "skip"
- [x] `python dev.py validate` passe

## Work log
- Implemented `src/app/profile/skills_dialogue.py` with `analyse_profile_gaps`, `generate_question`, `parse_answer`, `run_skills_session`, `SessionResult`
- Created `src/app/cli/profile_enrich.py` with `handle_profile_enrich_skills`
- Registered `enrich-skills` subcommand in `src/app/cli/main.py`
- Added `user_skills` + `profile_dialogue_log` tables to `schema.sql`; SCHEMA_VERSION bumped 21→22
- Updated `REQUIRED_TABLE_COLUMNS` in `bootstrap.py`
- Created `tests/test_skills_dialogue.py` with comprehensive unittest coverage
- Updated `tests/test_workflow_run_ledger.py` for schema version 22
- `python dev.py validate` passes: 2305 tests OK (skipped=2), frontend build OK
- Commit: 2ef98dc — pushed to `feature/evo-0074-interactive-skills-dialogue`
