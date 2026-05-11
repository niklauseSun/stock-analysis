# Health API

## `GET /health`

Returns process-level health.

Example response:

```json
{
  "status": "ok",
  "service": "stock-research-copilot",
  "environment": "development",
  "version": "0.1.0"
}
```

Aliases:

- `GET /healthz`
- `GET /api/v1/health`
- `GET /api/v1/healthz`

## `GET /api/v1/readyz`

Returns readiness information for configured dependencies.

Example response:

```json
{
  "status": "ok",
  "service": "stock-research-copilot",
  "environment": "development",
  "version": "0.1.0",
  "dependencies": {
    "postgres": "configured",
    "redis": "configured"
  }
}
```
