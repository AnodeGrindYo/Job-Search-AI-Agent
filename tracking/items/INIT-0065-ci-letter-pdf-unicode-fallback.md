# INIT-0065 - CI letter PDF unicode fallback

## Metadata
- Status: DONE
- Phase: support
- Branch: fix/init-0065-ci-letter-pdf
- Related docs: AGENTS.md, docs/testing_conventions.md, docs/development.md

## Scope
- Reproduce the GitHub Actions PDF rendering failure from CI
- Fix `src/app/llm/letter_pdf.py` so markdown letters render on Linux CI as well as Windows local environments
- Add bounded `unittest` coverage for the Linux fallback path

## Acceptance criteria
- [x] `tests.test_letter_pdf` passes locally on the current repository state
- [x] The renderer no longer fails on unicode punctuation when system TTF fonts differ by platform
- [x] `.\.venv\Scripts\python.exe dev.py validate` is green on current repository state
- [x] Work is committed and pushed

## Prompt slices
- A: inspect GitHub Actions failure and reproduce the failing PDF path locally
- B: implement a cross-platform font fallback or text fallback that fixes Linux CI
- C: add tests, rerun validation, update tracking, commit and push

## Work log

### Session 2026-04-07
- Confirmed GitHub Actions run `#96` fails in `tests/test_letter_pdf.py`
- Failure detail: Linux runner falls back to `Helvetica`, then `fpdf2` raises `FPDFUnicodeEncodingException` on unicode punctuation in the title
- Confirmed local Windows environment passes because a Unicode-capable TTF font is available
- Extended font discovery to Linux and macOS system fonts before falling back to built-in fonts
- Added text normalization for core-font fallback so unsupported unicode punctuation is downgraded safely
- Added a unittest that forces `_register_fonts()` to return `Helvetica` and verifies PDF rendering still succeeds
- Reran targeted tests and full repository validation on the current state

## Verification notes
- `gh run view 24099313300 --log` shows failures in `tests/test_letter_pdf.py`
- Failing path in CI: `src/app/llm/letter_pdf.py` line using `pdf.multi_cell(...)` with a core font fallback
- `.\.venv\Scripts\python.exe -m unittest tests.test_letter_pdf -v` : OK
- `.\.venv\Scripts\python.exe dev.py validate` : OK
- `gh run watch 24100285338 --interval 10` : OK
- GitHub Actions CI run `#97` is green on branch `fix/init-0065-ci-letter-pdf`

## Follow-up notes
- Update `INIT-0064` notes because that earlier diagnosis was incomplete
- Next executable evolution prompt: `EVO-0001-A`
