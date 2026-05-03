# INIT-0099 — REST endpoint POST /applications/:id/send

## Metadata
- Status: DONE
- Phase: moteur autonome — déclenchement manuel d'envoi email
- Branch: feature/init-0042-universal-onboarding
- Related items: EVO-0025, EVO-0026, EVO-0027

## Contexte

Le pipeline email automatique (EVO-0026/EVO-0027) est complet et capable d'envoyer des
candidatures via SMTP. Mais il n'existait aucun point d'entrée REST permettant de
déclencher l'envoi d'une candidature individuelle depuis l'UI ou un client externe.

Ce gap empêchait de tester manuellement l'envoi avant d'activer l'autopilot, et bloquait
toute UX de type « envoyer maintenant ».

## Scope

Deux fichiers modifiés/créés. Aucune autre logique produit.

### 1. `src/app/server/routes/applications.py`

**Ajouts :**

- `import os` (en-tête)
- `_build_smtp_transport_from_environment()` — helper local qui lit les variables
  d'environnement `FASTJOBCRAWLER_SMTP_*` et retourne un `SmtpEmailTransport` ou `None`
- `@router.post("/applications/{application_id}/send")` — endpoint `send_application_email`

**Comportement de l'endpoint :**

| Condition | Statut HTTP | corps `data.status` |
|---|---|---|
| `dry_run=true` + preflight OK | 200 | `dry_run_ready` |
| `dry_run=true` + preflight bloqué | 200 | `dry_run_blocked` |
| Application introuvable (dry_run ou live) | 404 | — |
| SMTP non configuré (`SMTP_HOST` absent) | 503 | code `SMTP_NOT_CONFIGURED` |
| Envoi déjà effectué | 409 | `skipped` |
| Preflight bloqué (lettre manquante, etc.) | 422 | `blocked` |
| Envoi réussi | 200 | `sent` |
| Erreur transport SMTP | 502 | `failed` |

### 2. `tests/test_server_applications_send.py` (nouveau)

11 cas de test couvrant toutes les branches ci-dessus. Transport injecté via
`unittest.mock.patch("app.server.routes.applications._build_smtp_transport_from_environment", ...)`.

## Vérification

- 11/11 tests nouveaux : OK
- Validation complète (`python dev.py validate`) : OK — ≥ 2184 tests
