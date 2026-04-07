# EVO-0003 - API Companies (read)

## Metadata
- Status: IN REVIEW
- Phase: 1
- Branch: feature/evo-0003-api-companies-read
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/companies` - liste paginee (search, min_score, has_intelligence, sort, order, limit, offset)
- `GET /api/v1/companies/:id` - detail entreprise
- `GET /api/v1/companies/:id/intelligence` - fiche intelligence LLM
- `GET /api/v1/companies/:id/openings` - offres de l'entreprise
- `GET /api/v1/companies/:id/applications` - candidatures
- Ajouter une dependance DB serveur reutilisable
- Route file : `src/app/server/routes/companies.py`
- Tests : `tests/test_server_companies.py` avec DB temporaire

## Acceptance criteria
- [x] 5 endpoints fonctionnels
- [x] Pagination correcte (limit/offset/total dans reponse)
- [x] Filtres search et min_score fonctionnels
- [x] Tests passent
- [x] `python dev.py validate` vert
- [ ] Commit et pousse

## Prompt slices
- A: ajouter la dependance DB serveur et le routeur `companies` en lecture seule
- B: implementer les filtres, la pagination et les routes enfants `intelligence`, `openings`, `applications`
- C: ajouter `tests/test_server_companies.py`, rerun les tests cibles puis `dev.py validate`, mettre a jour le tracking, commit et push

## Work log
### Session 2026-04-08
- Ajout de `get_db()` dans `app.server.dependencies` pour ouvrir/fermer une connexion SQLite par requete
- Creation de `app.server.routes.companies` avec 5 endpoints lecture seule
- Ajout des filtres `search`, `min_score`, `has_intelligence`, `sort`, `order`, `limit`, `offset`
- Ajout de reponses d'erreur JSON inspectables pour les cas `COMPANY_NOT_FOUND`, `COMPANY_INTELLIGENCE_NOT_FOUND`, `INVALID_SORT`, `INVALID_ORDER`
- Integration du routeur `companies` dans `app.server.routes.__init__`
- Ajout de `tests/test_server_companies.py` avec DB temporaire, seed de companies/openings/applications/intelligence et verification des reponses API
- Validation ciblee puis validation depot complete executees avec succes

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v` : OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v` : OK
- `.\.venv\Scripts\python.exe dev.py validate` : OK
- En attente du commit, push et du run GitHub Actions sur le `HEAD` de `feature/evo-0003-api-companies-read`
