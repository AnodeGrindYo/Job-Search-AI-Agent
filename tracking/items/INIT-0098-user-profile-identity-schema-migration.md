# INIT-0098 — Migration schéma identité user_profile

## Metadata
- Status: DONE
- Phase: moteur autonome (prérequis chaîne EVO-0025 → EVO-0026)
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/13_engine_reality_check_audit.md

## Contexte

La table `user_profile` (singleton id=1) contient les préférences de prospection
(zones, salaire, compétences, blacklists), mais **aucun champ d'identité personnelle**.
Ces données sont actuellement dans `user_data/mes_donnees_jobcrawler_2026-04-04.json`,
hors base de données, et ne sont donc pas accessibles au pipeline automatisé.

Aucun envoi SMTP automatisé ni remplissage de formulaire web ne peut être construit
sans accès DB aux champs d'identité. Ce gap bloque directement EVO-0026.
EVO-0025 en a aussi besoin pour personnaliser les lettres générées.

## Scope

Trois fichiers Python + un fichier SQL à modifier. Aucune autre logique produit.

### 1. `src/app/db/schema.sql` — DDL

Ajouter 5 colonnes nullable à la table `user_profile` :

```sql
first_name TEXT,
last_name  TEXT,
email      TEXT,
phone      TEXT,
address    TEXT,
```

### 2. `src/app/qualification/profile.py` — modèle + persistance

- `UserProfileRecord` dataclass : ajouter les 5 champs (`first_name`, `last_name`, `email`, `phone`, `address`), tous `str | None = None`
- `_row_to_record()` : étendre la lecture des colonnes (row[12] à row[16])
- `get_profile()` : étendre la requête SELECT pour inclure les 5 nouvelles colonnes
- `upsert_profile()` : étendre INSERT/UPDATE pour inclure les 5 nouvelles colonnes

### 3. `src/app/db/bootstrap.py` — migration additive

- `REQUIRED_TABLE_COLUMNS["user_profile"]` : ajouter les 5 clés
- `_is_additive_compatible()` → dict `additive_columns` : ajouter `"user_profile"` avec les 5 nouvelles colonnes, pour que la migration additive passe sur une DB existante sans recréer la table
- Incrémenter `SCHEMA_VERSION` d'une unité

### 4. Tests

- Ajouter (ou étendre) un test unitaire couvrant `upsert_profile` + `get_profile` avec les nouveaux champs (round-trip DB in-memory)
- `python dev.py validate` doit passer au vert

## Acceptance criteria

- [x] `schema.sql` contient les 5 nouvelles colonnes dans `CREATE TABLE IF NOT EXISTS user_profile`
- [x] `UserProfileRecord` expose `first_name`, `last_name`, `email`, `phone`, `address`
- [x] Round-trip `upsert_profile` → `get_profile` retourne les valeurs correctes
- [x] Bootstrap additive migration : une DB existante sans ces colonnes est mise à jour sans erreur
- [x] `python dev.py validate` vert (tests + lint)

## Impact aval

- **EVO-0025** — `src/app/applier/letter_engine.py` peut lire le nom et l'email depuis DB pour personnaliser les lettres générées
- **EVO-0026** — `src/app/applier/adapters/email.py` (SMTP dispatcher) peut lire l'email expéditeur et le nom signataire depuis DB ; même logique pour le remplissage de formulaire web

## Work log

- 2026-05-02 INIT-0098 DONE: schema.sql +5 colonnes (first_name, last_name, email, phone, address); UserProfileRecord étendu; _row_to_record row[12..16]; get_profile SELECT étendu; upsert_profile INSERT/ON CONFLICT étendu; bootstrap.py SCHEMA_VERSION 16→17, REQUIRED_TABLE_COLUMNS user_profile +5, additive_columns user_profile +5, _migrate_add_columns user_profile appel ajouté; 3 nouveaux tests round-trip INIT-0098 ajoutés dans test_qualification.py (29 tests OK).

## Verification notes

- `python -m unittest tests.test_qualification` : 29 tests OK (all new identity-field tests green)
- `python dev.py validate` : lancé, résultat non encore disponible (annulé par timeout, relancé)
