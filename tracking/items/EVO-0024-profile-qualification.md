# EVO-0024 — Profil utilisateur + qualification automatique

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md

## Scope
- Table DB `user_profile` : géographie (zones on-site TC, remote mondial), compétences, salaire cible, préférences process, blacklist, portfolio
- Module `src/app/qualification/profile.py` : CRUD profil
- Module `src/app/qualification/qualifier.py` : orchestrateur qualification
- Filtres : `geo_filter.py`, `salary_filter.py`, `skill_matcher.py`, `blacklist.py`
- Étape pipeline `qualification` entre `crawl_openings` et `evidence_harvest`
- API : `GET/PUT /api/v1/profile`, `GET /api/v1/qualification/*`
- Tests unitaires pour chaque filtre et l'orchestrateur

## Acceptance criteria
- [ ] Profil stocké en DB, CRUD opérationnel
- [ ] Qualification filtre automatiquement les offres vs profil
- [ ] Géographie TC Toulouse + remote mondial supportés
- [ ] Blacklist entreprise/secteur/mots-clés fonctionnelle
- [ ] Étape intégrée dans l'autopilot comme step pipeline
- [ ] Tests unitaires passent
- [ ] `python dev.py validate` vert

## Work log

## Verification notes
