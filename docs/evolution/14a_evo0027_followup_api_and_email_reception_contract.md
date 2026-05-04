# 14a — EVO-0027-A : contrat API followup + contrat réception email

> Historical status note: this document is a pre-implementation or pre-close snapshot. Do not treat statements like “ABSENT”, “GAP”, or “does not exist” as current repository truth without checking `tracking/items/EVO-MASTER.md`, the current item tracker, and the code.


**Produit par** : EVO-0027-A  
**Date** : 2026-05-03  
**Statut** : VERROUILLÉ — ne pas modifier sans ouvrir un nouvel item de tracking  
**Prérequis fermés** : EVO-0025 DONE, EVO-0026 DONE, INIT-0066 DONE, INIT-0098 DONE, cover_letter_body persisté (letter_engine.py)

---

## 1. Contexte réel (grounded in code, 2026-05-03)

### Ce qui existe déjà dans le backend

| Élément | État réel |
|---|---|
| `applications.status` | 'draft' → 'sent' (via `_mark_application_sent`) |
| `applications.applied_at` | Renseigné lors du send email |
| `applications.next_followup_at TEXT` | Colonne présente en schema, jamais écrite après send |
| `applications.cover_letter_body TEXT` | Persisté par `letter_engine.py` |
| `application_send_attempts` | Table de traçabilité d'envois (channel, status, provider_message_id) |
| `POST /api/v1/applications/:id/followup` | **ABSENT** — gap INIT-0067 non fermé |
| `src/app/followup/` | **ABSENT** — module inexistant |
| Réception email (IMAP/webhook) | **ABSENT** — non défini |

### Ce qui est insuffisant dans le schema pour EVO-0027

La table `applications` dispose de `next_followup_at` mais ne dispose pas de :
- `followup_count` — nombre de relances effectuées
- `last_followup_at` — date de la dernière relance envoyée
- `response_detected_at` — date de détection d'une réponse
- `response_channel` — canal de réception de la réponse (email | manual | platform)

Ces colonnes sont des **prérequis de schéma de EVO-0027-B** (migration additive, SCHEMA_VERSION 18).

---

## 2. Contrat schema — migration EVO-0027-B

### Colonnes à ajouter à la table `applications`

```sql
ALTER TABLE applications ADD COLUMN followup_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE applications ADD COLUMN last_followup_at TEXT;
ALTER TABLE applications ADD COLUMN response_detected_at TEXT;
ALTER TABLE applications ADD COLUMN response_channel TEXT;
```

### Statuts applications (machine d'états complète post-EVO-0027)

```
draft → sent → awaiting_response → responded
                                 → no_response
                                 → closed
```

| Statut | Transition |
|---|---|
| `draft` | état initial, lettre générée non envoyée |
| `sent` | email envoyé avec succès via `_mark_application_sent` |
| `awaiting_response` | J+2 après send, cadencer la première relance |
| `responded` | réponse détectée (email IMAP match, ou manual) |
| `no_response` | J+21 sans réponse après max_followups atteint |
| `closed` | archivé manuellement ou via règle métier |

**Règle** : la transition `sent → awaiting_response` est automatique lors de la première planification de relance (EVO-0027-B scheduler). Elle n'est pas dans ce contrat-ci.

---

## 3. Contrat API — `POST /api/v1/applications/:id/followup`

### Rôle

Déclencher manuellement ou programmatiquement l'enregistrement d'une relance pour une candidature donnée. Cet endpoint est utilisé par :
- Le scheduler automatique EVO-0027-B (appel programmatique)
- L'UI manuelle (depuis la fiche candidature, hors scope EVO-0027)

### Route

```
POST /api/v1/applications/{application_id}/followup
```

### Entrée (JSON body, tous optionnels)

```json
{
  "message": "string | null",
  "scheduled_for": "ISO8601 timestamp | null"
}
```

- `message` : corps de la relance. Si absent, le generator LLM (EVO-0027-C) sera invoqué.
- `scheduled_for` : date d'envoi programmé. Si absent, envoi immédiat.

