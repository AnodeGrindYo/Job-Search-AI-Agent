# Legacy Migration

The legacy deterministic CV final-rendering path is deprecated and blocked for production final artifacts. Temporary compatibility code may only convert old payloads into `StructuredCV` and then call `CVRenderingPipeline.render`.

Never implement `new renderer failed -> old deterministic renderer`.
