# Docker Deployment

FastJob can run as a single application container with the React UI already
built into the image. Runtime state stays outside the image.

## Build and Run

```powershell
docker compose -f docker-compose.fastjob.yml up --build
```

Open:

```text
http://127.0.0.1:8420
```

Healthcheck:

```text
http://127.0.0.1:8420/api/v1/health
```

## Persistent Data

The compose file keeps local data in Docker volumes:

- `fastjob_var` -> `/app/var`
- `fastjob_user_data` -> `/app/user_data`

The SQLite database defaults to:

```text
/app/var/fastjobcrawler.sqlite3
```

## Secrets and Environment

Docker Compose automatically reads a repository-root `.env` file for variable
interpolation when it exists. The image build does not copy `.env`, local
SQLite files, `user_data`, `var`, or other private artifacts.

For production, use deployment-specific environment variables or Compose
`--env-file`; keep secrets out of the image.

## Observability Stack

This compose file runs only the FastJob app. The self-hosted observability
services remain in:

```powershell
infra\observability\docker-compose.yml
```

Run both stacks when you need the admin observability services locally.