### Logique métier

1. Vérifier que l'application existe et que son status est `sent` ou `awaiting_response`.
2. Refuser si `followup_count >= MAX_FOLLOWUPS` (défaut : 2). Retourner 409 avec raison.
3. Si `message` absent, marquer `status = "pending_generation"` dans la réponse (le generator sera appelé séparément).
4. Écrire un enregistrement dans `application_followup_attempts` (table à créer, voir §5).
5. Incrémenter `applications.followup_count`, mettre à jour `applications.last_followup_at`.
6. Calculer et écrire `applications.next_followup_at` selon cadence (voir §4).
7. Retourner la réponse.

### Réponse succès (200)

```json
{
  "application_id": 42,
  "followup_count": 1,
  "last_followup_at": "2026-05-10T09:00:00Z",
  "next_followup_at": "2026-05-17T09:00:00Z",
  "status": "queued"
}
```

### Codes d'erreur

| Code | Condition |
|---|---|
| 404 | Application introuvable |
| 409 | `followup_count >= MAX_FOLLOWUPS` |
| 422 | Application en status `draft`, `responded`, `no_response`, ou `closed` |

---

## 4. Contrat cadence scheduler

### Règle de planification automatique (EVO-0027-B)

```
J0 = applied_at  (envoi initial)
J+7  = première relance si pas de réponse détectée
J+14 = deuxième relance si toujours pas de réponse détectée
J+21 = passage à status 'no_response' si max_followups atteint
```

**MAX_FOLLOWUPS = 2** (valeur par défaut, configurable via profil utilisateur ou settings EVO-0027-D)

### Sélection du scheduler (EVO-0027-B)

```sql
SELECT id FROM applications
WHERE status IN ('sent', 'awaiting_response')
  AND followup_count < 2
  AND next_followup_at IS NOT NULL
  AND next_followup_at <= CURRENT_TIMESTAMP
ORDER BY next_followup_at ASC;
```

### Initialisation de `next_followup_at` après premier envoi

Lors du `_mark_application_sent` (EVO-0026), `next_followup_at` doit être renseigné à `applied_at + 7 jours`.  
Ce wire-up sera fait dans EVO-0027-B lors de l'extension de `_mark_application_sent`.

---

## 5. Table `application_followup_attempts`

Nouvelle table à créer en EVO-0027-B (migration additive, SCHEMA_VERSION 18).

```sql
CREATE TABLE IF NOT EXISTS application_followup_attempts (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL,
    followup_number INTEGER NOT NULL,
    channel TEXT NOT NULL DEFAULT 'email',
    message_body TEXT,
    status TEXT NOT NULL CHECK(status IN ('pending', 'sent', 'failed', 'skipped')),
    provider_message_id TEXT,
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
);
```

---

## 6. Contrat réception email (IMAP minimal viable)

### Décision d'architecture

**Option retenue : polling IMAP**  
Ratio : simple, sans infrastructure entrante, fonctionne avec tout provider standard (Gmail, Outlook, OVH). Webhook entrant serait plus robuste mais nécessite une URL publique ou un tunnel — hors scope pour un système local-first.

### Module `src/app/followup/response_detector.py`

**Responsabilité** : poll de la boîte de réception IMAP, matching par `In-Reply-To` / `References` header, mise à jour de l'application en DB.

### Paramètres de configuration (settings EVO-0027-D)

```
IMAP_HOST          : str   — ex: imap.gmail.com
IMAP_PORT          : int   — ex: 993 (IMAPS)
IMAP_USERNAME      : str   — adresse email d'envoi
IMAP_PASSWORD      : str   — mot de passe ou app password
IMAP_POLL_INTERVAL : int   — secondes entre deux polls (défaut : 1800 = 30 min)
IMAP_MAILBOX       : str   — défaut : INBOX
```

**Stockage** : user_data/ JSON (cohérent avec la convention actuelle), avec migration vers DB si EVO-0042 onboarding le requiert.

