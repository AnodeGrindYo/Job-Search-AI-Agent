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

## Corrective follow-up - evidence-aware final letter renderer
- Date: 2026-06-19
- Status: DONE
- Commit: 18f4a797
- Reason: tester feedback showed that generated motivation letters still read as near-identical generic templates after skill-pack planning; the final renderer flattened offer/company/candidate evidence into reusable paragraphs.
- Result: DB-backed letter generation now renders offer-specific contribution angles, filters raw platform metadata such as `Be an early applicant`, ranks GitHub repositories by role-relevant technologies before citing project proof, and falls back to evidence-derived skills instead of global profile skills when a job description is sparse.
- Evidence used: job-opening title/description/relevance fields, company fields, `company_intelligence` when present, CV experiences/education/projects, GitHub repository summaries/topics/languages/skills, and combined-v1 requirement/evidence matching.
- Artifact regeneration: 500 Markdown letters regenerated for user 3 under `.tmp/france_travail_rdv_20260618_210908/lettres_personnalisees_evidence_20260619`; report written to `.tmp/france_travail_rdv_20260618_210908/api/23_letters_evidence_personalized_regeneration.json`.
- Regeneration metrics: 500/500 letters written, 490 exact unique letters, 500 with offer reference, 464 with direct match sections, 500 with project/training proof, 499 with GitHub project proof, 0 generation errors, 0 `early applicant`, 0 `Toulouse location`, 0 raw JSON-list markers, 0 old generic phrase occurrences.
- Validation: targeted unittest commands passed on 2026-06-19; full repository validation still to be run before final ready claim.
