# INIT-0144 - LLM-powered interview simulation and coaching

## Metadata

- Status: PLANNED
- Phase: commercial beta readiness / interview preparation quality
- Branch: dev
- Depends on: INIT-0126, INIT-0128, INIT-0124
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `src/app/interview_simulation.py`
  - `src/app/llm/motivation_writer.py`

## Context

`src/app/interview_simulation.py` génère actuellement les questions d'entretien de manière déterministe à partir d'une extraction de mots-clés du CV — sans aucun appel LLM. Le fichier le documente explicitement : *"deliberately avoids live model calls"*.

Ce choix était raisonnable en phase alpha pour stabiliser le schéma et les routes. Il devient un bloquant commercial : la promesse centrale du produit est que l'agent IA **prépare réellement les utilisateurs aux entretiens**, pas qu'il affiche une liste de mots-clés reformulés en questions génériques.

Pour être commercialisable, la simulation doit être conduite par le même LLM local (Ollama) que celui qui génère les lettres et emails, avec un contexte riche : entreprise ciblée, poste, profil candidat, intelligence collectée, style d'entretien.

## Scope

### 1. Questions LLM contextualisées

Remplacer la génération déterministe de questions par un appel LLM qui reçoit :
- le profil candidat (`TargetProfile` + CV profile)
- le contexte entreprise + intelligence collectée (`company_intelligence`)
- le titre et description du poste
- le type d'entretien sélectionné (RH, technique, cas pratique, culture fit)
- le nombre de questions souhaité

Le LLM génère un mix calibré : questions comportementales (STAR), questions techniques ciblées sur les signaux du poste, questions sur la motivation/culture, et 1-2 questions pièges fréquentes pour ce type de rôle.

### 2. Feedback qualitatif réel sur les réponses

Remplacer le score numérique arbitraire actuel par un feedback LLM sur chaque réponse :
- ce qui est fort dans la réponse
- ce qui manque ou pourrait être amélioré
- suggestion de reformulation si la réponse est faible
- score de clarté, pertinence et impact (1-5)

### 3. Bilan de session LLM

En fin de simulation, générer un bilan structuré :
- points forts globaux du candidat pour CE poste
- points de vigilance pour l'entretien réel
- questions où le candidat a le mieux performé / le moins bien performé
- recommandations de préparation ciblées

### 4. Préparation salariale LLM

Générer un brief de négociation salariale contextuel :
- fourchette estimée pour ce poste/secteur/localisation à partir des signaux de l'offre
- arguments candidat à mettre en avant
- contre-arguments fréquents de l'employeur et réponses suggérées

### 5. Brief entreprise enrichi pour l'entretien

À partir de `company_intelligence`, générer un brief pré-entretien :
- 3-5 points clés à connaître sur l'entreprise
- signaux IA/tech à mentionner pour montrer l'intérêt
- questions pertinentes à poser à l'intervieweur (signalent la préparation)
- angle de positionnement recommandé pour CE candidat dans CETTE entreprise

### 6. Mode dégradé sans LLM

Conserver le mode déterministe actuel comme fallback explicite si le LLM n'est pas disponible, avec un message clair indiquant que la simulation est en mode basique.

## Architecture

- Créer `src/app/llm/interview_coach.py` sur le modèle de `motivation_writer.py` : prompts FR/EN, détection de langue, appel Ollama, parsing de la réponse structurée.
- Modifier `src/app/interview_simulation.py` pour appeler `interview_coach.py` si LLM disponible, sinon fallback déterministe.
- Les routes API existantes (`POST /interview/simulate`, `POST /interview/simulate/respond`, `POST /interview/simulate/feedback`) ne changent pas de signature — seul le contenu des réponses s'enrichit.
- Stocker le `generation_mode` (`llm` ou `deterministic`) dans `InterviewSessionRecord` pour traçabilité.

## Out of scope

- Pas de LLM externe (cloud) — Ollama local uniquement dans ce premier item.
- Pas de voix/audio — texte uniquement.
- Pas de scoring RH multi-critères complexe — feedback clair et actionnable prime sur la précision métrique.
- Pas de modification du schéma DB dans ce pass — les colonnes JSON existantes absorbent les nouveaux champs.

