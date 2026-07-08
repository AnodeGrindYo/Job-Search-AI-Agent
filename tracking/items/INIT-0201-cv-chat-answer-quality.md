# INIT-0201 - CV chat answer quality guard

Status: DONE

Scope:
- Stop the in-chat CV builder from treating non-informative, hostile, tired, or off-topic natural-language answers as CV facts.
- Keep the conversation in the same turn when the user has not provided usable information.
- Do not persist unusable answers into onboarding/profile data.
- Keep the change bounded to the current chat builder while preserving the larger future direction: real hosted/server-side model interpretation for conversational CV building.
- Route usable and unusable CV-builder replies through a dedicated server-side FastJob AI prompt; keep deterministic text only as a technical fallback if the engine is unavailable.

Verification notes:
- Added `/api/v1/assistant/cv-builder/respond-stream`, backed by `stream_generate`, with a dedicated CV-building prompt that forbids invention and forbids turning off-topic/hostile/confused answers into CV facts.
- Updated the main chat CV builder to stream the dedicated AI response before advancing the turn or persisting usable answers.
- Added answer-quality gating so non-usable answers stay in the same CV-builder turn and are not submitted to onboarding/profile persistence.
- Validation run: `.\.venv\Scripts\python.exe -m unittest tests.test_server_assistant tests.test_ui_commercial_fast_path -v`.
- Validation run: `.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build`.

Follow-up notes:
- Triggered by a real chat run where "j'ai faim" and an insult were interpreted as CV information.
- A later slice should replace the remaining fallback text with a smaller generic outage message once the hosted model path is stable enough.
