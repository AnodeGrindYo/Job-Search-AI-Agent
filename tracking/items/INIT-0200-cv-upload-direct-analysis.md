# INIT-0200 - CV upload direct analysis UX

Status: DONE

Scope:
- Make existing-CV upload behave as a direct import and enrichment flow.
- Remove customer-facing raw CV text review as the default post-upload screen.
- Remove redundant customer-facing AI engine banners in this flow.
- Hide the "Je n'ai pas de fichier CV" branch once an uploaded/imported CV is being processed.
- Keep the flow useful when the configured AI engine fails by falling back to deterministic extraction.

Verification notes:
- Backend import now returns a structured preview and falls back to deterministic extraction instead of failing the uploaded-CV flow when the configured AI extraction fails.
- UI upload flow now imports and enriches immediately after file selection; no raw CV review screen, no manual "analyze" button, no customer-facing AI-engine banner, and no "no CV file" branch while import is active.
- Real browser check with the local test account and `.tmp/test_cv_fastjob_camille_renard.txt` confirmed: `CV importe`, identity, target roles, skills, and work history visible; no raw review title, no manual analyze button, no AI banner, no no-CV button, no import error.
- Validation run: `.\.venv\Scripts\python.exe -m unittest tests.test_profile_enrichment_api tests.test_cv_import_degraded tests.test_ui_commercial_fast_path -v`.
- Validation run: `.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build`.
- Validation run: Selenium browser upload check, screenshot saved under `.tmp/cv_upload_direct_check/cv_upload_state_final.png`.

Follow-up notes:
- Triggered by the real local account flow using the token in `local_test_account_token.txt`.
- Full `python dev.py validate` was not rerun for this bounded fix; run it before merging `dev` to `main`.