### Algorithme de matching

```
Pour chaque email entrant dans INBOX non traité :
  1. Lire les headers In-Reply-To et References
  2. Chercher dans application_send_attempts WHERE provider_message_id IN (In-Reply-To, References[0])
  3. Si match trouvé :
     a. Mettre à jour applications SET status='responded', response_detected_at=now, response_channel='email'
     b. Marquer l'email IMAP comme lu (flag \Seen)
     c. Déclencher escalator si sujet/corps contient des mots-clés positifs
  4. Si pas de match : ignorer silencieusement (pas de faux positifs)
```

### Détection d'entretien (EVO-0027-D escalator)

Classification basique par mots-clés (pas de ML en EVO-0027) :

```python
INTERVIEW_KEYWORDS = ["entretien", "interview", "rendez-vous", "visio", "meeting", "call"]
REJECTION_KEYWORDS = ["ne donnons pas suite", "n'avons pas retenu", "sans suite", "regret"]
```

Un match positif déclenche une notification utilisateur (console log en EVO-0027, UI notification en EVO-0057+).

### Contraintes de sécurité IMAP

- Connexion TLS obligatoire (port 993 IMAPS ou STARTTLS explicite)
- Identifiants jamais loggés, jamais en clair dans le code
- Pas de suppression d'emails : lecture + flag \Seen uniquement
- IMAP désactivé par défaut tant que les identifiants ne sont pas configurés
- L'absence de configuration IMAP rend le detector passif (no-op silencieux)

---

## 7. Structure du module `src/app/followup/`

```
src/app/followup/
    __init__.py          — exports publics
    scheduler.py         — sélection DB des applications à relancer
    generator.py         — génération LLM du message de relance
    response_detector.py — polling IMAP + threading match
    escalator.py         — notification utilisateur si entretien/rejet détecté
```

---

## 8. Limites explicites de ce contrat

- **Pas d'implémentation** dans ce document — EVO-0027-A est un contrat uniquement
- Le generator LLM (EVO-0027-C) s'appuie sur Qwen3.5 ; le prompt exact est hors scope de ce contrat
- La webform relay et l'API relay pour followup sont **hors scope** de EVO-0027 (email uniquement)
- L'escalator ne fait pas de classification ML en EVO-0027 — mots-clés uniquement
- La détection de réponse manuelle (saisie UI) est hors scope de EVO-0027, dans EVO-0057+
- Ce contrat ne couvre pas les followup cross-canal (relancer via webform après envoi email initial)

---

## 9. Sous-items d'implémentation EVO-0027 (plan de prompt)

| Item | Scope | Bloque |
|---|---|---|
| **EVO-0027-A** (ce doc) | Contrat API + email reception | — |
| **EVO-0027-B** | Migration schema (SCHEMA_VERSION 18) + `POST /api/v1/applications/:id/followup` + scheduler.py + tests | EVO-0027-C |
| **EVO-0027-C** | generator.py (prompt LLM Qwen3.5 → message de relance) + tests | EVO-0027-D |
| **EVO-0027-D** | response_detector.py (IMAP polling) + escalator.py + config settings + tests | EVO-0027 DONE |

---

## 10. Faits verrouillés par ce contrat

1. `POST /api/v1/applications/:id/followup` est la seule entrée programmatique pour déclencher une relance
2. MAX_FOLLOWUPS = 2 par défaut ; configurable
3. Cadence J+7 / J+14 depuis `applied_at`
4. IMAP polling est l'option retenue pour la détection de réponse
5. La détection se fait par threading header (`In-Reply-To` / `References`), pas par parsing de l'objet
6. Pas de suppression d'emails IMAP
7. SCHEMA_VERSION passe à 18 en EVO-0027-B
8. Les colonnes `followup_count`, `last_followup_at`, `response_detected_at`, `response_channel` sont ajoutées à `applications`
9. La table `application_followup_attempts` est créée en EVO-0027-B
10. L'absence de configuration IMAP rend le detector passif (no-op) — pas de crash
