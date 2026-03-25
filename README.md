# Items API

A scalable, testable REST API built with **FastAPI**, **SQLAlchemy**, and **pyee** for managing Items with geo-enrichment via the Zippopotam.us public API.

## Setup

```bash
# 1. Create & activate a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
python3 -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive docs at `/docs`.

## Running Tests

```bash
python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

Tests use an in-memory SQLite database and mock all external API calls, so no network or file-system side-effects occur.

## Project Structure

```
app/
├── main.py                  # FastAPI app, logging config, table creation
├── core/
│   ├── config.py            # Pydantic Settings (env-driven)
│   ├── database.py          # SQLAlchemy engine, session, Base, get_db dependency
│   ├── auth.py              # Reusable Bearer-token auth dependency
│   └── events.py            # pyee EventEmitter + built-in listeners
├── models/
│   └── item.py              # SQLAlchemy Item model
├── schemas/
│   └── item.py              # Pydantic request/response schemas (camelCase ↔ snake_case)
├── services/
│   ├── geo_service.py       # Zippopotam.us integration + direction calculation
│   └── item_service.py      # Business logic (create, list, get, update, delete)
├── api/endpoints/
│   └── items.py             # Route handlers (POST, GET, PATCH, DELETE)
└── utils/
    ├── crud.py              # Generic CRUD repository (model-agnostic)
    └── validators.py        # Reusable validation helpers
tests/
├── conftest.py              # In-memory DB, fixtures, auth header
└── test_items.py            # 25 tests across auth, validation, CRUD, events, geo
```

## Design Decisions

### Layered Architecture

Each request flows through clearly separated layers:

**Router → Service → CRUD Repository → Database**

- **Routers** handle HTTP concerns (status codes, serialisation).
- **Services** contain business logic and emit events.
- **CRUD Repository** is a generic class that works with any SQLAlchemy model — new models get full CRUD for free.

### camelCase ↔ snake_case

A `CamelModel` base class with Pydantic's `alias_generator` automatically converts between camelCase (API) and snake_case (Python/DB) in both directions. All request and response schemas inherit from it.

### Authentication

`require_auth` in `core/auth.py` is a reusable FastAPI dependency. It validates the `Authorization: Bearer <token>` header and can be applied to any router via `dependencies=[Depends(require_auth)]`. Currently accepts any non-empty token; in production this would verify against an identity provider (noted with a TODO).

### Pub/Sub Event System

`core/events.py` exposes a singleton `event_emitter` (pyee). Services emit events (`item_created`, `item_updated`, `item_deleted`, `geo_lookup_failed`) after state changes. Listeners are registered declaratively and can be extended without modifying service code — for example, adding an email notification listener requires only a new `@event_emitter.on(...)` handler.

### Geo Enrichment

When an item is created, `geo_service.py` calls the Zippopotam.us API to fetch latitude/longitude, then computes the direction relative to New York (10001) using simple lat/lng comparison. The NY coordinates are fetched once and cached. If the lookup fails, a `geo_lookup_failed` event is emitted and the item is still created (graceful degradation).

### Validation

Validation happens at two levels:

1. **Pydantic schemas** — field-level constraints (`max_length`, regex postcode, `startDate` ≥ 1 week, `name` must be in `users` list).
2. **`utils/validators.py`** — standalone helper functions that can be reused outside of Pydantic (e.g. in CLI tools, background jobs).

### Generic CRUD Repository

`utils/crud.py` provides `CRUDRepository`, a model-agnostic class with `get_all`, `get_by_id`, `create`, `update`, and `delete`. Adding a new model is as simple as:

```python
from app.utils.crud import CRUDRepository
from app.models.widget import Widget

widget_repo = CRUDRepository(Widget)
```

## How to Extend

| Task | Where to add |
|---|---|
| New model (e.g. `Widget`) | `models/widget.py` → `schemas/widget.py` → `services/widget_service.py` → `api/endpoints/widgets.py` |
| New validation rule | `utils/validators.py` (standalone) or as a Pydantic `field_validator` on the schema |
| New event listener | `core/events.py` — add a `@event_emitter.on("event_name")` handler |
| Switch database | Change `DATABASE_URL` in `.env` or `core/config.py` |
| Real authentication | Replace the logic inside `core/auth.py` `require_auth` |

## API Endpoints

All endpoints require `Authorization: Bearer <token>` header.

| Method | Path | Description |
|---|---|---|
| `POST` | `/items` | Create a new item |
| `GET` | `/items` | List all items |
| `GET` | `/items/{id}` | Get item by ID |
| `PATCH` | `/items/{id}` | Update mutable fields (name, title, users, startDate) |
| `DELETE` | `/items/{id}` | Delete an item |

### Example: Create an Item

```bash
curl -X POST http://127.0.0.1:8000/items \
  -H "Authorization: Bearer my-token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alice",
    "postcode": "90210",
    "title": "My Item",
    "users": ["Alice", "Bob"],
    "startDate": "2026-12-31"
  }'
```

## TODOs / Future Improvements

- Replace auth with JWT / OAuth2 token verification
- Add query params, filtering and ordering to `GET /items`
- Move to PostgreSQL with Alembic migrations for production
- Add rate limiting middleware for all routers
- Make geo enrichment fully async with a background task queue