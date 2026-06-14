# 27 - Cloud deployment architecture and migration path (INIT-0140)

## Deployment options

### Option 1 — Local-first beta server (current)
- Single dedicated machine with neural accelerator (RTX/NPU)
- Ollama local inference, SQLite DB, single user or small team
- Zero cloud cost, full data control
- Limit: not accessible remotely without VPN/tunnel

### Option 2 — Single-tenant hosted instance
- Small VPS (8 vCPU, 32 GB RAM, GPU optional)
- PostgreSQL or SQLite with periodic backup to S3
- Auth via bearer token (INIT-0131)
- Suitable for 1-10 concurrent beta testers

### Option 3 — Multi-tenant cloud (future)
- Kubernetes + per-user namespace isolation
- Per-tenant DB (PostgreSQL schemas) or separate SQLite volumes
- Inference: Ollama sidecar or cloud LLM API (BYOK mode)
- Required before broad beta launch

### Option 4 — Hybrid inference
- Local accelerator handles expensive inference
- Cloud orchestration handles scheduling and routing
- Useful when GPU is local but users are remote

### Option 5 — BYO-key (BYOK)
- User provides own Anthropic/OpenAI API key
- FastJobCrawler orchestrates but does not pay for inference
- Reduces unit cost, increases user friction

## Security and data isolation by option

| Dimension           | Local | Single-tenant | Multi-tenant |
|---------------------|-------|---------------|--------------|
| Network isolation   | Host  | VPN/firewall  | Namespace    |
| DB isolation        | File  | Per-instance  | Per-schema   |
| Token storage       | local | env/secret    | secrets mgr  |
| Backup              | manual| S3 daily      | S3 hourly    |
| GDPR delete         | manual| API endpoint  | API endpoint |

## Migration path from local to cloud

1. Replace SQLite path with DATABASE_URL env var
2. Add connection pooling (SQLAlchemy or asyncpg)
3. Replace `FASTJOBCRAWLER_LOCAL_DEV_MODE` with proper auth middleware
4. Add rate limiting and CORS (INIT-0142)
5. Add Kubernetes manifest (single-tenant first)

## Cost model placeholders

- Compute: €30-80/month for a 4-vCPU VPS
- Storage: €0.02/GB/month for user data
- Inference: variable (local = 0, cloud LLM = €0.001-0.01/request)
- Backup: negligible at beta scale

## Provider abstraction contract

The `InferenceCapability` in `src/app/infra/topology.py` is already cloud-compatible:
```python
# Local
topology = resolve_server_topology(ollama_url="http://localhost:11434")

# Cloud (future)
topology = resolve_server_topology(ollama_url=os.environ["INFERENCE_ENDPOINT"])
```

No workflow code references Ollama URLs directly — they go through config.
