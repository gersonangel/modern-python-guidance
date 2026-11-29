---
name: modern-python-guidance
description: >-
  Use this skill for ANY task where the deliverable is Python code or a Python project, in English
  or Spanish: writing scripts or apps, setting up or migrating a project (pyproject, uv, poetry,
  lockfiles, CI, ruff, pyright/mypy), reviewing or fixing a module (security issues like SQL built
  by string formatting, weak password hashing, unsafe YAML loading), debugging pytest/test
  failures, speeding up slow pandas/data code, adding types or tests, and modernizing legacy code
  (setup.py, requirements.txt, unittest, typing.List, datetime.utcnow). Applies even when the user
  doesn't ask for "best practices" and even if they mention an older Python version or a toolchain
  they already use. Consult it before writing or editing Python, and run its ruff/type/pytest
  quality gate afterward. Do not use it for non-Python languages, shell scripts, spreadsheets, or
  installing Python itself.
---

# Modern Python Guidance

Models tend to write the Python that dominated their training data: `typing.List`, `os.path`, `setup.py`, `requirements.txt`, `datetime.utcnow()`, bare `except:`, `unittest`. That code still runs, but it is a worse default than what the language and tooling offer today. This skill steers you to the current baseline, and then **proves** the result with a gate instead of claiming it works.

Reply in the user's language; code, identifiers and commit messages stay in English unless the project does otherwise.

## Workflow

1. **Detect before deciding.** Read `pyproject.toml`, `.python-version`, CI config, lockfile, existing lint/type config. The project's established conventions beat this skill's defaults — never rewrite a working toolchain (poetry, mypy, black) just because a newer one exists. Mention the option; don't impose it.
2. **Pin the target.** Use the project's `requires-python`. For a new project default to `>=3.12`. Only use features available at that floor (the table in `references/modern-vs-legacy.md` lists the minimum version of each).
3. **Clarify when the request is under-specified.** For anything bigger than a small edit, ask the 1–3 questions whose answers change the design (sync vs async, library vs app, who calls it, data size, deployment). Give a recommended answer with each so the user can reply "ok". Skip this for small, well-defined changes.
4. **Tests come before the change.** For new behavior, write the failing test first (red → green → refactor), through the public interface, not private helpers. For a refactor or modernization of existing code, first write characterization tests that pin what the code does today and run them against the *original* untouched code, then change the code and keep them green. Comparing old and new output by hand is a useful extra check but not a substitute: it is not repeatable, so the next change can silently break it. If the code can't be tested as it stands (global connection, clock or network in the logic), make the smallest mechanical change that lets you test it, and say so. See `references/testing.md`.
5. **Implement** using the rules below, pulling in the matching reference file only when the task touches that area.
6. **Verify with the gate** (`scripts/gate.py`) and report what it actually observed. See "Verification and honest reporting".

## Core rules (apply to every task)

