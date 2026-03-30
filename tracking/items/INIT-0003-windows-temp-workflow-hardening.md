# INIT-0003 Windows Temp Workflow Hardening

## Identifier

`INIT-0003`

## Title

Windows temp workflow hardening

## Scope

Harden the local developer workflow against broken default Windows temp directories by:

* defining a repo-local temp convention under `.tmp/`
* routing editable install through `dev.py`
* making bootstrap, test, and validate use the repo-local temp environment
* updating tests and durable docs so future runs use the exact commands

## Status

Completed

## Verification Notes

Verified on the current repository state with intentionally broken `TEMP` and `TMP` values:

* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; @' ... dev.apply_repo_temp_environment() ... '@ | .\.venv\Scripts\python.exe -`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; python -m venv .tmp\venv-smoke`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; .\.venv\Scripts\python.exe dev.py bootstrap`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; .\.venv\Scripts\python.exe dev.py install`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; .\.venv\Scripts\python.exe dev.py test`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; .\.venv\Scripts\python.exe dev.py validate`
* `$env:TEMP='C:\broken-temp'; $env:TMP='C:\broken-temp'; .\.venv\Scripts\fastjobcrawler.exe config show`

The install path succeeded through the repo-local `.tmp/temp` convention, and the installed `fastjobcrawler` console script resolved the current repository configuration afterward.

## Follow-up Notes

None.
