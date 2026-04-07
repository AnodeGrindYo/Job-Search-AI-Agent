# EVO-0028 — Page UI Profil de prospection

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/03_ui_specification.md

## Scope
- Page React `ui/src/pages/Profile.tsx`
- Sections : géographie, compétences, salaire, préférences process, portfolio, blacklist
- Formulaires éditables avec validation
- Carte Leaflet pour zones géographiques
- Intégration API `GET/PUT /api/v1/profile`
- Tests unitaires composants

## Acceptance criteria
- [ ] Page profil accessible depuis la navigation
- [ ] Toutes les sections du profil éditables
- [ ] Sauvegarde via API `PUT /api/v1/profile`
- [ ] Validation des champs (salaire numérique, etc.)
- [ ] `python dev.py validate` vert

## Work log

## Verification notes
