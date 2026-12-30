"""Hardened execution sandbox runner (Docker-ready with network-blocked ephemeral fallback)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Injected into disposable Python sandbox dirs to block outbound network egress during tests
_NET_GUARD_CODE = """\
import socket as _socket

class _TraceLockNetworkBlocked(OSError):
    pass

def _block(*args, **kwargs):
    raise _TraceLockNetworkBlocked("TraceLock sandbox: outbound network access is disabled")

_socket.socket.connect = _block
_socket.socket.connect_ex = _block
_socket.create_connection = _block
"""

SANDBOX_IMAGE = os.environ.get("TRACELOCK_SANDBOX_IMAGE", "tracelock-sandbox:latest")


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        proc = subprocess.run(
            ["docker", "image", "inspect", SANDBOX_IMAGE],
            capture_output=True,
            timeout=2,
        )
        return proc.returncode == 0
    except Exception:
        return False


def _set_unix_limits() -> None:
    """Apply soft CPU & memory caps on POSIX hosts when available."""
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (6, 6))
        mem = 256 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
    except Exception:
        pass


def get_sandbox_capabilities() -> dict:
    docker_ok = _docker_available()
    return {
        "mode": "docker-container" if docker_ok else "ephemeral-subprocess-guarded",
        "docker_image": SANDBOX_IMAGE if docker_ok else None,
        "read_only_source": True,
        "auto_cleanup": True,
        "path_traversal_guard": True,
        "network_blocked": True,
        "network_enforcement": "docker --network=none" if docker_ok else "socket-guard sitecustomize.py",
        "cpu_memory_limits": "--cpus=0.5 --memory=128m --pids-limit=64" if docker_ok else "timeout=8s (POSIX rlimit when available)",
        "timeout_seconds": 8,
    }


def _detect_test_command(sbx_root: Path, language: str = "python") -> list[str]:
    if language == "javascript" or (
        not list(sbx_root.glob("test_*.py")) and list(sbx_root.glob("*.test.mjs"))
    ):
        node_bin = shutil.which("node") or "node"
        test_files = sorted(str(p.name) for p in sbx_root.glob("*.test.*"))
        if test_files:
            return [node_bin, "--test", *test_files]
        return [node_bin, "--test"]
    return [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"]


def _parse_test_output(combined: str, language: str) -> tuple[int, list[str]]:
    if language == "javascript":
        tests_m = re.search(r"#\s*tests\s+(\d+)", combined) or re.search(r"tests\s+(\d+)", combined)
        tests_run = int(tests_m.group(1)) if tests_m else len(re.findall(r"(?:ok|not ok)\s+\d+", combined))
        failed = []
        for line in combined.splitlines():
            m = re.match(r"^(?:not ok\s+\d+\s+-\s+|✖\s+)(.+)$", line.strip())
            if m:
                name = m.group(1).strip()
                if "failing tests:" not in name.lower():
                    failed.append(name[:80])
        return tests_run, list(dict.fromkeys(failed))

    ran_match = re.search(r"Ran (\d+) test", combined)
    tests_run = int(ran_match.group(1)) if ran_match else 0
    failed_tests: list[str] = []
    for line in combined.splitlines():
        m = re.match(r"^(?:FAIL|ERROR):\s+(\S+)\s+\(", line)
        if m:
            failed_tests.append(m.group(1))
        elif line.endswith("... FAIL") or line.endswith("... ERROR"):
            failed_tests.append(line.split(" ")[0])
    return tests_run, list(dict.fromkeys(failed_tests))


def run_repo_tests(
    repo_path: str | Path,
    overrides: dict[str, str] | None = None,
    timeout_seconds: int = 8,
    language: str = "python",
) -> dict:
    """Copy repo into a clean disposable sandbox, apply optional overrides, block egress, and run tests."""
    src_root = Path(repo_path).resolve()
    t0 = time.perf_counter()
    use_docker = _docker_available() and language == "python"

    with tempfile.TemporaryDirectory(prefix="tracelock_sbx_") as tmp:
        sbx_root = Path(tmp) / src_root.name
        shutil.copytree(
            src_root,
            sbx_root,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules"),
        )

        # Apply mutated fault or student patch ONLY inside disposable sandbox copy
        if overrides:
            for rel_path, new_content in overrides.items():
                target = (sbx_root / rel_path).resolve()
                if not str(target).startswith(str(sbx_root.resolve()) + os.sep):
                    raise ValueError(f"Unsafe override path rejected: {rel_path}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(new_content, encoding="utf-8")

        # Install socket network-egress guard for Python subprocess mode
        if language == "python" and not use_docker:
            (sbx_root / "sitecustomize.py").write_text(_NET_GUARD_CODE, encoding="utf-8")

        safe_env = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": str(sbx_root),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }

        if use_docker:
            cmd = [
                "docker", "run", "--rm",
                "--network=none",
                "--read-only",
                "--cpus=0.5",
                "--memory=128m",
                "--pids-limit=64",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
                "-v", f"{sbx_root}:/work:ro",
                "-w", "/work",
                SANDBOX_IMAGE,
            ]
            isolation = "docker-container (--network=none, --read-only, 128m, 0.5 cpu, cap-drop=ALL)"
        else:
            cmd = _detect_test_command(sbx_root, language=language)
            isolation = (
                "ephemeral-tempdir + socket-net-guard + sanitized-env + 8s-timeout (Docker-ready via Dockerfile.sandbox)"
                if language == "python"
                else "ephemeral-tempdir + node --test + sanitized-env + 8s-timeout"
            )

        popen_kwargs: dict = {
            "cwd": str(sbx_root),
            "capture_output": True,
            "text": True,
            "timeout": timeout_seconds,
            "env": safe_env,
        }
        if os.name == "posix" and not use_docker and language == "python":
            popen_kwargs["preexec_fn"] = _set_unix_limits

        try:
            proc = subprocess.run(cmd, **popen_kwargs)
            exit_code = proc.returncode
            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            exit_code = -1
            stdout = exc.stdout or ""
            stderr = (exc.stderr or "") + f"\n[SANDBOX TIMEOUT after {timeout_seconds}s]"
            timed_out = True
        except FileNotFoundError as exc:
            exit_code = -1
            stdout = ""
            stderr = f"[SANDBOX RUNTIME UNAVAILABLE: {exc}]"
            timed_out = False

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    combined = (stdout + "\n" + stderr).strip()
    tests_run, failed_tests = _parse_test_output(combined, language)
    passed = (exit_code == 0) and not timed_out and tests_run > 0

    return {
        "passed": passed,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "tests_run": tests_run,
        "failed_count": len(failed_tests),
        "failed_tests": failed_tests,
        "duration_ms": elapsed_ms,
        "sandbox_mode": "docker-container" if use_docker else "ephemeral-subprocess-guarded",
        "isolation": isolation,
        "auto_cleaned": True,
        "output": combined[-4500:],
    }


def run_security_self_test() -> dict:
    """Execute live security checks inside the real sandbox engine."""
    checks = []

    # 1. Path traversal escape rejected
    traversal_blocked = False
    try:
        with tempfile.TemporaryDirectory(prefix="tracelock_sec_") as tmp:
            p = Path(tmp) / "dummy"
            p.mkdir()
            (p / "test_ok.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_a(self): self.assertTrue(True)\n", encoding="utf-8")
            run_repo_tests(p, overrides={"../../escaped.py": "print('pwned')"})
    except ValueError as exc:
        traversal_blocked = "Unsafe override path rejected" in str(exc)
    checks.append({
        "name": "Path Traversal Guard",
        "passed": traversal_blocked,
        "detail": "Rejected override '../../escaped.py' outside sandbox root.",
    })

    # 2. Outbound network connection blocked inside sandbox
    net_blocked = False
    with tempfile.TemporaryDirectory(prefix="tracelock_sec_") as tmp:
        p = Path(tmp) / "netprobe"
        p.mkdir()
        (p / "test_net.py").write_text(
            "import socket, unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_egress_blocked(self):\n"
            "        with self.assertRaises(OSError) as ctx:\n"
            "            socket.create_connection(('example.com', 80), timeout=1)\n"
            "        self.assertIn('outbound network access is disabled', str(ctx.exception).lower())\n",
            encoding="utf-8",
        )
        res = run_repo_tests(p)
        net_blocked = res["passed"]
    checks.append({
        "name": "Outbound Network Block",
        "passed": net_blocked,
        "detail": "socket.create_connection(('example.com', 80)) blocked inside sandbox.",
    })

    # 3. Ambient secret env isolation
    secret_hidden = False
    os.environ["TRACELOCK_PROBE_SECRET"] = "must-not-leak"
    try:
        with tempfile.TemporaryDirectory(prefix="tracelock_sec_") as tmp:
            p = Path(tmp) / "envprobe"
            p.mkdir()
            (p / "test_env.py").write_text(
                "import os, unittest\n"
                "class T(unittest.TestCase):\n"
                "    def test_no_secret(self):\n"
                "        self.assertNotIn('TRACELOCK_PROBE_SECRET', os.environ)\n",
                encoding="utf-8",
            )
            res = run_repo_tests(p)
            secret_hidden = res["passed"]
    finally:
        os.environ.pop("TRACELOCK_PROBE_SECRET", None)
    checks.append({
        "name": "Environment Secret Isolation",
        "passed": secret_hidden,
        "detail": "Parent secret env var TRACELOCK_PROBE_SECRET hidden from test subprocess.",
    })

    # 4. Read-only original repository check
    ro_ok = False
    with tempfile.TemporaryDirectory(prefix="tracelock_sec_") as tmp:
        p = Path(tmp) / "roprobe"
        p.mkdir()
        src = p / "app.py"
        src.write_text("VALUE = 42\n", encoding="utf-8")
        (p / "test_ro.py").write_text("import unittest, app\nclass T(unittest.TestCase):\n def test_v(self): self.assertEqual(app.VALUE, 99)\n", encoding="utf-8")
        res = run_repo_tests(p, overrides={"app.py": "VALUE = 99\n"})
        ro_ok = res["passed"] and ("42" in src.read_text(encoding="utf-8"))
    checks.append({
        "name": "Original Repo Immutability",
        "passed": ro_ok,
        "detail": "Override ran with VALUE=99 in sandbox while source file remained VALUE=42.",
    })

    return {
        "capabilities": get_sandbox_capabilities(),
        "all_passed": all(c["passed"] for c in checks),
        "checks": checks,
    }
