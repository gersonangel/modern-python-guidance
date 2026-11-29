#!/usr/bin/env python3
"""Deterministic quality gate: ruff (lint + format check), type checker, pytest.

Run from the project root. Standard library only; installs nothing.

    python gate.py            # ruff + type checker
    python gate.py --full     # also pytest
    python gate.py --json     # machine-readable output
    python gate.py --root DIR --timeout 300

Each check ends as one of: pass | fail | skipped | error.
`skipped` (tool missing / not configured) and `error` (timeout, crash) are NOT passes.
Exit code: 0 if no check failed or errored, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

MAX_OUTPUT = 4000  # chars of tool output kept per check


@dataclass
class Check:
    name: str
    status: str  # pass | fail | skipped | error
    command: list[str] = field(default_factory=list)
    detail: str = ""


def read_pyproject(root: Path) -> dict:
    path = root / "pyproject.toml"
    if not path.is_file():
        return {}
    try:
        import tomllib

        return tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception:  # unreadable config shouldn't crash the gate
        return {}


def runner_prefix(root: Path) -> list[str]:
    """Run tools inside the project env when it is managed by uv."""
    if shutil.which("uv") and (root / "uv.lock").is_file():
        return ["uv", "run", "--quiet"]
    return []


def tool_available(prefix: list[str], tool: str, root: Path) -> bool:
    if prefix:  # uv run resolves the project env; probe it
        probe = subprocess.run(
            [*prefix, tool, "--version"], cwd=root, capture_output=True, text=True, timeout=60
        )
        return probe.returncode == 0
    return shutil.which(tool) is not None


def run(name: str, cmd: list[str], root: Path, timeout: int) -> Check:
    try:
        proc = subprocess.run(
            cmd, cwd=root, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return Check(name, "error", cmd, f"timed out after {timeout}s")
    except OSError as exc:
        return Check(name, "error", cmd, f"could not start: {exc}")
    out = (proc.stdout + proc.stderr).strip()
    if len(out) > MAX_OUTPUT:
        out = out[:MAX_OUTPUT] + "\n... (truncated)"
    # pytest exit 5 = no tests collected: not a pass.
    if name == "pytest" and proc.returncode == 5:
        return Check(name, "skipped", cmd, "no tests collected")
    return Check(name, "pass" if proc.returncode == 0 else "fail", cmd, out)


def skipped(name: str, why: str) -> Check:
    return Check(name, "skipped", [], why)


def pick_type_checker(cfg: dict, root: Path) -> str | None:
    tool = cfg.get("tool", {})
    if "pyright" in tool or (root / "pyrightconfig.json").is_file():
        return "pyright"
    if "mypy" in tool or (root / "mypy.ini").is_file() or (root / ".mypy.ini").is_file():
        return "mypy"
    return "pyright" if shutil.which("pyright") else "mypy" if shutil.which("mypy") else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--full", action="store_true", help="also run pytest")
    ap.add_argument("--json", action="store_true", help="print JSON result")
    ap.add_argument("--root", default=".", help="project root (default: cwd)")
    ap.add_argument("--timeout", type=int, default=300, help="seconds per check")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    cfg = read_pyproject(root)
    prefix = runner_prefix(root)
    checks: list[Check] = []

    tools = cfg.get("tool", {})
    ruff_configured = "ruff" in tools or any((root / n).is_file() for n in ("ruff.toml", ".ruff.toml"))
    uses_black = "black" in tools and not ruff_configured

    if uses_black:
        # The project already formats with black; respect it instead of imposing ruff.
        if tool_available(prefix, "black", root):
            checks.append(run("black-check", [*prefix, "black", "--check", "."], root, args.timeout))
        else:
            checks.append(skipped("black-check", "project uses black but it is not available"))
        checks.append(skipped("ruff-lint", "project does not configure ruff (uses black); not imposed"))
    elif tool_available(prefix, "ruff", root):
        checks.append(run("ruff-lint", [*prefix, "ruff", "check", "--no-cache", "."], root, args.timeout))
        checks.append(run("ruff-format", [*prefix, "ruff", "format", "--check", "--no-cache", "."], root, args.timeout))
    else:
        checks.append(skipped("ruff-lint", "ruff not available (suggest: uv add --dev ruff)"))
        checks.append(skipped("ruff-format", "ruff not available"))

    checker = pick_type_checker(cfg, root)
    if checker and tool_available(prefix, checker, root):
        cmd = [*prefix, checker] + (["."] if checker == "mypy" else [])
        checks.append(run(f"types-{checker}", cmd, root, args.timeout))
    else:
        checks.append(skipped("types", "no type checker available (suggest: uv add --dev pyright)"))

    if args.full:
        if tool_available(prefix, "pytest", root):
            checks.append(run("pytest", [*prefix, "pytest", "-q", "-p", "no:cacheprovider"], root, args.timeout))
        else:
            checks.append(skipped("pytest", "pytest not available (suggest: uv add --dev pytest)"))
    else:
        checks.append(skipped("pytest", "not requested (use --full)"))

    failed = any(c.status in ("fail", "error") for c in checks)
    overall = "fail" if failed else ("pass" if all(c.status == "pass" for c in checks) else "partial")

    if args.json:
        print(json.dumps({"status": overall, "root": str(root), "checks": [asdict(c) for c in checks]}, indent=2))
    else:
        print(f"gate: {overall}   ({root})")
        for c in checks:
            print(f"  [{c.status:7}] {c.name}" + (f" - {c.detail.splitlines()[0]}" if c.status in ("skipped",) and c.detail else ""))
        for c in checks:
            if c.status in ("fail", "error") and c.detail:
                print(f"\n--- {c.name} ({' '.join(c.command)}) ---\n{c.detail}")
        if overall == "partial":
            print("\nnote: 'partial' = nothing failed, but some checks were skipped; not a full pass.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
