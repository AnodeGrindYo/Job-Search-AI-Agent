# EVO-0025 — Génération de candidatures sur mesure

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md

## Scope
- Module `src/app/applier/letter_engine.py` : génération LLM de lettre de motivation personnalisée (profil + offre + intelligence entreprise)
- Module `src/app/applier/portfolio.py` : injection automatique du projet FastJobCrawler comme preuve de compétence
- Prompt engineering : le LLM génère une candidature adaptée au contexte (langue, ton, contenu technique)
- Étape pipeline `candidate_generation` (remplace l'ancien `motivation_letters`)
- Tests unitaires avec mock LLM

## Acceptance criteria
- [ ] Lettre générée automatiquement pour chaque offre qualifiée
- [ ] Le projet FastJobCrawler est intégré comme preuve de compétence quand pertinent
- [ ] La lettre est adaptée à la langue de l'offre
- [ ] Tests unitaires passent avec mock LLM
- [ ] `python dev.py validate` vert

## Prerequis a traiter avant de commencer ce travail (audit 2026-05-02)

- **INIT-0098 schema identite (BLOQUANT)** : la table `user_profile` ne contient pas de champs d'identite (first_name, last_name, email, phone, address). Ces donnees sont dans `user_data/` JSON hors DB. Le module `src/app/applier/letter_engine.py` (cible de cet item) aura besoin de ces champs pour personnaliser les lettres et les envoyer via EVO-0026. Prerequis strict avant toute implementation de EVO-0025. Voir tracking/items/INIT-0098-user-profile-identity-schema-migration.md.
- **INIT-0067 corps lettre (BLOQUANT)** : la table `applications` ne stocke pas de corps complet de lettre editable (confirme audit 2026-05-02 : `cover_letter_body_not_persisted` dans `src/app/form_filler/mapper.py`). EVO-0025 remplace l'etape `motivation_letters` : le resultat genere doit etre persiste en DB pour etre accessible a EVO-0026 (envoi). Prerequis strict.

## Note de contexte

- **src/app/applier/ absent** : ce module n'existe pas encore dans le code. C'est precisement le perimetre de cet item (EVO-0025) qui le cree from scratch. Il ne s'agit pas d'un prerequis externe a resoudre avant de commencer : c'est le travail lui-meme.

## Work log

## Verification notes

## Follow-up notes
- Before claiming persisted editable cover-letter content, treat the `INIT-0067` gap for full letter-body persistence
