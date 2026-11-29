# modern-python-guidance

Skill for Claude Code that steers Python work toward the current idioms and tooling (3.12+), and verifies the result with a deterministic gate (ruff or black, pyright or mypy, pytest) instead of just claiming it works.

Contents of `modern-python-guidance/`: `SKILL.md` (workflow and core rules), `references/` (9 topic files loaded on demand), `scripts/gate.py` (stdlib-only quality gate), `evals/` (test cases).

## Install

Copy the folder `modern-python-guidance/` (without `evals/` if you prefer) to one of:

- all projects: `%USERPROFILE%\.claude\skills\modern-python-guidance\`
- one project: `<project>\.claude\skills\modern-python-guidance\`

You can then call it explicitly with `/modern-python-guidance`.

## Make it fire reliably

Measured with `claude -p` on 10 realistic Python requests, the skill triggered on its own in roughly 7-20% of them, even with the best description tried. Claude tends to answer Python tasks directly instead of consulting a skill. To apply it consistently, add this to your `CLAUDE.md` (user-level `~/.claude/CLAUDE.md` for every project, or the project's own):

```markdown
## Python

Before writing, editing, reviewing or refactoring any Python code, invoke the
`modern-python-guidance` skill and follow it. After changing code, run its
`scripts/gate.py` (add `--full` to include pytest) and report what actually ran;
a skipped or errored check is not a pass.
```

Keep it short on purpose: the skill already holds the details.

## What the evals showed (Nov 2026)

7 test cases, each run once with and once without the skill, scored on 7-8 verifiable assertions per case. Code quality was equivalent in almost every case; the baseline model already writes modern Python for these tasks. The skill's measurable effect is process: it runs the gate, type-checks in strict mode, writes more tests, and states what was and was not verified, at roughly +25-80% time and tokens. The raw run outputs are kept locally and are not part of this repository.

Known limits: one run per configuration, so small differences are noise; the trigger tests needed a patched copy of skill-creator on Windows, because the stock `run_eval.py` uses `select()` on pipes, which fails there.

## License

[MIT](LICENSE)
