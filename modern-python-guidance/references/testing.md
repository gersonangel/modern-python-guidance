# Testing

## Approach: red → green → refactor, through the public interface

1. Write one failing test that describes a single behavior a caller cares about.
2. Write the minimum code to pass it.
3. Refactor with the tests green.
4. Repeat for the next behavior. Don't write all tests up front and then all code — tests written in bulk end up testing imagined behavior.

Why test public behavior: tests that reach into private functions or assert on call counts break on every refactor while still passing when behavior is broken. Ask "if I rewrote the internals completely, would this test still be valid?" If not, move it up a level.

## pytest conventions

- Files `tests/test_<module>.py`; functions `test_<behavior_in_words>`: `test_rejects_negative_quantity`.
- Plain `assert`; pytest rewrites it to show both sides. No `self.assertEqual`.
- Arrange / Act / Assert, one behavior per test, minimal setup visible in the test.
- Prefer real objects and in-memory fakes over mocks. Mock only at system boundaries you don't own (network, clock, email, payment) — and prefer a tiny fake class implementing the `Protocol` over `MagicMock`.
- `--strict-markers` and `filterwarnings = error` so typos and deprecations fail loudly.

```python
import pytest
from myproj.pricing import total, InvalidQuantity

def test_total_sums_line_items():
    assert total([("apple", 2, 1.5), ("pear", 1, 2.0)]) == 5.0

def test_rejects_negative_quantity():
    with pytest.raises(InvalidQuantity, match="negative"):
        total([("apple", -1, 1.5)])

@pytest.mark.parametrize(
    ("qty", "expected"),
    [(0, 0.0), (1, 1.5), (10, 15.0)],
    ids=["zero", "one", "many"],
)
def test_total_scales_with_quantity(qty, expected):
    assert total([("apple", qty, 1.5)]) == expected
```

## Fixtures

```python
@pytest.fixture
def repo(tmp_path):                 # tmp_path (pathlib) over legacy tmpdir
    return SqliteRepo(tmp_path / "test.db")

@pytest.fixture
def client(app):                    # yield fixtures clean up after the test
    with TestClient(app) as c:
        yield c
```

- Default scope is function; widen (`session`) only for genuinely expensive, read-only resources.
- Put shared fixtures in `conftest.py`; avoid autouse unless it's truly universal (e.g., freeze env vars).
- `monkeypatch` for env vars / attributes / `chdir`; `caplog`, `capsys`, `tmp_path` come built in.

## Time, randomness, I/O

- Inject the clock (`now: Callable[[], datetime]`) or use `time-machine`/`freezegun` rather than sleeping or racing.
- Seed or inject randomness. Never `time.sleep` to wait for something — poll with a timeout or use an event.
- HTTP: `respx` (httpx) / `responses` (requests) or a local fake server; no real network in unit tests.
- DB: real engine against SQLite or a throwaway container (testcontainers) beats mocking the ORM.

## Async

Use `pytest-asyncio` (mode `auto`) or `anyio`'s pytest plugin:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
```

```python
async def test_fetch_retries_on_timeout(fake_http):
    result = await fetch("https://x", http=fake_http)
    assert result.attempts == 3
```

## Property-based tests (Hypothesis)

Good for parsers, serializers, math, anything with an invariant ("decode(encode(x)) == x", "sorted output is ordered"):

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sort_is_idempotent(xs):
    assert sorted(sorted(xs)) == sorted(xs)
```

## Coverage

`pytest --cov=myproj --cov-branch --cov-report=term-missing`. Use it to find *untested behavior*, not as a target number — 100% coverage with weak assertions proves little. Report coverage as what it is.

## When a test fails

Don't weaken the assertion or add a retry first. Determine whether the test, the code, or the environment is wrong (see `debugging.md`). Flaky tests are bugs: find the shared state, ordering, or timing dependency; quarantining without an owner is just deleting the test slowly.
