# EVO-0086 - Découverte de sources pilotée par le profil utilisateur

## Metadata
- Status: DONE
- Phase: 16
- Branch: feature/evo-0086-profile-driven-source-discovery
- Depends on: EVO-0085
- Related docs: tracking/items/EVO-MASTER.md

## Contexte

Le diagnostic EVO-0085 révèle que la découverte de sources est actuellement générique et non reliée au profil utilisateur. Les `DISCOVERY_SEEDS` dans `src/app/sources/discovery.py` et les requêtes DuckDuckGo dans `src/app/sources/active_discovery.py` sont des constantes hardcodées (GitHub awesome-job-boards, RemoteOK, WWR, WorkingNomads) qui ne reflètent ni la géographie, ni les titres de poste, ni les technologies, ni les préférences remote/hybride/présentiel du profil stocké en base.

**Principe fondamental (demande utilisateur) :** le système doit pouvoir être utilisé par n'importe quel utilisateur. Donné un profil (titre, compétences, localisation, préférences), l'agent doit dériver **toutes** les requêtes de découverte automatiquement — sans liste hardcodée spécifique à un seul profil.

Le gap : le schema actuel expose `user_profile.skills_required`, `user_profile.skills_nice_to_have`, `user_profile.onsite_zones`, `user_profile.remote_level`, et `cv_profile.target_roles/core_skills`. Ces donnees n'etaient pas lues par `active_discovery.py`.

## Scope

### Inspection obligatoire
- Lire `src/app/sources/active_discovery.py` : structure actuelle des requêtes, pipeline 6 étapes, signature `run_active_discovery`.
- Lire `src/app/sources/discovery.py` : `DISCOVERY_SEEDS` et fonction `discover_source_candidates`.
- Lire `src/app/qualification/profile.py` : comment lire `user_profile` depuis la DB.
- Lire `src/app/cv_profile.py` : comment lire `target_roles` et `core_skills` depuis `cv_profile`.
- Lire `src/app/cli/main.py` : comment `discover-active` est appelé aujourd'hui.
- Vérifier que le schéma actuel expose `user_profile.skills_required`, `user_profile.skills_nice_to_have`, `user_profile.onsite_zones`, `user_profile.remote_level` et `cv_profile.target_roles/core_skills` via `schema.sql`.

### Génération de requêtes pilotées par le profil
- Créer `src/app/sources/profile_query_builder.py` : module pur (sans I/O) qui prend un `UserProfile`/`CVProfile` (dataclass ou dict) et retourne une liste de requêtes de recherche de sources (strings DuckDuckGo-compatibles).
- Les requêtes doivent couvrir :
  - Boards géographiques : `"offres emploi {titre} {ville} site:indeed.fr OR site:apec.fr OR site:hellowork.com"`, `"{titre} {ville} job board"`.
  - Boards remote si `remote_ok=True` : `"remote {titre} job board"`, `"full remote {titre} developer jobs"`.
  - Boards technologiques : `"python developer jobs board"`, `"AI ML jobs board"` dérivés des skills profil.
  - ATS directs : `"{secteur_cible} careers greenhouse"`, `"{secteur_cible} careers lever.co"`.
  - Boards franco-spécifiques si `country=FR` : `"offres CDI {titre} Toulouse"`, `"développeur {compétence} offre emploi Occitanie"`.
- Le module doit être testable offline (entrée : profil dict → sortie : liste de strings, sans accès réseau ni DB).

### Intégration dans active_discovery
- Modifier `run_active_discovery` pour accepter une liste de requêtes initiales dérivées du profil plutôt que les requêtes LLM hardcodées.
- Conserver les seeds génériques comme fallback si aucun profil n'est disponible.
- Lire le profil depuis la DB dans `src/app/cli/main.py` lors de l'appel `discover-active` et passer les requêtes construites.

### Tests
- `tests/test_profile_query_builder.py` : tests unitaires offline couvrant :
  - Profil France + ville + remote_ok=True génère des requêtes géographiques ET remote.
  - Profil sans ville génère des requêtes sans géographie.
  - Profil sans remote génère uniquement des requêtes géographiques.
  - Skills présents → requêtes technologiques correspondantes.
  - Profil vide → liste non vide (au moins les seeds génériques).
- Mettre à jour `tests/test_active_discovery.py` pour couvrir l'injection de requêtes profil.

