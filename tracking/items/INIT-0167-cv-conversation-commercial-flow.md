# INIT-0167 - CV conversation commercial flow

## Status
DONE

## Scope
Improve the no-CV first-run path so the user can build a usable candidate base from the main assistant conversation without slow or competing CV chat surfaces.

## Changes
- Main assistant CV replies now include deterministic contextual feedback for confused answers: approximate dates, cleaned missions, detected skills, uncertain tools, target roles, geography and deal-breakers.
- The main assistant uses the same contextual CV reply builder as the dedicated CV module.
- The `/cv?tab=chat` surface no longer renders a competing chat/composer; it directs the user back to the main assistant so the run history stays in one thread.

## Verification
- `python -m unittest tests.test_ui_commercial_fast_path -v` passed: 13 tests OK.
- `npm run build` passed for the React UI bundle.
- Selenium smoke on a new no-CV account:
  - Home: 645 ms.
  - CV answer turns with confused/vague input: 168-233 ms.
  - Detected contextual feedback for target uncertainty, approximate dates, cleaned missions and skills.
  - `/cv?tab=chat` shows no competing textarea (`composer_count = 0`) and links back to the main assistant.
  - Browser console logs: none.

## Follow-up
- Persisted CV extraction is still coarse because answers are currently saved step-by-step into onboarding payloads; a later slice should build a richer structured draft recap.
- The dry-run send path remains a separate open issue from the audit.
