---
applyTo: "**/*.py"
---

## Python

Before writing, editing, reviewing or refactoring any Python code, invoke the
`modern-python-guidance` skill and follow it. After changing code, run its
`scripts/gate.py` (add `--full` to include pytest) and report what actually ran;
a skipped or errored check is not a pass.
