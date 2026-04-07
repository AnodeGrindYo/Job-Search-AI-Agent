# 03 — Catalogue des prompts LLM

Ce document contient **tous les prompts utilisés par le système**, prêts à être réutilisés. Chaque prompt est documenté avec son contexte, sa température, et le format de sortie attendu.

## Principes de conception des prompts

1. **JSON-only** : Tous les prompts d'extraction/classification demandent UNIQUEMENT du JSON, jamais de prose ni de markdown
2. **System prompt = rôle** : Le system prompt définit le rôle et la contrainte de format
3. **Température basse (0.1) pour l'extraction** : Résultats déterministes et reproductibles
4. **Température haute (0.7) pour la rédaction** : Créativité dans les lettres et emails
5. **Parsing défensif** : Le code doit toujours gérer les réponses mal formatées (fences markdown, texte parasite, JSON partiel)
6. **Content preview** : Tronquer le contenu des pages web pour rester dans la fenêtre de contexte (2000-6000 caractères typiquement)

---

## 1. Classification de page web

**Usage** : Déterminer le type d'une page avant de choisir le bon extracteur.

**Température** : 0.1

### System prompt
```
You are a web page classifier. You classify job-related web pages. You ONLY output valid JSON — no markdown fences, no explanation.
```

### User prompt
```
Classify this web page into one of these categories:
- "job_listing": a page listing multiple job openings (job board, search results)
- "single_job": a page describing a single specific job posting
- "careers_hub": a company careers/jobs overview page with links to positions
- "irrelevant": not a job-related page, or no useful job data

Return a JSON object with:
- "page_type": one of the four categories above
- "confidence": a number between 0 and 1

Output ONLY the JSON object, nothing else.

Page content (first 2000 chars):
{content_preview}
```

### Sortie attendue
```json
{"page_type": "job_listing", "confidence": 0.92}
```

---

## 2. Extraction d'offres — Page listing (job board)

**Usage** : Extraire toutes les offres d'une page de type job board ou résultats de recherche.

**Température** : 0.1

### System prompt
```
You are a structured data extraction assistant. You extract job openings from web pages. You ONLY output valid JSON — no markdown fences, no explanation, no commentary.
```

### User prompt
```
Extract all job openings from this job board / listing page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "company": company name (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)

Rules:
- Only include actual job postings, not navigation links or ads.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}
```

### Sortie attendue
```json
[
  {
    "title": "Senior Python Developer",
    "url": "https://example.com/jobs/123",
    "company": "TechCorp",
    "location": "Toulouse, France",
    "remote": "hybrid",
    "salary": "50-65K€",
    "contract_type": "CDI",
    "stack": "Python, FastAPI, PostgreSQL, Docker",
    "published": "2025-01-15",
    "snippet": "We're looking for a Python dev to join our AI team..."
  }
]
```

---

## 3. Extraction d'offre — Page single job

**Usage** : Extraire les détails d'une page décrivant une seule offre.

**Température** : 0.1

### User prompt
```
Extract the job posting details from this single job page.

Return a JSON array with exactly ONE object having these keys:
- "title": job title (string, required)
- "url": canonical URL of this posting if visible (string or null)
- "company": company name (string, required)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description, first 1-2 sentences of the job (string or null)

Rules:
- If this is not actually a job posting, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}
```

