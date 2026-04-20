# Agent Discovery + Usage Platform

A simplified agent registry and usage tracking system built with FastAPI.

## Setup & Run

```bash
pip install fastapi uvicorn
uvicorn main:app --reload
```

API docs auto-available at: http://localhost:8000/docs

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/agents` | Register a new agent |
| GET | `/agents` | List all agents |
| GET | `/search?q=keyword` | Search agents by name/description |
| POST | `/usage` | Log usage between agents |
| GET | `/usage-summary` | View total usage per agent |
| GET | `/health` | Health check |

---

## Sample Requests

### Register an agent
```bash
curl -X POST http://localhost:8000/agents \
  -H "Content-Type: application/json" \
  -d '{"name": "DocParser", "description": "Extracts structured data from PDFs", "endpoint": "https://api.example.com/parse"}'
```

### Log usage
```bash
curl -X POST http://localhost:8000/usage \
  -H "Content-Type: application/json" \
  -d '{"caller": "AgentA", "target": "DocParser", "units": 10, "request_id": "abc123"}'
```

### Search
```bash
curl "http://localhost:8000/search?q=pdf"
```

---

## REQ 5: Design Questions

### Q1: How would you extend this to support billing without double charging?

The idempotency pattern already in place (tracking `request_id`) is the foundation.
For billing, each `request_id` would map to a billing record stored in a database with
a status field (`pending`, `billed`, `failed`). Before charging, the system checks if
that `request_id` was already billed. A transaction lock (using database-level `SELECT FOR UPDATE`
or a distributed lock via Redis) prevents race conditions in concurrent scenarios.
This ensures even if the same usage event arrives twice, it is only billed once.

### Q2: How would you store this data if scale increases to 100K agents?

In-memory dicts don't survive restarts and can't scale horizontally. At 100K agents,
you'd move to a proper database: **PostgreSQL** for agent registry (indexed by name,
supports full-text search on description) and a **time-series or columnar store** (like
ClickHouse or even PostgreSQL with partitioning) for usage logs, since usage data is
append-heavy and mostly read for aggregation. Search queries can be improved with
**Elasticsearch** or PostgreSQL's `tsvector` for fast full-text search. Redis can cache
hot agents and usage totals to reduce DB load. The API layer remains stateless and
can be horizontally scaled behind a load balancer.

---

## Design Decisions

- **Idempotency via request_id set**: Simple and effective for in-memory; swap to DB unique constraint at scale
- **Tag extraction without LLM**: Uses stop-word filtering + regex — fast, deterministic, zero API cost
- **Pydantic models**: Enforce input validation automatically; missing fields return clear 422 errors
- **defaultdict for usage**: Cleaner than checking key existence manually on every log
