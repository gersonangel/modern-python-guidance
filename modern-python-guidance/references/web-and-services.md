# Web APIs, services, config and persistence

Follow the project's framework (Django, Flask, etc.) if one exists. The examples below are FastAPI + Pydantic v2 + httpx + SQLAlchemy 2.0 because that is the usual modern default for a new typed API.

## FastAPI skeleton

```python
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict

@asynccontextmanager
async def lifespan(app: FastAPI):            # replaces deprecated on_event startup/shutdown
    app.state.http = httpx.AsyncClient(timeout=10)
    yield
    await app.state.http.aclose()

app = FastAPI(lifespan=lifespan)

class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as s:
        yield s

SessionDep = Annotated[AsyncSession, Depends(get_session)]

@app.get("/items/{item_id}", response_model=ItemOut)
async def read_item(item_id: int, session: SessionDep) -> Item:
    item = await session.get(Item, item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "item not found")
    return item
```

- Separate input models (`ItemCreate`), output models (`ItemOut`) and ORM models; never return the ORM/secret-bearing object directly.
- `Annotated[..., Depends()]` aliases keep signatures readable and reusable.
- Business logic lives in plain functions/classes that take typed args — the route only translates HTTP ⇄ domain. This makes logic testable without a server.
- Use `async def` routes only with async I/O underneath; with sync libraries use plain `def` (FastAPI runs it in a thread pool) rather than blocking the loop.
- Consistent error shape; map domain exceptions to HTTP status in exception handlers instead of `try/except` in every route.
- Pagination, idempotency keys for unsafe retries, and request IDs in logs for anything real.

## Configuration

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="MYAPP_", extra="ignore")
    database_url: str
    api_key: SecretStr                     # repr/logging shows ********
    debug: bool = False

settings = Settings()                       # fails fast at startup if misconfigured
```

One typed settings object, created at the entry point and passed down (or exposed via a dependency), not `os.environ[...]` scattered around. Never commit `.env`; commit `.env.example`.

## HTTP clients

- `httpx` (sync and async share an API). Create **one** client per app/worker and reuse it (connection pooling), set `timeout=` always, use `limits=` for fan-out.
- Retries: only for idempotent requests, with exponential backoff + jitter and a cap (`tenacity` or `httpx` transports). Retrying a non-idempotent POST can duplicate side effects.
- `response.raise_for_status()` then parse; validate responses with a Pydantic model.

## Persistence (SQLAlchemy 2.0)

```python
from sqlalchemy import select, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase): ...

class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), index=True)

stmt = select(Item).where(Item.name == name).limit(50)
items = (await session.scalars(stmt)).all()
```

- Parameterized statements only (the ORM/`text()` with bind params). No f-string SQL.
- Migrations with Alembic; never "create_all" in production.
- Transaction per request/unit of work; commit explicitly; handle `IntegrityError` for races instead of check-then-insert.
- Watch for N+1 (use `selectinload`/`joinedload`), and add indexes for the columns you filter on.
- Small tools or scripts: `sqlite3` stdlib is fine; use context managers and `?` placeholders.

## Observability and operations

- Structured logs (JSON in production) with request/correlation IDs; don't log secrets or full payloads with PII.
- Health endpoint distinct from readiness; graceful shutdown (handle SIGTERM; finish in-flight work).
- Run with `uvicorn`/`gunicorn -k uvicorn_worker`, not the dev reloader. One process per core in containers is typical; scale out rather than adding threads.
- Docker: slim base image, `uv sync --locked --no-dev`, non-root user, copy lockfile before source for layer caching.

## CLIs

- Small: `argparse`. Bigger or nicer UX: `typer` (type-hint driven) or `click`.
- Entry point via `[project.scripts]`; `main()` returns an int exit code, `raise SystemExit(main())`.
- Output for humans on stdout, diagnostics on stderr; a `--json` flag for machine output; non-zero exit on failure.
- Keep logic in importable functions; the CLI layer only parses and prints, so tests don't need subprocesses.