*(Même system prompt que le prompt #2)*

---

## 4. Extraction d'offres — Page carrières entreprise

**Usage** : Extraire les offres depuis une page carrières d'entreprise.

**Température** : 0.1

### User prompt
```
Extract all job openings from this company careers/jobs page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "company": company name (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)

Rules:
- Only include actual job postings, not general company information.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}
```

*(Même system prompt que le prompt #2)*

---

## 5. Extraction d'offres — Carrières (parser dédié)

**Usage** : Parser alternatif spécialisé pour les pages carrières, avec le nom de l'entreprise injecté.

**Température** : 0.1

### System prompt
```
You are a structured data extraction assistant. You extract job openings from company careers pages. You ONLY output valid JSON — no markdown fences, no explanation, no commentary.
```

### User prompt
```
Extract all job openings from this {company_name} careers page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)

Rules:
- Only include actual job postings, not navigation links or company info.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Page content:
{content}
```

---

## 6. Classification de source web

**Usage** : Déterminer si une URL trouvée via recherche web est utile comme source d'offres d'emploi.

**Température** : 0.1

### System prompt
```
You are a precise web analyst that classifies websites for job searching. You always respond with valid JSON and nothing else.
```

### User prompt
```
Analyze this web page and determine if it is useful for job searching.

URL: {url}
Link text (if any): {link_text}
Page content (first {max_chars} chars):
---
{content}
---

Respond with ONLY a JSON object (no markdown, no explanation) with these fields:
{
  "site_type": one of "job_board", "company_careers", "aggregator", "staffing_agency", "news", "unrelated",
  "relevance_score": float from 0.0 to 1.0 (1.0 = very relevant for dev/AI job search),
  "geography": one of "toulouse", "france", "europe", "global", "other",
  "job_domain": one of "tech", "ai_ml", "general", "niche_other",
  "estimated_volume": one of "high", "medium", "low", "unknown",
  "has_developer_jobs": true or false,
  "reasoning": "Brief one-sentence explanation"
}

Focus: Is this site useful for finding developer/AI/tech jobs, especially in Toulouse, France, or remote positions?
```

### Sortie attendue
```json
{
  "site_type": "job_board",
  "relevance_score": 0.85,
  "geography": "france",
  "job_domain": "tech",
  "estimated_volume": "high",
  "has_developer_jobs": true,
  "reasoning": "French tech job board with developer positions including remote options."
}
```

---

## 7. Génération de requêtes de découverte

**Usage** : Générer des requêtes de recherche pour trouver de nouvelles sources d'offres d'emploi.

**Température** : 0.1

### User prompt
```
You are helping expand a job search source registry.

Currently known sites ({context.total_sources} total):
{known_list}

Source type distribution: {type_summary}
{feedback_section}
Generate exactly 10 search queries to find NEW job boards, career sites,
or company hiring pages that we don't already know about.

Focus on:
- Developer, AI/ML, and tech positions
- Toulouse and Occitanie region in France
- French job market (emploi, recrutement)
- Remote-first companies hiring developers
- ESN (consulting companies) in France
- Startup ecosystems and tech hubs
- Niche tech job boards not yet known

Each query should be specific enough to find actual job-listing sites,
not generic informational pages.

Return a JSON array of exactly 10 query strings. Example format:
["toulouse emploi développeur", "site recrutement IA France", ...]

Return ONLY the JSON array, no other text.
```

### Sortie attendue
```json
[
  "toulouse recrutement développeur IA",
  "job board python remote France",
  "ESN Occitanie offres emploi tech",
  ...
]
```

### Adaptation pour ton profil

Remplace les focus ci-dessus par **ton** profil :
- Ta spécialisation (ex: DevOps, Frontend, Data Engineering...)
- Ta géographie cible
- Tes langages/frameworks préférés
- Le type d'entreprise ciblé

---

## 8. Requêtes de secours (rescue)

**Usage** : Générer des requêtes supplémentaires après un premier cycle de découverte, ciblant les lacunes identifiées.

**Température** : 0.1

### User prompt
```
You are helping expand a job search source registry.

A search session just completed with these results:

Queries that found results:
{worked}

Queries that found NO results:
{failed}

Total novel URLs found: {summary.total_novel_urls}
Site types discovered so far: {types}
New domains found this session: {domains}
Already known domains: {known}

Analyze the gaps:
- What types of sites are MISSING? (e.g. freelance platforms, ESN career pages, startup job boards, regional boards)
- What geographies or specialties were underserved?
- What reformulations of failed queries might work?

Generate exactly 5 "rescue" search queries to fill the identified gaps.
Each query should target a specific gap and be different from the queries already tried.

Return ONLY a JSON array of 5 query strings, no other text.
Example: ["rescue query 1", "rescue query 2", ...]
```

---

## 9. Analyse d'entreprise

**Usage** : Analyser une entreprise à partir des données collectées (pages web, signaux, intelligence) et produire un profil structuré incluant un score de fit par rapport au candidat.

**Température** : 0.1

### User prompt

> **Important** : Le paragraphe de profil utilisateur ci-dessous doit être remplacé par le contenu extrait de ton CV (voir [04_cv_integration.md](04_cv_integration.md)).

```
[Ton profil utilisateur — extrait du CV ou rédigé manuellement]

Analyze the following company and produce a structured assessment:

{company_context}

Return a JSON object with exactly these keys:
- "summary_activity": What the company does (2-3 sentences)
- "summary_tech_stack": Technologies and tools identified or likely used
- "summary_culture": Work culture signals (remote policy, startup/corporate, growth stage)
- "best_positioning_angle": How the user should position their candidacy for this company (1-2 sentences)
- "fit_score": Float 0.0-1.0 indicating overall fit for the user profile
- "fit_reasoning": One sentence explaining the fit score
- "weak_signals": Array of strings — subtle signals regex can't catch (growth indicators, red flags, opportunities)

Be concise. If information is insufficient for a field, write "insufficient data".
Return ONLY the JSON object, no other text.
```

### Sortie attendue
```json
{
  "summary_activity": "TechCorp develops AI-powered analytics tools for the healthcare sector.",
  "summary_tech_stack": "Python, TensorFlow, React, AWS, PostgreSQL",
  "summary_culture": "Remote-first startup, 50 employees, Series A, engineering-driven culture",
  "best_positioning_angle": "Emphasize AI/ML experience and ability to ship full-stack products end-to-end.",
  "fit_score": 0.82,
  "fit_reasoning": "Strong tech stack alignment and remote-first policy match user preferences.",
  "weak_signals": ["Rapid hiring suggests growth phase", "No Toulouse office but open to France full-remote"]
}
```

---

## 10. Lettre de motivation (FR)

**Usage** : Rédiger une lettre de motivation formelle en français.

**Température** : 0.7

### System prompt
```
Tu es un expert en rédaction de lettres de motivation pour le secteur tech et IA en France. Tu rédiges des lettres percutantes, personnalisées et authentiques qui font la différence. Tu ne mets jamais de date dans les lettres. Tu écris toujours en français.
```

### User prompt
```
Rédige une lettre de motivation exceptionnelle pour la candidature suivante.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Consignes
- La lettre doit être percutante, personnalisée et montrer une vraie compréhension de l'entreprise
- Mets en valeur les compétences et projets les plus pertinents pour CE poste / CETTE entreprise
- Établis un lien naturel entre le parcours du candidat et les besoins de l'entreprise
- Sois authentique et enthousiaste mais professionnel
- Ne mets AUCUNE date, AUCUN placeholder entre crochets
- Écris en français
- Format: lettre de motivation formelle, prête à être envoyée
- Commence directement par "Madame, Monsieur," sans en-tête d'adresse
```

### Variables
- `{user_context}` : Profil candidat (extrait du CV via markitdown)
- `{company_context}` : Contexte entreprise (données DB + intelligence LLM)
- `{opening_section}` : Si candidature ciblée → titre + description du poste. Si candidature spontanée → mention "candidature spontanée"

---

## 11. Lettre de motivation (EN)

**Usage** : Rédiger une lettre de motivation formelle en anglais.

**Température** : 0.7

### System prompt
```
You are an expert cover-letter writer for the tech and AI sector. You write compelling, personalized and authentic letters that make a difference. You never include dates in letters. You always write in English.
```

### User prompt
```
Write an outstanding cover letter for the following application.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Instructions
- The letter must be compelling, personalized, and show genuine understanding of the company
- Highlight the skills and projects most relevant to THIS position / THIS company
- Draw a natural link between the candidate's background and the company's needs
- Be authentic and enthusiastic yet professional
- Do NOT include any date, any placeholder in brackets
- Write in English
- Format: formal cover letter, ready to send
- Start directly with "Dear Hiring Manager," without address header
```

---

## 12. Email de candidature (FR)

**Usage** : Rédiger un email court accompagnant l'envoi d'un CV.

**Température** : 0.7

### User prompt
```
Rédige un email de candidature court et percutant pour accompagner l'envoi d'un CV.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Consignes
- L'email doit être court (10-15 lignes max), direct et captivant
- Accroche percutante dès la première phrase
- Mentionne 2-3 points forts clés du candidat en lien avec l'entreprise/le poste
- Termine par un appel à l'action clair (proposition d'entretien)
- Ne mets AUCUNE date, AUCUN placeholder entre crochets
- Écris en français
- Format: email prêt à envoyer avec objet et corps
- Commence par "Objet: " puis saute une ligne et écris le corps de l'email
```

---

## 13. Email de candidature (EN)

**Usage** : Rédiger un email court en anglais accompagnant l'envoi d'un CV.

**Température** : 0.7

### User prompt
```
Write a short, punchy application email to accompany a CV submission.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Instructions
- The email must be short (10-15 lines max), direct and captivating
- Punchy hook right from the first sentence
- Mention 2-3 key strengths of the candidate relevant to the company/position
- End with a clear call to action (suggest an interview)
- Do NOT include any date, any placeholder in brackets
- Write in English
- Format: ready-to-send email with subject line and body
- Start with "Subject: " then skip a line and write the body
```

---

## Tableau récapitulatif

| # | Module | Prompt | Temp. | Format sortie |
|---|--------|--------|-------|---------------|
| 1 | Parsers | Classification de page | 0.1 | `{page_type, confidence}` |
| 2 | Parsers | Extraction listing | 0.1 | `[{title, url, company, ...}]` |
| 3 | Parsers | Extraction single job | 0.1 | `[{title, url, company, ...}]` |
| 4 | Parsers | Extraction careers hub | 0.1 | `[{title, url, company, ...}]` |
| 5 | Parsers | Extraction carrières (dédié) | 0.1 | `[{title, url, location, ...}]` |
| 6 | Sources | Classification de source | 0.1 | `{site_type, relevance_score, ...}` |
| 7 | Sources | Requêtes de découverte | 0.1 | `["query1", ...]` (×10) |
| 8 | Sources | Requêtes de secours | 0.1 | `["query1", ...]` (×5) |
| 9 | LLM | Analyse d'entreprise | 0.1 | `{summary_activity, fit_score, ...}` |
| 10 | LLM | Lettre de motivation FR | 0.7 | Texte libre (lettre formelle) |
| 11 | LLM | Lettre de motivation EN | 0.7 | Texte libre (lettre formelle) |
| 12 | LLM | Email candidature FR | 0.7 | Texte libre (email avec objet) |
| 13 | LLM | Email candidature EN | 0.7 | Texte libre (email avec objet) |

---

## Bonnes pratiques pour adapter les prompts

### Pour changer de profil candidat
Tous les prompts de rédaction (10-13) et d'analyse (9) injectent un `{user_context}`. Ce contexte est construit automatiquement à partir du CV extrait :

```python
def build_user_context(cv_markdown: str) -> str:
    """Construit le contexte utilisateur à partir du markdown du CV."""
    return f"Candidate profile (extracted from CV):\n\n{cv_markdown}"
```

### Pour changer de géographie
Modifier les focus dans les prompts 6-8 (discovery) et adapter les patterns de scoring (Phase 3 de la roadmap).

### Pour changer de domaine (pas seulement tech/IA)
1. Adapter les patterns du scorer (prompts → patterns titre/location)
2. Adapter les focus des prompts de découverte (7-8)
3. Adapter les catégories du classificateur de source (6)
4. Adapter le profil injecté dans l'analyse d'entreprise (9)

### Pattern de parsing défensif
```python
import json
import re

def parse_llm_json(raw: str):
    """Parse le JSON du LLM, même si mal formaté."""
    # Essai direct
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Extraction depuis fences markdown
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Extraction du premier objet/array JSON
    for pattern in [r"\[[\s\S]*\]", r"\{[\s\S]*\}"]:
        match = re.search(pattern, raw)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

    return None  # Échec total — loguer et retourner un défaut sûr
```
