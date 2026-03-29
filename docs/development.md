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

Install the repository in editable mode from the activated virtual environment:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

The repository currently has no additional third-party runtime or test dependencies beyond the package itself and its build backend.

## Repository-native commands

Run these commands from the repository root after activating `.venv`:

```bash
python dev.py bootstrap
python dev.py test
python dev.py validate
```

Command meaning:

* `python dev.py bootstrap` creates the local runtime directory and SQLite database under `var/`.
* `python dev.py test` runs the current automated test suite with `unittest`.
* `python dev.py validate` runs the current repository validation workflow. Use this before claiming a change is ready.

## Installed CLI

After `python -m pip install -e .`, the package also exposes:

```bash
fastjobcrawler config show
fastjobcrawler db init
```

These commands inspect the resolved configuration and bootstrap the default local SQLite database.

## Keeping this current

If the bootstrap, install, test, or validation commands change, update `AGENTS.md`, this file, and the relevant tracking item in the same patch.