## Acceptance criteria

- [ ] Une simulation démarrée avec LLM disponible produit des questions spécifiques au poste et à l'entreprise (pas des questions génériques).
- [ ] Chaque réponse du candidat reçoit un feedback qualitatif LLM (points forts, manques, suggestion).
- [ ] Le bilan de session identifie les 2-3 axes de préparation prioritaires pour CE candidat sur CE poste.
- [ ] Le brief salarial contient une fourchette et des arguments contextualisés.
- [ ] Le brief entreprise liste 3-5 points actionnables pour l'entretien réel.
- [ ] Si Ollama est indisponible, le mode déterministe s'active avec un flag visible dans la réponse (`generation_mode: "deterministic"`).
- [ ] Les routes API existantes fonctionnent sans changement de signature.
- [ ] Les tests unitaires couvrent le fallback déterministe sans appel LLM (mock).
- [ ] `python dev.py validate` reste vert.

## Validation

```powershell
# Tests ciblés (pas de CI — lancer localement)
.\.venv\Scripts\python.exe -m unittest tests.test_interview_simulation -v

# Validation repo complète
.\.venv\Scripts\python.exe dev.py validate
```

> Note CI : GitHub Actions hors quota jusqu'au lendemain. Valider localement uniquement.

## Prompt executable

```markdown
ITEM: INIT-0144-A - créer src/app/llm/interview_coach.py
BRANCH: dev

Créer `src/app/llm/interview_coach.py` sur le modèle de `src/app/llm/motivation_writer.py`.

Le module doit exposer :

1. `generate_interview_questions(candidate_context, company_context, opening_context, interview_type, n_questions, lang, model, base_url)` → list[dict] avec `question_text`, `question_type` (behavioral/technical/culture/trap), `hint`
2. `generate_response_feedback(question, answer, candidate_context, lang, model, base_url)` → dict avec `strengths`, `gaps`, `suggestion`, `score` (1-5)
3. `generate_session_debrief(questions_and_answers, candidate_context, opening_context, lang, model, base_url)` → dict avec `strengths`, `watch_points`, `top_questions`, `preparation_tips`
4. `generate_salary_brief(candidate_context, opening_context, company_context, lang, model, base_url)` → dict avec `range_estimate`, `candidate_arguments`, `employer_counterarguments`
5. `generate_company_brief(company_context, candidate_context, lang, model, base_url)` → dict avec `key_facts`, `tech_signals`, `questions_to_ask`, `positioning_angle`

Prompts bilingues FR/EN comme dans motivation_writer.py. Détection de langue par detect_language() réutilisée.
Parser les réponses LLM en JSON avec fallback sur texte brut si le LLM ne respecte pas le format.
Ajouter des tests unittest dans tests/test_interview_coach.py avec mock Ollama.
Ne pas modifier interview_simulation.py dans ce pass.
```

```markdown
ITEM: INIT-0144-B - brancher interview_coach.py dans interview_simulation.py
BRANCH: dev

Modifier `src/app/interview_simulation.py` pour appeler `interview_coach.py` quand Ollama est disponible.

- Ajouter `generation_mode: "llm" | "deterministic"` dans la réponse de `create_session` et `finish_session`.
- Si l'appel LLM échoue ou si Ollama est indisponible, basculer silencieusement sur le mode déterministe existant.
- Enrichir `summary_feedback_json` avec le bilan LLM de session (INIT-0144-A `generate_session_debrief`).
- Enrichir le retour de `POST /interview/simulate/respond` avec le feedback LLM par réponse.
- Ajouter `GET /interview/{interview_id}/salary-prep` et `GET /interview/{interview_id}/company-brief` s'ils ne sont pas encore câblés sur des données LLM réelles.
- Mettre à jour les tests unittest existants pour couvrir les deux modes (LLM mocké + déterministe).
- `python dev.py validate` doit rester vert.
```
