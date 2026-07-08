# INIT-0203 - CV live preview panel

Status: DONE

Scope:
- Add a top-bar button that opens a lightweight CV construction panel without hiding the chat.
- Show visually which CV elements have been collected during the in-chat CV builder.
- Let the user ask for corrections back in the main chat.
- When the CV profile exists, open the real reference CV PDF preview using the existing renderer used for generated CVs.

Verification notes:
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed, 42 tests.
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build` passed.
- `git diff --check` passed.
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` passed.
- Browser check on `http://127.0.0.1:8420` passed: top-bar CV button opens the panel, collected sections are visible, and correction prefill reaches the main chat composer. Screenshots saved under `.tmp/INIT-0203-browser-check/`.

Follow-up notes:
- Requested after repeated CV-builder runs where the user could not see the CV taking shape while answering.
