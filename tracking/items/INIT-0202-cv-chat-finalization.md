# INIT-0202 - CV chat finalization

Status: DONE

Scope:
- Stop the in-chat CV builder from restarting at the first question after the final answer.
- Keep the completed run transcript visible instead of appending a fresh assistant bootstrap.
- Surface a clear end state that sends the user to review the CV reference.
- Verify the full chat-builder path, not only the streaming endpoint.

Verification notes:
- Removed the final `refreshContext()` call that appended a fresh assistant bootstrap after the last CV-builder answer.
- The final turn now keeps the completed transcript in place and only refreshes auth/context caches.
- Validation run: `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v`.
- Validation run: `.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build`.
- Browser check run with the CV builder seeded at the final turn and network-stubbed AI/onboarding responses: final reply stayed visible, `cvBuilderActive` became false, suggestions appeared, and the first CV-builder question was not reinserted. Screenshot: `.tmp/cv_chat_finalization_check/final_turn.png`.

Follow-up notes:
- Triggered by a real run where the user completed the CV chat and then saw the first question again.
- This fixes the restart/regression. It does not solve the broader answer-quality issue where a model may still accept absurd content as CV facts; that needs a separate server-side validation/finalization pass.
