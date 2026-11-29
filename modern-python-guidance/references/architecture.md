# Architecture and design patterns

Use this when the task is about how code is organized: structuring a growing app, splitting a large module, choosing layers, deciding whether a pattern is worth it. For a small edit, skip it.

The guiding rule: **add structure only when you can name the pain it removes.** Python rewards flat, readable modules; most layering and pattern vocabulary imported from Java/C# adds ceremony without benefit. Start simple, and split when a concrete problem appears (a file nobody can navigate, logic that can't be tested without a database, two features that keep breaking each other).

## How much structure fits

| Size / kind | Structure |
|---|---|
| One-off script | One file, functions, `if __name__ == "__main__": main()`. No classes unless they hold state. |
| Small CLI or tool (< ~500 lines) | One package, 2-4 modules: parsing/CLI, core logic, I/O. Core logic importable and testable without the CLI. |
| Library | Public API small and explicit (`__all__`, re-exports in `__init__.py`); internals in `_private` modules; `py.typed`; no import-time side effects. |
| App or service | Layers below. Split by **feature** first, by layer inside each feature once a feature grows. |
| Several teams / several deployables | Separate packages with explicit contracts (typed interfaces, versioned schemas). Only when a real team or deployment boundary exists. |

## Functional core, imperative shell

The most useful structure in Python, and the default for anything with I/O:

- **Core**: pure functions and plain data (dataclasses). Take values in, return values out. No network, no clock, no database, no globals. Trivial to test.
- **Shell**: thin code at the edges (CLI, HTTP route, queue consumer, scheduler) that reads input, calls the core, and performs the effects.

```python
# core: pure
def apply_discount(order: Order, rules: Sequence[Rule]) -> Order: ...

# shell: effects
def checkout(order_id: int, repo: OrderRepo, now: Callable[[], datetime]) -> None:
    order = repo.get(order_id)
    repo.save(apply_discount(order, load_rules(now())))
```

## Layers and dependency direction

For services with persistence, three layers are usually enough:

```
api / cli  (HTTP routes, argument parsing)      -> translates the outside world to calls
service    (use cases, business rules)          -> pure-ish logic + orchestration
repository (database, external APIs, files)     -> the only code that knows about the storage
```

Rules that make it work:

