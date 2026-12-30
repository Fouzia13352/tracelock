"""Isolated temporary-directory test sandbox runner (MVP isolation layer)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run_repo_tests(
    repo_path: str | Path,
    overrides: dict[str, str] | None = None,
    timeout_seconds: int = 8,
) -> dict:
    """Copy repo into a clean temp dir, apply optional file overrides, and run unittest suite."""
    src_root = Path(repo_path).resolve()
    t0 = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="tracelock_sbx_") as tmp:
        sbx_root = Path(tmp) / src_root.name
        shutil.copytree(
            src_root,
            sbx_root,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules"),
        )

        # Apply mutated fault or student patch ONLY inside ephemeral sandbox
        if overrides:
            for rel_path, new_content in overrides.items():
                target = (sbx_root / rel_path).resolve()
                if not str(target).startswith(str(sbx_root.resolve())):
                    raise ValueError(f"Unsafe override path rejected: {rel_path}")
                target.write_text(new_content, encoding="utf-8")

        # Minimal sanitized environment (no ambient secrets forwarded into student repo execution)
        safe_env = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }

        cmd = [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(sbx_root),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=safe_env,
            )
            exit_code = proc.returncode
            stdout = proc.stdout
            stderr = proc.stderr
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            exit_code = -1
            stdout = exc.stdout or ""
            stderr = (exc.stderr or "") + f"\n[SANDBOX TIMEOUT after {timeout_seconds}s]"
            timed_out = True

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    combined = (stdout + "\n" + stderr).strip()

    # Parse unittest summary lines
    ran_match = re.search(r"Ran (\d+) test", combined)
    tests_run = int(ran_match.group(1)) if ran_match else 0

    failed_tests: list[str] = []
    for line in combined.splitlines():
        m = re.match(r"^(?:FAIL|ERROR):\s+(\S+)\s+\(", line)
        if m:
            failed_tests.append(m.group(1))
        elif line.endswith("... FAIL") or line.endswith("... ERROR"):
            failed_tests.append(line.split(" ")[0])

    # Deduplicate preserving order
    failed_tests = list(dict.fromkeys(failed_tests))
    passed = (exit_code == 0) and not timed_out and tests_run > 0

    return {
        "passed": passed,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "tests_run": tests_run,
        "failed_count": len(failed_tests),
        "failed_tests": failed_tests,
        "duration_ms": elapsed_ms,
        "isolation": "ephemeral-tempdir-subprocess (no-mutation, sanitized-env, timeout-guarded)",
        "output": combined[-4000:],
    }
