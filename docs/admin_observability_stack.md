# Admin Observability Stack

This page documents the optional self-hosted observability stack used by the
FastJob admin console. FastJob must start without any of these services.

## Local-First Baseline

FastJob always keeps critical LLM usage and observability metrics in SQLite:

- token usage by user/model
- cost only when a verified profile is explicitly selected
- latency fields when available
- LLM errors
- prompt versions
- local prompt/answer evaluations

Raw CVs, cover letters, prompts, responses, tokens, passwords, emails, phones
and addresses must not be stored in observability tables.

## Cost Discipline

FastJob does not calculate money from placeholder rates. Token counts are real;
cost is `null` until `FASTJOBCRAWLER_LLM_COST_PROFILE` selects a verified
profile.

Available built-in profiles:

- `mistral_large_official_2026_06_24`: Mistral Large official API pricing,
  USD per million input/output tokens, checked on 2026-06-24.
- `scaleway_generative_apis_beta_2026_06_24`: Scaleway beta status. Cost is
  zero only because the official beta page says the beta is free; this is not a
  production GA price.

```env
FASTJOBCRAWLER_LLM_COST_PROFILE=mistral_large_official_2026_06_24
```

## Optional Services

Configure only the services you run locally or on your own infrastructure:

```env
FASTJOBCRAWLER_LITELLM_PROXY_URL=http://localhost:4000
FASTJOBCRAWLER_LITELLM_API_KEY=change-me

FASTJOBCRAWLER_LANGFUSE_HOST=http://localhost:3000
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...

FASTJOBCRAWLER_PROMPTFOO_URL=http://localhost:15500
FASTJOBCRAWLER_OPENPANEL_URL=http://localhost:3001
FASTJOBCRAWLER_SESSION_REPLAY_URL=http://localhost:3002
FASTJOBCRAWLER_GLITCHTIP_DSN=http://public@example.local/1
FASTJOBCRAWLER_GROWTHBOOK_URL=http://localhost:3100
FASTJOBCRAWLER_METABASE_URL=http://localhost:3003
```

## Local Docker Compose Starter

FastJob includes a local starter compose file at:

```powershell
infra\observability\docker-compose.yml
```

It can start the services that are practical as a compact local stack:

- LiteLLM Proxy on `http://127.0.0.1:4000`
- GrowthBook on `http://127.0.0.1:3100`
- Metabase on `http://127.0.0.1:3003`
- Promptfoo viewer on `http://127.0.0.1:15500`

GrowthBook is pinned to a verified Docker Hub git tag instead of `latest`
because the current `latest` image failed to extract on the Windows Docker
Desktop version used by the local development machine. Promptfoo is built as a
small local image so the npm installation cost is paid at image build time
instead of every server start.

Start it manually with:

```powershell
docker compose -f infra\observability\docker-compose.yml up -d
```

The admin panel also exposes protected stack status/start actions. If Docker is
not installed or not available in `PATH`, the admin panel reports the stack as
blocked instead of pretending services are configured.

When the desktop API is launched through the repository-native path:

```powershell
python .\serve_api.py
```

FastJob also attempts to start this compact local stack automatically. This is
best-effort: a missing Docker CLI, a stopped Docker Desktop engine, occupied
ports, or image pull failures do not prevent the FastJob API from starting.
On Windows, if the Docker CLI is installed but the engine is stopped, FastJob
also tries to launch Docker Desktop and waits briefly before running Compose.
Disable this auto-start with:

```powershell
$env:FASTJOBCRAWLER_OBSERVABILITY_STACK_AUTOSTART="0"
python .\serve_api.py
```

Langfuse, OpenPanel, OpenReplay/Highlight and GlitchTip remain wired as
external self-hosted services because their official local deployments are
larger multi-service stacks. They move from `degraded` to `configured` when the
corresponding local URL is reachable and required keys such as Langfuse API keys
or GlitchTip DSN are configured.

## Service Roles

| Service | Role |
| --- | --- |
| LiteLLM Proxy | Central OpenAI-compatible LLM gateway and spend control |
| Langfuse | LLM traces, prompt versions, datasets, scores and feedback |
| Promptfoo | Automated prompt regression tests |
| DeepEval / Ragas | Local answer quality and RAG/agent evaluation |
| OpenPanel | Product analytics |
| OpenReplay / Highlight | Session replay with strict masking |
| GlitchTip | Frontend/backend error tracking |
| GrowthBook | Feature flags and A/B tests |
| Metabase | BI dashboards on the internal database |

## Admin API

Protected endpoints:

- `GET /api/v1/admin/llm-observability/summary`
- `GET /api/v1/admin/llm-observability/events`
- `GET /api/v1/admin/llm-observability/integrations`
- `GET /api/v1/admin/llm-observability/prompts`
- `POST /api/v1/admin/llm-observability/prompts`
- `GET /api/v1/admin/llm-observability/evaluations`
- `POST /api/v1/admin/llm-observability/evaluations`
- `GET /api/v1/admin/llm-observability/stack`
- `POST /api/v1/admin/llm-observability/stack/start`

All endpoints require admin authentication.