- **Types are part of the code.** Annotate all public functions. Use built-in generics and unions (`list[int]`, `dict[str, X]`, `X | None`), `collections.abc` for parameters (`Sequence`, `Mapping`, `Iterable`), PEP 695 syntax on 3.12+ (`def first[T](xs: Sequence[T]) -> T`, `type UserId = int`). No `Any` unless justified in a comment; prefer `object`, `Protocol`, or `TypeVar`.
- **Model data explicitly.** Internal value objects → `@dataclass(frozen=True, slots=True)`. Data crossing a boundary (HTTP, files, env, DB rows) → Pydantic v2 models, validated once at the edge; inside the core pass typed objects, not dicts.
- **Standard library first.** `pathlib` not `os.path`; f-strings; `tomllib`, `zoneinfo`, `enum.StrEnum`, `functools.cache`, `itertools.batched`, `contextlib`, `argparse`/`typer` for CLIs. Add a dependency only when it earns its weight (see `references/security-and-deps.md`).
- **Errors are specific and loud.** Catch the narrowest exception, never bare `except:` or silent `except Exception: pass`. Raise domain exceptions with context, chain with `raise ... from err`. Use `ExceptionGroup`/`except*` only with `asyncio.TaskGroup`.
- **Resources via context managers**; always `encoding="utf-8"` when opening text files; `subprocess.run([...], check=True, capture_output=True, text=True)` with a list, never `shell=True` on interpolated input.
- **Time is timezone-aware UTC**: `datetime.now(UTC)`, never `utcnow()` / naive datetimes.
- **Logging, not print**, in anything that isn't a throwaway script: `logger = logging.getLogger(__name__)`, lazy args (`logger.info("loaded %s", n)`), configure handlers once at the entry point.
- **No mutable defaults, no import-time side effects**, no global state that tests can't reset. Pass dependencies in.
- **Small, flat, boring.** Early returns over nesting, functions that do one thing, no speculative abstraction; add layers or patterns only to remove a pain you can name (see `references/architecture.md`). Use `match` for structural dispatch, not for every if/elif.
- **Comments say why**, not what. Docstrings on public API in a single consistent style (Google or NumPy — follow the repo).

## Which reference to read

Read only what the task needs — each file is self-contained.

| Task touches… | Read |
|---|---|
| Unsure if a pattern is outdated; migrating legacy code | `references/modern-vs-legacy.md` |
| New project, pyproject, uv, ruff, pyright, CI, pre-commit | `references/project-setup.md` |
| Type hints, dataclasses, Pydantic, protocols, generics | `references/typing-and-data.md` |
| Writing or fixing tests, fixtures, mocking, property tests | `references/testing.md` |
| `async`/`await`, concurrency, threads vs processes, profiling | `references/async-and-performance.md` |
| HTTP APIs, FastAPI, httpx, databases, settings/config | `references/web-and-services.md` |
| Adding a dependency, secrets, input handling, subprocess, SQL, deserialization | `references/security-and-deps.md` |
| Structuring or splitting an app/module, layers, design patterns, domain modeling, circular imports, refactoring a big file, ADRs | `references/architecture.md` |
| A bug you can't explain yet | `references/debugging.md` |

## Verification and honest reporting

Run the gate from the project root after changes:

```
python <skill-dir>/scripts/gate.py            # fast: ruff + type checker
python <skill-dir>/scripts/gate.py --full     # also runs pytest
python <skill-dir>/scripts/gate.py --json     # machine-readable result
```

It auto-detects `uv`, `ruff` or `black`, `pyright`/`mypy`, `pytest` and the project's own config (a project that uses black without ruff is checked with black, never forced onto ruff), runs each as a subprocess with a timeout, and prints one status per check: `pass`, `fail`, `skipped` (tool missing/not configured) or `error` (timeout, crash). Exit code is `0` only if nothing failed or errored.

How to report, and why it matters:
- **Say what ran and what didn't.** `skipped` and `error` are *not* passes. A green gate with pytest skipped means "lint and types are clean", not "it works".
- **A pass is evidence, not proof.** Don't claim correctness, security, or merge-readiness from lint/type/test results alone.
- **Quote the first few findings** (file, line, message) when something fails, then fix root causes. Do not silence with `# type: ignore`, `# noqa` or by loosening config unless you explain the specific reason in the code.
- **Don't install tools into the user's environment without asking.** If `ruff` or `pyright` is missing, tell the user and offer `uv add --dev ruff pyright` (or `uvx ruff check .` for a zero-install run).
- **Auto-fix is opt-in and reviewable.** `ruff check --fix` / `ruff format` touch many files; run them on a clean tree and show the diff summary.

## When you are unsure about an API

Library APIs change between versions. If you are not certain a function, parameter or deprecation exists in the project's pinned version, check `uv pip show <pkg>` / the installed source / `python -c "help(...)"` / official docs rather than guessing. Say so if you couldn't verify.
