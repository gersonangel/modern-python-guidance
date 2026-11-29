# Async, concurrency and performance

## Pick the model by the bottleneck

| Workload | Use |
|---|---|
| Many concurrent network/disk waits (I/O-bound), async libs available | `asyncio` |
| I/O-bound but blocking libraries | `ThreadPoolExecutor` / `asyncio.to_thread` |
| CPU-bound pure Python | `ProcessPoolExecutor` / `multiprocessing`; or vectorize (NumPy/Polars) or a compiled lib |
| CPU-bound, threads wanted | free-threaded build (3.13 experimental, 3.14 supported, opt-in) — verify your deps support it |
| Simple sequential script | none — don't add concurrency you don't need |

Measure first (below). Concurrency adds failure modes; use it for a demonstrated bottleneck.

## asyncio patterns

```python
import asyncio, httpx

async def fetch_all(urls: list[str]) -> list[str]:
    async with httpx.AsyncClient(timeout=10) as client:      # one client, reused
        async with asyncio.TaskGroup() as tg:                 # structured concurrency
            tasks = [tg.create_task(client.get(u)) for u in urls]
    return [t.result().text for t in tasks]                   # reached only if all succeeded

async def with_deadline() -> None:
    async with asyncio.timeout(5):                            # replaces wait_for wrappers
        await slow()

if __name__ == "__main__":
    asyncio.run(main())                                       # single entry point
```

- `TaskGroup` cancels siblings when one fails and raises an `ExceptionGroup` — catch with `except*`. Bare `asyncio.create_task(...)` without keeping a reference lets the task be garbage-collected mid-flight; always store it or use a TaskGroup.
- **Never block the event loop**: no `time.sleep`, `requests.get`, sync DB drivers, or heavy CPU inside `async def`. Wrap with `await asyncio.to_thread(fn, ...)`. Ruff's `ASYNC` rules catch common cases.
- Bound concurrency with `asyncio.Semaphore(n)` when fanning out to an external service.
- Don't swallow `asyncio.CancelledError`; re-raise after cleanup.
- Pass timeouts explicitly to every network call. The default of "wait forever" is a production incident waiting.
- Use `async with` / `async for` for resources and streams; `asyncio.Queue` for producer/consumer.
- Mixing sync and async: expose one API per style or let the async one be primary; avoid `asyncio.run()` inside library functions.

## Threads and processes

```python
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

with ThreadPoolExecutor(max_workers=16) as pool:
    results = list(pool.map(download, urls))
```

- Processes need picklable arguments and a `if __name__ == "__main__":` guard (Windows/macOS spawn).
- Shared mutable state across threads needs a lock or, better, no sharing (queues, immutable data).

## Performance workflow

1. State the goal ("p95 < 200 ms", "process 1M rows in < 30 s"). Without one, stop at "clear and correct".
2. **Profile, don't guess.**
   - Whole program: `python -m cProfile -o out.prof script.py` then `snakeviz out.prof` or `pstats`.
   - Sampling, low overhead, can attach to a running process: `py-spy top --pid N` / `py-spy record -o flame.svg -- python app.py`.
   - Micro-benchmark: `python -m timeit -s "setup" "stmt"` or `pytest-benchmark`.
   - Memory: `tracemalloc`, `memray`.
3. Fix the biggest cost first: algorithm/data structure → I/O batching and caching → vectorization → compiled extensions → micro-optimizations.
4. Re-measure; keep the change only if the number moved.

Cheap wins that are usually correct:
- `set`/`dict` for membership instead of list scans; `collections.deque` for queues; `bisect` for sorted lookups.
- Generators and `itertools` for streaming large data instead of building lists.
- `"".join(parts)` instead of repeated `+=` in loops.
- Compile regexes used repeatedly (`re.compile`) or avoid regex for simple `str` methods.
- `functools.cache` for pure, repeatedly-called functions (watch unbounded growth → `lru_cache(maxsize=N)`).
- `__slots__` / `dataclass(slots=True)` for millions of small objects.
- Read files in streaming fashion; use `pathlib.Path.open()` iterators or `csv`/`orjson` for large inputs.
- Tabular data: Polars/DuckDB/NumPy instead of Python loops over rows.
- Move invariant work out of loops; push per-item DB/network calls into batches (avoid N+1).

Avoid: premature micro-optimization, caching without invalidation strategy, global singletons for speed, `eval`/tricks that obscure the code.