1. **Dependencies point inward**: routes import services, services import repository *interfaces*. The service never imports FastAPI, SQLAlchemy sessions or `requests`.
2. **Define the interface where it is used** (in the service module) as a `Protocol`; implement it in the infrastructure module. No inheritance needed.
3. **Pass dependencies in** (constructor or function arguments, or the framework's dependency injection). Do not reach for module-level singletons or `import db` inside business logic.
4. **Data crossing a boundary is typed and validated once** (Pydantic at HTTP/env/file edges), then plain dataclasses inside.

```python
from typing import Protocol

class TaskRepo(Protocol):
    def get(self, task_id: int) -> Task | None: ...
    def add(self, task: Task) -> Task: ...

class TaskService:
    def __init__(self, repo: TaskRepo, clock: Callable[[], datetime]) -> None:
        self._repo, self._clock = repo, clock

    def complete(self, task_id: int) -> Task:
        task = self._repo.get(task_id)
        if task is None:
            raise TaskNotFound(task_id)
        return self._repo.add(replace(task, completed_at=self._clock()))
```

In tests, pass a tiny in-memory class that satisfies `TaskRepo`; no mocking library needed.

## Folder layout for an app that grew

```
src/myapp/
  config.py            # one typed Settings object
  orders/              # feature
    models.py          # dataclasses / domain types
    service.py         # use cases
    repository.py      # Protocol + SQL implementation
    api.py             # routes
  billing/
  shared/              # truly cross-cutting only (logging setup, errors); keep small
  main.py              # builds the app, wires dependencies (composition root)
```

- **Composition root**: one place (`main.py` / `create_app()`) constructs concrete objects and wires them. Everything else receives dependencies.
- **Features depend on `shared`, not on each other.** If `orders` imports `billing` and `billing` imports `orders`, extract the common piece or pass a function/Protocol.
- Circular imports are a design signal, not a typing problem: move the shared type to a lower module, or invert the dependency with a `Protocol`. Avoid fixing them with imports inside functions unless the cost is deliberate.

## Domain modeling

Worth doing when the business rules are the hard part (pricing, scheduling, permissions, state machines); skip it for CRUD.

- Name things in the user's language and use the same words in code, tests and docs. Keep a short glossary if terms are easy to confuse.
- **Value objects**: `@dataclass(frozen=True, slots=True)` with validation in `__post_init__` (`Money`, `EmailAddress`, `DateRange`). Equal by value, immutable. Use `NewType` for cheap distinction between ids.
- **Entities**: have identity and change over time; keep the rules that protect their invariants as methods on the entity, not scattered in services.
- **States**: model with `StrEnum` plus an explicit transition function (and `assert_never` in `match`) instead of free-form strings and booleans; make illegal states unrepresentable (`Draft | Paid | Shipped` types rather than `status: str` plus nullable fields).
- Errors are part of the domain: define a small hierarchy (`class DomainError(Exception)`), raise specific subclasses, translate to HTTP/CLI codes at the shell.

## Classic patterns, the Python way

| Pattern | In Python usually... |
|---|---|
| Strategy | A function argument (`key=`, `Callable`) or a `Protocol`. No class hierarchy needed. |
| Factory / Builder | A function, a `classmethod`, or `dataclass` defaults/`kw_only`. Builders are rare. |
| Singleton | A module-level object, or better: create once in the composition root and pass it. |
| Observer / events | A list of callables, or a small typed event bus; `asyncio.Queue` for async. |
| Decorator | Python decorators (`functools.wraps`); `contextlib.contextmanager` for setup/teardown. |
| Template method | Pass the varying step as a function instead of subclassing. |
| Adapter / Facade | A thin module or class wrapping a third-party library so the rest of the code does not import it directly. Worth it for libraries you may replace or must fake in tests. |
| Repository | `Protocol` + implementation. Useful once you have real persistence to isolate; overkill for a script. |
| Unit of Work | A context manager that wraps a transaction (`with uow:`). Use when one use case touches several repositories. |
| Dependency injection | Constructor/function arguments. A DI container library is rarely needed; the framework's `Depends` is enough. |
| Abstract base class | Prefer `Protocol` for "what I need". Use an ABC when you share real implementation or must enforce registration. |
| Inheritance for reuse | Prefer composition. Inherit mainly for genuine "is-a" and framework base classes (`Enum`, `Exception`, `BaseModel`). |

## Warning signs

Over-engineering:
- An interface with exactly one implementation and no test double or foreseeable second one.
- `AbstractFactoryManagerProvider`-style names; classes with only `__init__` and one method (use a function).
- Layers that only forward calls to the layer below.
- Configuration for flexibility nobody has asked for.

Tangled code:
- A function you cannot test without a running database or network.
- Business rules inside route handlers or in SQL strings.
- The same dict shape passed around and re-parsed in several places (give it a type).
- Modules that import each other, `utils.py` / `helpers.py` that keeps growing, god classes (`Manager`, `Handler`, `Processor`) with unrelated methods.
- Global mutable state, or logic that depends on import order.

When you see these, propose the smallest refactor that removes the pain (extract a pure function, introduce one `Protocol`, move a rule out of the route), and do it behind existing tests. Do not redesign the whole project on a hunch; large rewrites without tests hide regressions.

## Refactoring a big file or module

1. Write characterization tests first (assert what it does today, bugs included) and **run them against the original, untouched code** before moving anything; a test that was never green on the old code proves nothing about it. A side-by-side run of old and new CLI is a good extra check, not a replacement. Without tests, only do mechanical moves.
2. Identify seams: pure logic vs. I/O, then groups of functions that change together.
3. Extract pure logic first (cheapest to test), then isolate I/O behind one `Protocol`.
4. Move in small steps, keep tests green after each, one commit per step.
5. Update imports and re-export from the old location temporarily if other code depends on it, then remove the shim.
6. Run the gate (`scripts/gate.py --full`) after each step.

## Recording decisions (ADR)

Write a short ADR (Architecture Decision Record) when a choice is costly to reverse or likely to be re-argued: framework, database, sync vs async, monolith vs services, a boundary between modules. Keep it to half a page in `docs/adr/NNNN-title.md`:

```
# 0003 Use SQLite for the first release
Status: accepted (2026-11-29)
Context: what forces the decision, constraints, who is affected.
Decision: what we chose, in one or two sentences.
Alternatives considered: each with why it was not chosen.
Consequences: what gets easier, what gets harder, when we would revisit.
```

Do not invent ADRs for trivial choices, and do not write one for the user without their input on the context; propose the draft and ask them to confirm the reasoning.
