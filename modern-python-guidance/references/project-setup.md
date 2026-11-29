# Project setup

Use this for new projects, or when the user asks to modernize an existing one. For an existing project, extend what is there instead of replacing it.

## Layout

```
myproj/
├── pyproject.toml
├── uv.lock                # commit it (applications and libraries both)
├── .python-version
├── src/myproj/
│   ├── __init__.py
│   ├── py.typed           # libraries: ship type information
│   └── ...
└── tests/
    ├── conftest.py
    └── test_*.py
```

The `src/` layout stops tests from importing the working tree by accident, so they exercise the installed package. Single-file scripts don't need any of this — use PEP 723 inline metadata instead (below).

## Commands (uv)

```
uv init --package myproj        # or: uv init --lib / --app
uv add httpx pydantic           # runtime deps
uv add --dev pytest ruff pyright
uv sync                         # create/update .venv from the lockfile
uv run pytest                   # run inside the project env, no activation needed
uv run ruff check . && uv run ruff format .
uv lock --upgrade-package httpx # targeted upgrade
uvx ruff check .                # run a tool without adding it
```

Single-file script with dependencies (PEP 723) — runnable with `uv run script.py`:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx"]
# ///
```

## pyproject.toml baseline

```toml
[project]
name = "myproj"
version = "0.1.0"
description = "..."
readme = "README.md"
requires-python = ">=3.12"
license = "MIT"                      # SPDX expression (PEP 639)
dependencies = []                    # lower bounds only; the lockfile pins exact versions

[project.scripts]
myproj = "myproj.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov", "ruff", "pyright"]

[build-system]
requires = ["hatchling"]             # or "uv_build"; match what `uv init` generated
build-backend = "hatchling.build"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = [
  "E", "F", "W",   # pycodestyle, pyflakes
  "I",             # isort
  "UP",            # pyupgrade: flags legacy syntax automatically
  "B",             # bugbear
  "SIM",           # simplifications
  "C4",            # comprehensions
  "PTH",           # pathlib over os.path
  "RET", "RUF",
  "S",             # bandit-style security checks
  "ASYNC",         # blocking calls in async code
  "DTZ",           # naive datetimes
  "T20",           # leftover print()
  "PT",            # pytest style
]
ignore = []

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]                # assert is the point of tests

[tool.pyright]
include = ["src", "tests"]
typeCheckingMode = "strict"          # start "standard" on a legacy codebase and ratchet up
pythonVersion = "3.12"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers --strict-config"
filterwarnings = ["error"]           # warnings are future bugs; relax per-warning if needed
```

Why these choices: ruff's `UP` and `PTH` rules mechanically flag the legacy patterns listed in `modern-vs-legacy.md`, so the toolchain keeps enforcing modernity after you leave. `strict` typing and `filterwarnings = error` are cheap on day one and painful to retrofit.

On a legacy codebase, enabling everything at once produces thousands of findings. Enable rule families one at a time, fix or baseline (`ruff check --add-noqa` only with user agreement), and ratchet.

## CI (GitHub Actions example)

```yaml
jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix: { python: ["3.12", "3.13"] }
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
        with: { python-version: "${{ matrix.python }}" }
      - run: uv sync --locked
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run pyright
      - run: uv run pytest
```

Pin third-party actions to a commit SHA in security-sensitive repos. Verify action versions are current before copying.

## Pre-commit (optional)

Only add if the team uses it. `ruff-pre-commit` hooks (`ruff-check --fix`, `ruff-format`) keep formatting out of review.
