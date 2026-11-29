# Debugging

Use this when something is broken and the cause isn't already obvious. The failure mode to avoid is guess-and-patch: changing code until the symptom disappears, which hides the cause and often adds a second bug.

## Loop

1. **Reproduce.** Get a deterministic, minimal repro: a failing test, a script, or a command. If you can't reproduce it, you can't claim you fixed it — gather more evidence (logs, versions, inputs, environment) instead of changing code.
2. **Read the error properly.** Start at the *bottom* of the traceback (the exception), then walk up to the first frame in your own code. For chained exceptions (`The above exception was the direct cause...`), the root is the first one. Python 3.11+ shows `ExceptionGroup`s as trees — read each branch.
3. **Form hypotheses, rank them, and test the cheapest first.** Write down what you expect to see if each hypothesis is true, then look. Bisect: halve the input, halve the code path, or `git bisect` across commits for regressions.
4. **Observe, don't assume.** Use the tools below to see actual values and types at the failing point.
5. **Write the failing test**, then fix the root cause, then confirm the test passes and the rest of the suite still does.
6. **Look for siblings.** The same mistake usually exists elsewhere (`rg` for the pattern).

## Tools

```
python -X dev script.py            # dev mode: extra warnings/resource checks
python -W error script.py          # turn warnings into errors
python -X faulthandler script.py   # dump traceback on crash/hang (also: faulthandler.dump_traceback_later)
python -m pdb -c continue script.py  # post-mortem on uncaught exception
breakpoint()                       # drop into debugger at that line (PYTHONBREAKPOINT=0 disables)
pytest -x --lf -vv --pdb           # stop at first failure, rerun last failed, drop into pdb
pytest -k name --tb=long -s        # one test, full traceback, show prints
py-spy dump --pid N                # where is a hung process right now?
```

- Logging with context beats prints: `logger.debug("state=%r", state)` stays in the code safely; remove throwaway `print`s before finishing.
- `repr()` / `%r` / `f"{x!r}"` shows the type-revealing form (`'1'` vs `1`, hidden whitespace).
- `reveal_type(x)` under pyright/mypy shows what the checker believes.

## Common Python causes to check first

- **Mutable default argument** (`def f(x=[])`) or shared class-level mutable attribute.
- **Late-binding closures** in loops (`lambda: i`) — bind with a default arg or `functools.partial`.
- **Iterators/generators exhausted** after one pass.
- **Mutating a collection while iterating** it.
- **Naive vs aware datetimes**; local time vs UTC; DST.
- **`is` vs `==`** for values (only use `is` for `None`/singletons).
- **Truthiness**: `if not x` treating `0`, `""`, `[]` as missing when only `None` should be.
- **Float equality / money**: use `decimal.Decimal` or integer cents; `math.isclose` for floats.
- **Import problems**: circular imports, shadowing stdlib names (`json.py`, `random.py`, `typing.py` in your tree), running a package file as a script instead of `-m package.module`, wrong interpreter/venv (`python -c "import sys; print(sys.executable)"`).
- **Encoding**: missing `encoding="utf-8"`, BOM, `bytes` vs `str`.
- **Async**: forgot `await` (you get a coroutine object and a "never awaited" warning), blocking call in the loop, task garbage-collected, cancelled swallowed.
- **Test pollution**: state leaking between tests (module globals, caches, env vars, singletons, DB rows); run the failing test alone, then with `-p no:randomly` / random order to compare.
- **Version drift**: lockfile out of sync, dependency upgraded (`uv pip list`, `uv tree`), different Python than CI.

## When stuck

State what you have verified, what you have ruled out, and what you'd try next, then ask the user for the specific missing piece (a full traceback, the exact input, the versions) rather than patching blindly. If your fix is "add a retry/sleep/try-except", you probably haven't found the cause yet.
