# INIT-0145 - Elite cover letter and CV prompt rewrite

## Metadata
- Status: DONE
- Phase: commercial quality / candidature excellence
- Branch: dev
- Commits: 28793c51

## Context
Les prompts actuels generent des lettres generiques qui ne decrochent pas d'entretiens.
Un utilisateur doit pouvoir envoyer 100 candidatures en une fois avec chacune la qualite
d'un expert RH senior qui a passe 1h sur chaque dossier.

## Scope
- Refonte complete des prompts lettre/email/CV avec niveau expert recruteur
- Optimisation ATS : extraction et injection des mots-cles du poste
- Structure STAR pour les realisations (Situation, Tache, Action, Resultat)
- Chiffres et impact mesurable obligatoires
- Hook d'accroche ultra-personnalise par entreprise
- Suppression de tout ce qui sonne "genere par IA"

## Corrective follow-up - skill-pack wiring
- Date: 2026-06-17
- Status: DONE
- Commit: 28793c51
- Reason: tester feedback showed that product CV/letter generation still used legacy generation paths instead of the audited application-materials skill packs.
- Result: product CV generation, DB-backed application letter generation, continuous-worker candidate generation, legacy Markdown export, API artifact export, and CLI export now route through `application_materials` with `combined_v1` and DB-collected evidence.
- Evidence used: `cv_profile` headline, summary, target roles, core skills, experiences, education-extracted skills, certifications, projects, `user_profile` identity/preferences/skills, GitHub skills/repos when present, job-opening title/description/relevance fields, company fields, and `company_intelligence`.
- Legacy prompts: kept importable for compatibility in `app.llm.motivation_writer.generate_cover_letter` and `generate_application_email`, but no longer used by the corrected product paths.
- Validation: `.\.venv\Scripts\python.exe dev.py validate` passed on 2026-06-17 with tracking governance, 3646 unittest tests OK (skipped=9), UI production build OK, and validation smoke check completed.
