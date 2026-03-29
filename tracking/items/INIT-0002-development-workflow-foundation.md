# INIT-0002 Development Workflow Foundation

## Identifier

`INIT-0002`

## Title

Development workflow foundation

## Scope

Define the native local development workflow for the repository with:

* a repository-root `.venv` convention
* a minimal editable-install path
* repository-native bootstrap, test, and validation commands
* durable documentation for setup and validation
* explicit AGENTS guidance for keeping workflow commands current

## Status

Completed

## Verification Notes

Verified on the current repository state with:

* `.\.venv\Scripts\python.exe dev.py bootstrap`
* `.\.venv\Scripts\python.exe dev.py test`
* `.\.venv\Scripts\python.exe dev.py validate`
* `powershell -ExecutionPolicy Bypass -NoProfile -Command '& { . .\.venv\Scripts\Activate.ps1; Write-Host $env:VIRTUAL_ENV; (Get-Command python).Source }'`

The editable install command `python -m pip install -e .` was documented and attempted, but it could not be validated on this host because pip temp directories are being created with inaccessible permissions.

## Follow-up Notes

If the host temp-directory permission issue is resolved, rerun `python -m pip install -e .` inside `.venv` and confirm the installed `fastjobcrawler` console script path.
