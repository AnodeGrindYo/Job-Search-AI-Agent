# INIT-0148 - Demo.html API mapping complet + fix crawl asynchrone

## Metadata
- Status: DONE
- Phase: demo UX / intégration API
- Branch: dev

## Problème identifié
`POST /workflow/step` est **synchrone** — il bloque le thread HTTP pendant toute la durée
du crawl (plusieurs minutes). Le browser timeout avant la réponse → crawl invisible dans la démo.

## Fix appliqué
Remplacement par `POST /workflow/start` qui est **asynchrone** :
- Lance le workflow dans un thread background
- Retourne immédiatement (< 400ms)
- Les événements arrivent via WebSocket (`discovery`, `workflow`)
- La démo poll `/workflow/status` toutes les 5s pour mettre à jour la barre de progression

## Critères de validation
- [ ] Cliquer "Lancer le crawl" → retour immédiat sans timeout
- [ ] Les événements step.started / source.crawled apparaissent dans le journal
- [ ] La barre de progression avance pendant le crawl
- [ ] Après le crawl : les compteurs sources/offres/entreprises se mettent à jour
- [ ] `GET /workflow/status` montre `running: true` pendant le crawl

## APIs non encore mappées dans demo.html (backlog)
- /auth/onboarding (wizard UI)
- /companies (intelligence entreprise par offre)
- /admin/console/* (console opérateur)
- /infra/topology/brief (statut inférence)
- /sources/candidates (découverte de sources)
- /interview/* (simulation entretien complète)
- /learning/feedback (boucle d'apprentissage)
