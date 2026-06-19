# RenderCV

RenderCV is the preferred specialized external renderer target because it separates structured CV content from presentation and can render local PDF artifacts. FastJobCrawler keeps RenderCV behind `app.cv_rendering.renderer.BaseCVRenderer` and `app.cv_rendering.rendercv_adapter.RenderCVAdapter`.

Tests must not require a real RenderCV installation. Unit tests validate YAML conversion and unavailable-renderer errors; local integration can be added as a skipped test when the CLI is installed.
