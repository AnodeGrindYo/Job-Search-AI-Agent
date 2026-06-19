# fastjobcrawler-cv-renderer

Use this skill whenever an agent must create, tailor, preview, export, or validate a final CV artifact for FastJobCrawler.

## Mandatory Rules

Never directly generate a final resume as free-form Markdown, DOCX, HTML, or PDF.
Never use the legacy deterministic CV generator as a production rendering path.
Always use the FastJobCrawler CV rendering pipeline.
Always render from structured CV data.
Always inspect the generated PDF.
Always enforce the one-page policy unless an explicit business rule allows two pages.
Never silently accept a broken, non-textual, ugly, or overlong CV.

## Role

The rendering path is:

`user data / source CV / job / matching -> StructuredCV -> CVRenderingPipeline -> renderer -> PDF inspection -> shrink loop -> final PDF`

The `zeyadhq/job-application-assistant` skill may help with job application strategy, resume tailoring, matching, ATS wording and cover letters, but it is not the final CV rendering engine. Final CV artifacts must be produced by `fastjobcrawler-cv-renderer`.

## Agent Workflow

1. Build or update `StructuredCV`.
2. Select a controlled design profile, or pass a forced profile for tests/UI.
3. Call `CVRenderingPipeline.render`.
4. Inspect `RenderedCVResult.layout_report`.
5. Treat more than one page as a shrink-loop trigger unless an explicit rule allows two pages.
6. Return/report warnings instead of hiding them.

## References

- `references/rendercv.md`
- `references/one-page-policy.md`
- `references/ats-safe-design.md`
- `references/design-diversity.md`
- `references/shrink-strategy.md`
- `references/legacy-migration.md`
