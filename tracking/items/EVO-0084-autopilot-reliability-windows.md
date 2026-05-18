# EVO-0084 - Fiabilité autopilot Windows : limites bornées + encodage + root-dir lettre

## Metadata
- Status: NOT STARTED
- Phase: 15
- Branch: feature/evo-0084-autopilot-reliability-windows
- Depends on: EVO-0080
- Related docs: tracking/items/EVO-0080-product-scaling-diagnostic.md, tracking/items/EVO-MASTER.md

## Contexte

Lors du diagnostic du 2026-05-18, l'autopilot a exhibé 4 comportements défaillants sur Windows :

1. `sources promote-candidates --max-sources-to-promote 0` a promu des sources au lieu de n'en promouvoir aucune.
2. `sources harvest-discovery` a timeout sans limite par source, bloquant l'autopilot.
3. `UnicodeEncodeError` sur stdout sous PowerShell Windows (locale cp1252).
4. Letter CLI `--root-dir` non propagé correctement vers le chemin de DB.

Ces bugs bloquent le run de preuve complet (EVO-0085) et toute démonstration sur machine Windows.

## Scope

### Inspection obligatoire
- Lire `src/app/cli/sources.py` commande `promote-candidates` — chercher `--limit` et `--max-sources-to-promote` et comment ils sont interprétés (0 vs None).
- Lire `src/app/sources/selection.py` et `src/app/sources/planning.py` pour trouver où la limite est appliquée.
- Lire `src/app/cli/sources.py` commande `harvest-discovery` — chercher si un timeout par source est défini.
- Lire `src/app/workers/continuous.py` ou `src/app/workers/autopilot.py` pour identifier où les sous-processus sont lancés et si `PYTHONIOENCODING` est propagé.
- Lire `src/app/cli/letter.py` (ou équivalent) et tracer le chemin de `--root-dir` jusqu'au chemin de DB effectivement utilisé.

### Fix 1 : --limit 0 dans promote-candidates
- Le paramètre `--limit 0` doit signifier "ne promouvoir aucun candidat", pas "pas de limite".
- Identifier le point de dispatch où `0` est réinterprété comme None ou comme illimité.
- Ajouter un test unitaire : `promote-candidates --limit 0` ne crée aucune source dans un catalogue avec 50 candidats.

### Fix 2 : timeout par source dans harvest-discovery
- Ajouter un timeout par source (défaut paramétrable, ex. 120 secondes) au step `harvest-discovery`.
- Si la source dépasse ce timeout, logger un avertissement, passer à la suivante, ne pas bloquer le cycle.
- Le timeout doit être exposé comme paramètre CLI `--source-timeout-seconds` sur `sources harvest-discovery` et `workflow autopilot`.
- Ne pas utiliser `signal.alarm` (non disponible sous Windows) — utiliser `asyncio.wait_for` ou `concurrent.futures.ThreadPoolExecutor` avec timeout.

### Fix 3 : PYTHONIOENCODING=utf-8 auto-injecté sous Windows
- Dans tous les appels subprocess Python-dans-Python (autopilot, step workers, etc.), s'assurer que `PYTHONIOENCODING=utf-8` est injecté dans l'environnement du sous-processus si `sys.platform == 'win32'`.
- Alternativement, si le sous-processus ne peut pas être modifié, reconfigurer `sys.stdout` avec `reconfigure(encoding='utf-8', errors='replace')` au démarrage de chaque point d'entrée CLI.
- Le fix doit être appliqué au niveau du point d'entrée CLI ou du launcher autopilot, pas partout dans le code.

### Fix 4 : --root-dir propagé vers chemin de DB lettre
- Tracer le chemin de `--root-dir` depuis la commande CLI lettre jusqu'à la construction du chemin de DB.
- Si une constante hardcodée ou un path relatif remplace `--root-dir` en cours de route, le corriger.
- Ajouter un test unitaire : si `--root-dir /tmp/test_root` est passé, le chemin de DB utilisé doit être `/tmp/test_root/var/db.sqlite` (ou équivalent).

### Tests
- `tests/test_promote_candidates_limit.py` : `--limit 0` → 0 sources créées.
- `tests/test_harvest_source_timeout.py` : source qui timeout → skip + raison explicite, cycle continue.
- `tests/test_windows_encoding.py` : stdout reconfigure en UTF-8 (mock `sys.platform == 'win32'`).
- `tests/test_letter_root_dir.py` : `--root-dir` propagé jusqu'au chemin DB effectif.

### Hors scope
- Refactoring global de l'orchestrateur.
- Support de plateformes autres que Windows et Linux.
- Parallélisation des workers.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md en entier avant toute action, puis respecte le workflow repo.

ITEM : EVO-0084 - Fiabilité autopilot Windows : limites bornées + encodage + root-dir lettre
BRANCHE AUTORISEE : feature/evo-0084-autopilot-reliability-windows

OBJECTIF : Corriger 4 bugs de l'autopilot Windows qui bloquent le run de preuve EVO-0085 : limit 0 non respectée, timeout harvest par source, UnicodeEncodeError stdout, --root-dir lettre non propagé.

INSPECTION OBLIGATOIRE :
- Lire src/app/cli/sources.py promote-candidates et harvest-discovery.
- Lire src/app/sources/selection.py et src/app/sources/planning.py.
- Lire src/app/workers/continuous.py ou autopilot.py pour les sous-processus.
- Lire src/app/cli/letter.py (ou équivalent) et tracer --root-dir jusqu'au chemin DB.

SCOPE BORNE :
1. Fix --limit 0 dans promote-candidates : 0 = ne promouvoir aucun candidat (pas illimité).
2. Ajouter --source-timeout-seconds (défaut 120) à harvest-discovery et autopilot. Utiliser asyncio.wait_for ou concurrent.futures (PAS signal.alarm — interdit Windows).
3. Auto-injecter PYTHONIOENCODING=utf-8 dans les sous-processus Python sous win32, ou reconfigurer sys.stdout au démarrage des points d'entrée CLI.
4. Corriger --root-dir propagation jusqu'au chemin DB dans la CLI lettre.
5. Ajouter tests unitaires pour chacun des 4 fixes.

HORS SCOPE :
- Refactoring orchestrateur.
- Parallélisation workers.

VALIDATION :
- Lancer les 4 tests cibles.
- Simuler promote-candidates --limit 0 : 0 sources créées en DB.
- Simuler autopilot avec une source qui timeout : cycle complète sans bloquer.
- Lancer python dev.py validate.
- Commit + push obligatoires.
```

## Acceptance criteria
- [ ] `sources promote-candidates --limit 0` crée 0 nouvelle source en DB.
- [ ] `sources harvest-discovery` ne bloque pas sur une source lente (timeout par source fonctionne sur Windows).
- [ ] Aucune `UnicodeEncodeError` sur stdout sous Windows lors d'un cycle avec des offres contenant des accents ou emojis.
- [ ] `--root-dir` CLI lettre utilise le bon chemin DB.
- [ ] Tests `test_promote_candidates_limit.py`, `test_harvest_source_timeout.py`, `test_windows_encoding.py`, `test_letter_root_dir.py` passent.
- [ ] `python dev.py validate` passe.
- [ ] Commit + push sur `feature/evo-0084-autopilot-reliability-windows`.

## Work log
_(à remplir lors de l'exécution)_

## Verification notes
_(à remplir lors de la validation)_

## Follow-up notes
- Si d'autres sources de timeout ou d'encodage sont découvertes, les traiter dans cet item ou ouvrir un suivi spécifique.
