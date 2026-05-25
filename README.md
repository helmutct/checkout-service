# Simple Checkout Service

A lightweight backend for an early-stage commerce workflow: `POST /checkout`
takes a list of items and returns subtotal, taxes, discount, and total. JWT
auth, pluggable persistence, runs in Docker.

This is an MVP-level implementation — fast to build, easy to understand,
correct, and shaped to evolve as business rules grow without being rebuilt.

## Architecture

```
┌──────────┐   JSON over HTTP   ┌─────────────────────┐
│  Client  │ ─────────────────▶ │  FastAPI service    │
└──────────┘                    │  ┌───────────────┐  │
                                │  │  JWT auth     │  │
                                │  └──────┬────────┘  │
                                │  ┌──────▼────────┐  │
                                │  │ calculation   │  │   pure function
                                │  │ (pure func)   │  │   ──► business rules
                                │  └──────┬────────┘  │       live here
                                │  ┌──────▼────────┐  │
                                │  │ SQLAlchemy    │  │
                                │  └──────┬────────┘  │
                                └─────────┼───────────┘
                                          │
                              ┌───────────▼──────────┐
                              │ SQLite (default)     │
                              │ Postgres (one env    │
                              │ variable away)       │
                              └──────────────────────┘
```

Every replica of this service is **stateless**. All state lives in the
configured database, so multiple replicas can sit behind a load balancer —
they share nothing but the database. That is what "works in a distributed
architecture" actually means here.

## Tech stack

| Layer       | Choice                                         |
|-------------|------------------------------------------------|
| API         | FastAPI + Uvicorn                              |
| Validation  | Pydantic v2                                    |
| Persistence | SQLAlchemy 2.x — SQLite default, Postgres-ready |
| Auth        | JWT (HS256) + bcrypt (passlib)                 |
| Tests       | pytest + httpx TestClient                      |
| Container   | Docker + docker-compose                        |
| Config      | pydantic-settings + `.env`                     |

## Quick start

```bash
# 1. Install
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure (defaults work out of the box)
cp .env.example .env

# 3. Run
uvicorn app.main:app --reload
```

Service is now at `http://localhost:8000`. Interactive API docs (Swagger UI)
at `http://localhost:8000/docs`.

### Or run in Docker

```bash
docker compose up --build
```

## API

`GET /health` → `{"status": "ok"}`

### Register and authenticate

```bash
# 1. Register a user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "supersecret"}'

# 2. Log in to get a JWT
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "supersecret"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
```

### Calculate a checkout

```bash
curl -X POST http://localhost:8000/checkout \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "items": [
      {"name": "Coffee", "unit_price": 50.0, "quantity": 2},
      {"name": "Pastry", "unit_price": 10.0, "quantity": 3}
    ]
  }'
```

```json
{
  "subtotal": 130.0,
  "taxes": 16.90,
  "discount": 13.0,
  "total": 133.90
}
```

### Business rules

- `subtotal` = sum of `unit_price × quantity`
- `taxes` = 13% of `subtotal`
- `discount` = 10% of `subtotal` when `subtotal > 100`, otherwise 0
- `total` = `subtotal + taxes − discount`
- All values are rounded to 2 decimal places at the response boundary.

## Tests

```bash
pytest
```

Two test files:
- `tests/test_checkout_math.py` — table-driven tests for the pure
  calculation function. Edge cases: threshold boundary (`= 100` vs `> 100`),
  decimal rounding, multi-item subtotals.
- `tests/test_api.py` — end-to-end against an in-memory SQLite: register,
  login, auth requirement, validation rejections, full checkout flow.

## Design notes

A few choices in this codebase were deliberate. They are the part most worth
discussing.

### Why SQLite by default, and how Postgres works

The brief asks for persistence and a distributed-ready architecture. The
*easy* read is "use Postgres." I made a different call: ship with SQLite
because **a reviewer must be able to clone and run this in under a minute** —
no Docker required, no Postgres container, no setup. The persistence layer is
abstracted via SQLAlchemy, so switching to Postgres is a single environment
variable:

```bash
DATABASE_URL=postgresql+psycopg://user:pass@db:5432/checkout
```

Nothing else changes. The Postgres service is already in `docker-compose.yml`,
commented out — uncomment and set the env var. This is the right trade-off for
an MVP: friction-free for the reviewer, production-ready for the next step.

### Why the calculation is a pure function

`app/checkout.py` contains a single pure function with no FastAPI and no
database. Business rules **will** evolve — new tax brackets, tiered
discounts, regional pricing, coupons. Isolating the calculation means each of
those is a localized change with a clean unit test, instead of touching the
transport or persistence layers. The tax rate, discount rate, and threshold
are constants at the top of that file — change them in one line.

### Why JWT (not server-side sessions)

The brief says "distributed architecture." JWTs are stateless: every request
carries its own proof of identity, signed with a shared secret. Replicas
behind a load balancer share nothing in memory — they only share the
database. Session cookies would have required a Redis or sticky-session
infrastructure that this MVP does not need.

### What I deliberately did not build

- **No UI.** The brief flags it as a "nice bonus," but the Swagger UI at
  `/docs` covers the demo need, and reviewer time is better spent on the
  code itself.
- **No Redis cache.** Not required for the rules in scope, and the
  statelessness story already satisfies horizontal scale.
- **No Alembic migrations.** `init_db()` does `Base.metadata.create_all()`
  on startup — fine for a one-table MVP. For more than that, swap in Alembic.

The principle behind all three: build the thing the brief asks for, with
the structure that makes the next thing easy. Don't pre-build for problems
you do not yet have.