### Hors scope
- Implémentation des parseurs pour les sources découvertes (EVO-0087).
- Activation/rotation des sources (EVO-0089).
- ATS API adapters (EVO-0088).
- Modification du schéma `user_profile`.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0086 - Découverte de sources pilotée par le profil utilisateur
BRANCHE AUTORISEE : feature/evo-0086-profile-driven-source-discovery

OBJECTIF : Remplacer les requetes de découverte hardcodées/génériques par une génération de requêtes dérivée du profil utilisateur stocké en DB (`cv_profile.target_roles`, `cv_profile.core_skills`, `user_profile.skills_required`, `user_profile.skills_nice_to_have`, `user_profile.onsite_zones`, `user_profile.remote_level`). Le système doit fonctionner pour n'importe quel utilisateur sans modification du code.

INSPECTION OBLIGATOIRE :
- Lire src/app/sources/active_discovery.py : structure pipeline, signature run_active_discovery, seeds actuelles.
- Lire src/app/sources/discovery.py : DISCOVERY_SEEDS, discover_source_candidates.
- Lire src/app/qualification/profile.py : API lecture user_profile depuis DB.
- Lire src/app/cv_profile.py : API lecture cv_profile depuis DB.
- Lire src/app/cli/main.py : commande discover-active.
- Vérifier les colonnes user_profile/cv_profile dans src/app/db/schema.sql.

SCOPE BORNE :
1. Créer src/app/sources/profile_query_builder.py : module pur (pas d'I/O), prend UserProfile/CVProfile dataclass ou dict, retourne liste de requêtes DuckDuckGo couvrant géographie + remote + technologies + ATS directs. Fallback vers seeds génériques si profil vide.
2. Modifier run_active_discovery pour accepter un paramètre query_seeds optionnel (liste de strings) remplaçant les seeds hardcodées. Seeds hardcodées = fallback si None.
3. Dans src/app/cli/main.py commande discover-active : lire user_profile/cv_profile depuis DB, construire les requêtes via profile_query_builder, passer à run_active_discovery.
4. Tests unitaires tests/test_profile_query_builder.py : profil France + ville + remote, profil sans ville, profil sans remote, skills présents, profil vide. Tous offline (pas d'accès réseau).
5. Mettre à jour tests/test_active_discovery.py pour couvrir l'injection query_seeds.

HORS SCOPE :
- Parseurs pour les sources découvertes.
- Activation/rotation des sources.
- ATS API adapters.
- Modification du schéma user_profile.

VALIDATION :
- tests/test_profile_query_builder.py tous verts.
- tests/test_active_discovery.py tous verts.
- python dev.py validate avant de revendiquer l'item prêt.
- Commit + push obligatoires sur feature/evo-0086-profile-driven-source-discovery.
```

## Acceptance criteria
- [x] `profile_query_builder.py` génère des requêtes géographiques, remote et technologiques à partir du profil.
- [x] `run_active_discovery` accepte des requêtes injectées en paramètre (seeds hardcodées = fallback).
- [x] `discover-active` lit le profil DB et passe les requêtes profil-dérivées.
- [x] Profil vide → fallback vers les requêtes génériques.
- [x] Tests unitaires offline couvrant tous les cas profil.
- [x] `python dev.py validate` passe.

## Work log

### 2026-05-19 - Implementation slice

- Inspection confirmee : `src/app/db/profile.py` et `src/app/cli/sources.py` n'existent pas; les chemins reels sont `src/app/qualification/profile.py`, `src/app/cv_profile.py`, et `src/app/cli/main.py`.
- Ajout de `src/app/sources/profile_query_builder.py` comme module pur sans I/O.
- `run_active_discovery` accepte maintenant `query_seeds`; quand elles sont fournies, la génération/reformulation LLM est bypassée.
- `sources discover-active` lit `user_profile` et `cv_profile`, construit les requêtes profil, puis les injecte dans `run_active_discovery`.
- Tests ciblés ajoutés pour le builder et l'injection `query_seeds`.

## Verification notes

- `.\.venv\Scripts\python.exe -m unittest tests.test_profile_query_builder tests.test_active_discovery -v` : OK, 28 tests.
- `.\.venv\Scripts\python.exe dev.py validate` : OK, 2471 tests, 9 skipped, UI bundle build OK, bootstrap smoke OK.
- Commit implementation: `1ee24c9`.
