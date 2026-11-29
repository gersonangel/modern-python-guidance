# Typing and data modeling

## Principles

- Types document intent and let the checker find bugs before tests do. Annotate parameters and returns on every public function; locals are inferred.
- Accept the most general type, return the most specific: `def f(items: Iterable[str]) -> list[str]`.
- Parse, don't validate: convert untrusted data into a typed object once, at the boundary. After that, functions receive `User`, not `dict[str, Any]`.

## Picking a data container

| Need | Use |
|---|---|
| Internal immutable value, no validation | `@dataclass(frozen=True, slots=True)` |
| Internal mutable record | `@dataclass(slots=True)` |
| Untrusted input (JSON, env, forms, API bodies), coercion, serialization, schema | Pydantic v2 `BaseModel` |
| Fixed set of keys on an existing dict API | `TypedDict` (+ `NotRequired`, `ReadOnly` on 3.13) |
| Tuple with names, lightweight | `NamedTuple` |
| Closed set of values | `enum.Enum` / `StrEnum` / `Literal["a", "b"]` |
| Distinguish same-shaped primitives | `NewType("UserId", int)` |

```python
from dataclasses import dataclass, field
from datetime import datetime, UTC

@dataclass(frozen=True, slots=True, kw_only=True)
class Event:
    name: str
    at: datetime = field(default_factory=lambda: datetime.now(UTC))
    tags: tuple[str, ...] = ()          # immutable default; never `= []`
```

Use `field(default_factory=...)` for mutable defaults; dataclasses reject bare `[]`/`{}` for exactly this reason.

## Pydantic v2 essentials

```python
from pydantic import BaseModel, ConfigDict, Field, field_validator, EmailStr

class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    email: EmailStr
    age: int = Field(ge=0, le=150)
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def no_control_chars(cls, v: str) -> str:
        if not v.isprintable():
            raise ValueError("name contains control characters")
        return v

user = UserIn.model_validate(payload)      # raises ValidationError with all problems
data = user.model_dump(mode="json")        # JSON-safe dict
UserIn.model_validate_json(raw_bytes)      # parse + validate in one fast step
```

- `extra="forbid"` surfaces typos in config/payloads instead of ignoring them.
- v1 names to avoid: `parse_obj`, `.dict()`, `.json()`, `@validator`, `class Config`, `orm_mode`.
- `TypeAdapter(list[UserIn]).validate_python(...)` validates non-model types.
- Don't use Pydantic models for hot inner-loop objects; they cost more than dataclasses.

## Generics, protocols, overloads

```python
from collections.abc import Callable, Iterable, Sequence
from typing import Protocol, overload, override, Self

class Repo[T](Protocol):                      # structural typing: no inheritance required
    def get(self, id: int) -> T | None: ...
    def add(self, item: T) -> None: ...

def first[T](xs: Sequence[T], default: T | None = None) -> T | None:
    return xs[0] if xs else default

type Handler = Callable[[Event], None]        # type alias
```

- Prefer `Protocol` for dependency boundaries (what the code needs) over abstract base classes (what the code is). Great for test doubles.
- `@overload` only when return type truly depends on argument types.
- `Literal`, `Final`, `ClassVar`, `Annotated` (Pydantic/FastAPI metadata), `TypeGuard`/`TypeIs` (narrowing), `assert_never` (exhaustive `match`).
- `Self` for fluent/builder/classmethod returns.

## Handling `None` and errors in types

- Return `T | None` when absence is normal; raise when it's a bug or contract violation. Don't return `(ok, value)` tuples.
- Narrow with `if x is None: raise ...` early, then use `x` unwrapped.

## Type checker hygiene

- Choose one checker per project (pyright or mypy) and run it in CI. Mixed results from two checkers waste time.
- `# type: ignore[code]` must carry the specific error code and, ideally, a reason. Unscoped ignores hide future bugs.
- Third-party library without types → look for `types-<pkg>` stubs or a `py.typed` release before reaching for `Any`.
- `cast()` is a claim the checker can't verify; prefer a runtime check (`isinstance`) or a `TypeGuard`.
- Untyped legacy code: use `pyright --level`/mypy per-module overrides to ratchet gradually; don't mass-annotate with `Any`.

## Exhaustive match

```python
from enum import StrEnum
from typing import assert_never

class Mode(StrEnum):
    FAST = "fast"
    SAFE = "safe"

def run(mode: Mode) -> int:
    match mode:
        case Mode.FAST: return 1
        case Mode.SAFE: return 2
        case _: assert_never(mode)     # checker errors if a new Mode is added
```
