"""TraceLock MVP HTTP Server — zero external dependencies (Python 3.10+ stdlib)."""
from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from core.ast_analyzer import analyze_repository
from core.fault_injector import apply_fault, list_faults_for_repo
from core.receipt import build_signed_receipt, verify_receipt
from core.sandbox import run_repo_tests
from core.trace_engine import generate_trace_questions, grade_trace_answers

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
SAMPLE_REPO = ROOT / "sample_repos" / "paypulse_ledger"

# In-memory session store (persists active defense sessions during demo runtime)
SESSIONS: dict[str, dict] = {}
SESSION_LOCK = threading.Lock()


def _load_source_files(repo_path: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(repo_path):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", ".venv", "venv", "node_modules"}]
        for fname in sorted(filenames):
            if fname.endswith(".py"):
                fpath = Path(dirpath) / fname
                rel = fpath.relative_to(repo_path).as_posix()
                files[rel] = fpath.read_text(encoding="utf-8", errors="replace")
    return files


def _resolve_repo_path(repo_input: str | None) -> tuple[Path, str]:
    """Resolve sample repo, local path, or clone a public GitHub URL into a temp dir."""
    val = (repo_input or "").strip()
    if not val or val.lower() in {"demo", "sample", "paypulse", "paypulse_ledger"}:
        return SAMPLE_REPO, "https://github.com/tracelock-demo/paypulse_ledger (bundled sample)"

    if val.startswith("https://github.com/") and ".." not in val:
        tmp_dir = Path(tempfile.mkdtemp(prefix="tracelock_clone_"))
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", val, str(tmp_dir / "repo")],
            capture_output=True,
            text=True,
            timeout=25,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"git clone failed: {proc.stderr.strip()}")
        return tmp_dir / "repo", val

    candidate = Path(val).resolve()
    if candidate.is_dir():
        return candidate, str(candidate)
    raise ValueError(f"Repository not found or unsupported URL: {val}")


class TraceLockHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        # Concise server logs
        sys.stdout.write(f"[TraceLock] {self.address_string()} - {fmt % args}\n")

    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json({"status": "ok", "service": "TraceLock MVP", "python": sys.version.split()[0]})
            return

        rel = parsed.path.lstrip("/") or "index.html"
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            target = WEB_DIR / "index.html"

        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            payload = self._read_json()
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, status=400)
            return

        try:
            if parsed.path == "/api/analyze":
                self._handle_analyze(payload)
            elif parsed.path == "/api/inject":
                self._handle_inject(payload)
            elif parsed.path == "/api/evaluate":
                self._handle_evaluate(payload)
            elif parsed.path == "/api/verify":
                self._handle_verify(payload)
            else:
                self._send_json({"error": "Not found"}, status=404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=400)

    def _handle_analyze(self, payload: dict) -> None:
        repo_path, repo_label = _resolve_repo_path(payload.get("repo_url"))
        t0 = time.perf_counter()
        analysis = analyze_repository(repo_path, top_k=5)
        parse_ms = round((time.perf_counter() - t0) * 1000, 1)

        files_map = _load_source_files(repo_path)
        faults = list_faults_for_repo(files_map)
        questions = generate_trace_questions(analysis)

        # Strip answer keys before sending to frontend!
        public_questions = [
            {
                "id": q["id"],
                "target": q["target"],
                "prompt": q["prompt"],
                "options": q["options"],
                "call_path": q["call_path"],
            }
            for q in questions
        ]

        session_id = f"sess-{int(time.time() * 1000)}"
        with SESSION_LOCK:
            SESSIONS[session_id] = {
                "repo_path": str(repo_path),
                "repo_label": repo_label,
                "analysis": analysis,
                "files_map": files_map,
                "faults": {f["fault_id"]: f for f in faults},
                "questions": questions,
                "started_at": time.time(),
                "active_fault": None,
                "fault_detected": False,
            }

        self._send_json({
            "session_id": session_id,
            "repo_label": repo_label,
            "parse_ms": parse_ms,
            "analysis": analysis,
            "faults": [{k: v for k, v in f.items() if k not in {"original_snippet", "faulty_snippet"}} for f in faults],
            "questions": public_questions,
        })

    def _handle_inject(self, payload: dict) -> None:
        session_id = payload.get("session_id", "")
        with SESSION_LOCK:
            sess = SESSIONS.get(session_id)
        if not sess:
            self._send_json({"error": "Session expired or invalid. Run Analyze first."}, status=404)
            return

        fault_id = payload.get("fault_id")
        fault = sess["faults"].get(fault_id) or next(iter(sess["faults"].values()), None)
        if not fault:
            self._send_json({"error": "No injectable fault found for this repository."}, status=400)
            return

        repo_path = Path(sess["repo_path"])
        target_file = fault["file"]
        original_source = sess["files_map"][target_file]

        # Step 1: Verify baseline test suite passes
        baseline = run_repo_tests(repo_path)

        # Step 2: Inject subtle logic fault inside isolated sandbox only
        mutated_source, diff = apply_fault(original_source, fault)
        faulty_run = run_repo_tests(repo_path, overrides={target_file: mutated_source})

        fault_detected = baseline["passed"] and not faulty_run["passed"]
        with SESSION_LOCK:
            sess["active_fault"] = fault
            sess["mutated_source"] = mutated_source
            sess["fault_detected"] = fault_detected
            sess["baseline_tests"] = baseline["tests_run"]

        self._send_json({
            "fault": {
                "fault_id": fault["fault_id"],
                "title": fault["title"],
                "file": target_file,
                "function": fault["function"],
                "line_hint": fault["line_hint"],
                "category": fault["category"],
                "description": fault["description"],
                "hint": fault["hint"],
            },
            "baseline": baseline,
            "faulty_run": faulty_run,
            "fault_detected": fault_detected,
            "diff": diff,
            "editor_source": mutated_source,
        })

    def _handle_evaluate(self, payload: dict) -> None:
        session_id = payload.get("session_id", "")
        with SESSION_LOCK:
            sess = SESSIONS.get(session_id)
        if not sess or not sess.get("active_fault"):
            self._send_json({"error": "No active fault defense session. Inject a fault first."}, status=400)
            return

        patched_source = payload.get("patched_source", "")
        answers = payload.get("answers") or {}
        candidate = payload.get("candidate_name") or "Anonymous Builder"

        fault = sess["active_fault"]
        target_file = fault["file"]
        patch_run = run_repo_tests(Path(sess["repo_path"]), overrides={target_file: patched_source})
        trace_grade = grade_trace_answers(sess["questions"], answers)
        elapsed_s = max(1.0, time.time() - sess["started_at"])

        crit_names = [m["file"] for m in sess["analysis"]["critical_modules"][:5]]
        receipt = build_signed_receipt(
            repo_name=sess["analysis"]["repo_name"],
            candidate_name=candidate,
            critical_modules=crit_names,
            fault_id=fault["fault_id"],
            fault_file=target_file,
            fault_detected=sess["fault_detected"],
            patch_passed=patch_run["passed"],
            tests_run=patch_run["tests_run"],
            trace_score=trace_grade["score"],
            trace_total=trace_grade["total"],
            duration_seconds=elapsed_s,
        )

        self._send_json({
            "patch_run": patch_run,
            "trace_grade": trace_grade,
            "receipt": receipt,
        })

    def _handle_verify(self, payload: dict) -> None:
        receipt = payload.get("receipt")
        result = verify_receipt(receipt)
        self._send_json(result)


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer((host, port), TraceLockHandler)
    display_host = "127.0.0.1" if host == "0.0.0.0" else host
    print(f"TraceLock running at http://{display_host}:{port} (bound to {host}:{port})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down TraceLock...")
        server.server_close()


if __name__ == "__main__":
    main()
