# Development Workflow

## Local environment

Use a local `.venv` at the repository root.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks `Activate.ps1`, either allow local scripts for the current user:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

or use one of these Windows-safe alternatives:

```powershell
.\.venv\Scripts\python.exe dev.py install
.\.venv\Scripts\python.exe dev.py validate
```

```cmd
.venv\Scripts\activate.bat
```

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

The repository-native `dev.py` workflow uses repo-local temp and scratch directories under `.tmp/`. On Windows, `install`, `bootstrap`, `test`, and `validate` set `TEMP`, `TMP`, and `TMPDIR` to `.tmp/temp` for the current command and any subprocesses they launch. No manual temp-directory shell setup is required for those commands.

When the repository contains the React UI scaffold under `ui/`, `python dev.py install` also bootstraps a repo-local Node runtime under `.tmp/nodeenv` and installs the UI dependencies there. No global Node.js install is required for the repository-native workflow.

Install the repository in editable mode from the activated virtual environment:

```bash
python dev.py install
```

Python dependencies are installed through the pinned constraints in `requirements-lock.txt`.
When Python dependency versions intentionally change, update that lock file and rerun
`python dev.py validate` before committing.

## Repository-native commands

Run these commands from the repository root after activating `.venv`:

```bash
python dev.py install
python dev.py bootstrap
python dev.py serve
python dev.py test
python dev.py validate
```

Command meaning:

* `python dev.py install` runs the editable install path with repo-local temp directories so `pip` does not depend on the host default `TEMP`/`TMP` location. If the current environment does not have `pip` yet, the command bootstraps it with `ensurepip` first.
  The install uses `requirements-lock.txt` as a pip constraints file when present so local installs and CI resolve the same Python dependency versions.
  If `ui/package.json` exists, the command also provisions a repo-local Node toolchain under `.tmp/nodeenv` and installs the frontend dependencies.
* `python dev.py bootstrap` creates the local runtime directory and SQLite database under `var/`.
* `python dev.py serve` builds the local desktop UI bundle, bootstraps the local runtime state, and starts the local FastAPI host serving both the API and the built desktop UI. After the initial `python dev.py install`, this is the shortest repo-native path to open the local desktop interface.
* `python dev.py test` runs the current automated test suite with `unittest`.
* `python dev.py validate` runs the current repository validation workflow. It currently runs `python dev.py test`, builds the React UI bundle when `ui/package.json` exists, and runs a bootstrap smoke check rooted under `.tmp/validate-bootstrap`. Use this before claiming a change is ready.
* `python dev.py validate --skip-tests` runs the non-test validation stages only. Use it only in CI or local scripts after `python dev.py test` has already passed on the same repository state, to avoid running the full test suite twice.

## Installed CLI

After `python dev.py install`, the package also exposes:

```bash
fastjobcrawler config show
fastjobcrawler db init
fastjobcrawler sources inspect --source-id 1
```

These commands inspect the resolved configuration, bootstrap the default local SQLite database, and export one fully resolved registered source record for metadata-only inspection.

## Keeping this current

If the bootstrap, install, test, validation, or dependency-locking commands change, update `AGENTS.md`, this file, and the relevant tracking item in the same patch.
