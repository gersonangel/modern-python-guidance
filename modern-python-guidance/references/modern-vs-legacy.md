# Modern vs. legacy Python

Replace the left column when you write new code. In existing code, migrate only what you are already touching (small diffs review better) unless asked for a modernization pass. "Min" is the Python version where the modern form is available.

## Language & stdlib

| Legacy | Modern | Min | Note |
|---|---|---|---|
| `from typing import List, Dict, Tuple, Set, Optional, Union` | `list[int]`, `dict[str, int]`, `tuple[int, ...]`, `X \| None`, `A \| B` | 3.10 | `typing.List` etc. are deprecated aliases |
| `from typing import Callable, Iterable, Mapping, Sequence` | `from collections.abc import ...` | 3.9 | |
| `T = TypeVar("T")` + `Generic[T]` | `class Box[T]:` / `def f[T](x: T) -> T:` | 3.12 | |
| `X = Union[int, str]` / `TypeAlias` | `type X = int \| str` | 3.12 | |
| `return "Foo"` quoted forward refs | plain annotation | 3.14 | 3.14 evaluates annotations lazily (PEP 649); before that, `from __future__ import annotations` |
| `def __init__(self) -> "Foo"` returning self | `-> Self` (`typing.Self`) | 3.11 | |
| overriding without marking | `@typing.override` | 3.12 | catches renames |
| `NamedTuple`/plain classes with `__init__` boilerplate | `@dataclass(frozen=True, slots=True, kw_only=True)` | 3.10 | |
| `class Color(str, Enum)` | `enum.StrEnum` | 3.11 | |
| `os.path.join`, `os.listdir`, `open(os.path...)` | `pathlib.Path` (`/`, `.read_text(encoding="utf-8")`, `.glob`, `.walk()`) | 3.12 for `walk` | |
| `"%s" % x`, `"{}".format(x)` | f-strings (`f"{x!r:>10}"`, `f"{x=}"` for debugging) | 3.8 | keep `%s` lazy args inside `logging` calls |
| `if/elif` chains on shape/type of data | `match` / `case` | 3.10 | only where it reads better |
| `try/finally` for cleanup | `with` / `contextlib.contextmanager` / `ExitStack` | | |
| bare `except:` / `except Exception: pass` | narrow exceptions, `contextlib.suppress(X)` when deliberate | | |
| several unrelated errors collected by hand | `ExceptionGroup` + `except*` | 3.11 | |
| `datetime.utcnow()`, `utcfromtimestamp()` | `datetime.now(UTC)`, `fromtimestamp(ts, UTC)` | 3.11 for `UTC` | `utcnow` deprecated in 3.12 |
| `pytz` | `zoneinfo.ZoneInfo("Europe/Madrid")` | 3.9 | may need `tzdata` on Windows |
| `toml` / `tomli` package | `tomllib` (read-only) | 3.11 | |
| `lru_cache(maxsize=None)` | `functools.cache` | 3.9 | |
| manual chunking loops | `itertools.batched(it, n)` | 3.12 | |
| `zip(a, b)` silently truncating | `zip(a, b, strict=True)` | 3.10 | |
| `sorted(x, key=lambda ...)` for simple attr | `operator.attrgetter` / keep lambda if clearer | | don't golf |
| `collections.OrderedDict` for order | plain `dict` | 3.7 | keep `OrderedDict` only for `move_to_end` / order-sensitive equality |
| `str.startswith(a) or str.startswith(b)` | `str.startswith((a, b))` | | |
| `x if x is not None else y` | `x if x is not None else y` (don't use `or` for falsy-valid values like `0`/`""`) | | |
| `random` for tokens/passwords | `secrets` | | security |
| `hashlib.md5/sha1` for security | `hashlib.sha256`+, `hmac`, argon2/bcrypt via library for passwords | | |
| `open(path)` with no encoding | `open(path, encoding="utf-8")` | | UTF-8 default only arrives in 3.15; be explicit |
| `pkg_resources`, `distutils` (removed 3.12) | `importlib.metadata`, `importlib.resources`, `packaging` | 3.9 | |
| `asyncio.get_event_loop().run_until_complete` | `asyncio.run(main())` | 3.7 | |
| `asyncio.gather` w/ manual cancel handling | `async with asyncio.TaskGroup() as tg` | 3.11 | structured concurrency |
| `asyncio.wait_for` wrappers | `async with asyncio.timeout(5)` | 3.11 | |
| `threading` + queues for CPU-bound work | `concurrent.futures.ProcessPoolExecutor` or free-threaded build (3.14, opt-in) | | see async reference |
| `print()` debugging in services | `logging` / `breakpoint()` | | |
| `assert` for runtime validation | explicit `raise ValueError(...)` | | `assert` is stripped with `-O` |

## Tooling & packaging

| Legacy | Modern | Note |
|---|---|---|
| `setup.py` / `setup.cfg` / `MANIFEST.in` | `pyproject.toml` (PEP 621) + build backend (`hatchling`, `uv_build`, `setuptools`) | |
| `requirements.txt` + `pip install` + `venv` by hand | `uv` (`uv init`, `uv add`, `uv sync`, `uv run`) with a committed `uv.lock` | keep Poetry/PDM if the project already uses them |
| `requirements-dev.txt` | `[dependency-groups] dev = [...]` (PEP 735) | `uv add --dev` writes it |
| `pip install -e .` for dev | `uv sync` (project installed editable by default) | |
| `black` + `isort` + `flake8` + `pyupgrade` + `pylint` subsets | `ruff format` + `ruff check` (one tool, one config) | keep existing if team uses them |
| `mypy` only | `pyright` or `mypy --strict`; pick one per project | `ty`/`pyrefly` are promising but newer — don't introduce unasked |
| `unittest` / `nose` | `pytest` | keep unittest-style tests that already exist |
| `tox` for env matrix | `uv run --python 3.x pytest` / `nox` / CI matrix | |
| `python -m pip` global installs | per-project env; `uvx tool` / `pipx` for CLIs | |
| `argparse` boilerplate for big CLIs | `typer` or `click` (argparse is fine for small scripts) | |
| `requests` in async code | `httpx.AsyncClient` (or `aiohttp`) | `requests` is fine in sync scripts |
| `Pydantic v1` (`@validator`, `.dict()`, `class Config`) | v2 (`@field_validator`, `model_dump()`, `model_validate()`, `ConfigDict`) | |
| `SQLAlchemy 1.x` `Query` API | 2.0 style: `select()`, `Session.execute/scalars`, `Mapped[...]`/`mapped_column` | |
| `flask` + hand validation for new APIs | FastAPI + Pydantic (if team is open to it); keep Flask/Django where they exist | |
| `.env` read by hand with `os.environ[...]` all over | one `pydantic-settings` `BaseSettings` object | |
| `logging.basicConfig` sprinkled in modules | configure once at entry point; `structlog` or JSON formatter for services | |

## Python 3.13 / 3.14 things worth knowing (use only if the floor allows)

- 3.13: better REPL, experimental free-threaded build and JIT (both opt-in, off by default), `warnings.deprecated` decorator (also `typing_extensions.deprecated`), `copy.replace`.
- 3.14: deferred evaluation of annotations (PEP 649/749), template strings `t"..."` (PEP 750 — for safe SQL/HTML building by libraries, not a replacement for f-strings), `compression.zstd`, `concurrent.interpreters`, official free-threaded support, `except A, B:` without parentheses (PEP 758), improved error messages.
- Check the current stable release and each dependency's wheel support before raising the floor; libraries lag the language by months.
