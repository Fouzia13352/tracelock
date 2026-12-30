"""Comprehensive automated E2E verification suite for TraceLock v2."""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

from core import ed25519
from core.ast_analyzer import analyze_repository
from core.fault_injector import apply_fault, list_faults_for_repo
from core.receipt import build_signed_receipt, verify_receipt
from core.sandbox import run_repo_tests, run_security_self_test
from core.trace_engine import generate_trace_questions, grade_trace_answers

ROOT = Path(__file__).resolve().parent
PY_REPO = ROOT / "sample_repos" / "paypulse_ledger"
JS_REPO = ROOT / "sample_repos" / "cartguard_js"


def verify_ed25519_rfc8032() -> dict:
    """RFC 8032 Section 7.1 Test Vector 1 (empty message)."""
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    expected_pk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    expected_sig = (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    pk = ed25519.public_key_from_seed(seed)
    assert pk.hex() == expected_pk, f"Public key mismatch: {pk.hex()}"
    sig = ed25519.sign(b"", seed)
    assert sig.hex() == expected_sig, f"Signature mismatch: {sig.hex()}"
    assert ed25519.verify(b"", sig, pk), "Valid RFC 8032 signature failed"
    assert not ed25519.verify(b"x", sig, pk), "Modified message passed verification"
    return {"status": "PASS", "vector": "RFC 8032 Section 7.1 TV1"}


def run_all_checks() -> dict:
    report: dict = {"ed25519_rfc8032": verify_ed25519_rfc8032()}

    # 1. Security Self-Test (path traversal, network block, secret env, immutability)
    sec = run_security_self_test()
    assert sec["all_passed"], f"Security self-test failed: {sec}"
    report["sandbox_security"] = {"status": "PASS", "checks": sec["checks"]}

    # 2. Python AST + Execution Paths + Role Tags
    t0 = time.perf_counter()
    py_a = analyze_repository(PY_REPO, top_k=5)
    roles = {m["file"]: m["role_tag"] for m in py_a["critical_modules"]}
    assert roles == {
        "ledger.py": "state-flow",
        "auth.py": "auth-boundary",
        "audit.py": "integrity-log",
        "api.py": "api-route",
        "fees.py": "policy-logic",
    }, f"Unexpected role tags: {roles}"
    assert len(py_a["execution_paths"]) >= 1
    report["python_analysis"] = {
        "status": "PASS",
        "parse_ms": round((time.perf_counter() - t0) * 1000, 2),
        "roles": roles,
        "entry_points": py_a["entry_points"],
        "execution_paths": py_a["execution_paths"],
    }

    # 3. Python Fault Kill Rate + Recovery
    py_files = {p.name: p.read_text(encoding="utf-8") for p in PY_REPO.glob("*.py")}
    py_faults = list_faults_for_repo(py_files)
    py_base = run_repo_tests(PY_REPO, language="python")
    assert py_base["passed"] and py_base["tests_run"] == 6
    for f in py_faults:
        mut, _ = apply_fault(py_files[f["file"]], f)
        bad = run_repo_tests(PY_REPO, overrides={f["file"]: mut}, language="python")
        assert not bad["passed"], f"Python fault missed: {f['fault_id']}"
        rec = run_repo_tests(PY_REPO, overrides={f["file"]: py_files[f["file"]]}, language="python")
        assert rec["passed"], f"Python recovery failed: {f['fault_id']}"
    report["python_faults"] = {"status": "PASS", "caught": f"{len(py_faults)}/{len(py_faults)}"}

    # 4. JavaScript Repo Analysis + Fault Injection + node --test Sandbox
    js_a = analyze_repository(JS_REPO, top_k=5)
    assert js_a["language"] == "javascript" and js_a["source_file_count"] == 4
    js_files = {p.name: p.read_text(encoding="utf-8") for p in JS_REPO.glob("*.mjs")}
    js_faults = list_faults_for_repo(js_files)
    js_base = run_repo_tests(JS_REPO, language="javascript")
    assert js_base["passed"] and js_base["tests_run"] == 4, f"JS baseline failed: {js_base}"
    for f in js_faults:
        mut, _ = apply_fault(js_files[f["file"]], f)
        bad = run_repo_tests(JS_REPO, overrides={f["file"]: mut}, language="javascript")
        assert not bad["passed"], f"JS fault missed: {f['fault_id']}"
    report["javascript_support"] = {
        "status": "PASS",
        "source_files": js_a["source_file_count"],
        "entry_points": js_a["entry_points"],
        "tests_run": js_base["tests_run"],
        "faults_caught": f"{len(js_faults)}/{len(js_faults)}",
    }

    # 5. Multi-Type Questions, Adaptive Follow-Up, Explainable Rubric & Ed25519 Receipt
    qb = generate_trace_questions(py_a)
    assert len(qb["questions"]) == 5
    ans = {q["id"]: q["correct"] for q in qb["questions"]}
    grade = grade_trace_answers(
        qb["questions"],
        ans,
        rationale_text="Checking total_debit ensures the fee cannot push the balance negative.",
        rationale_keywords=qb["rationale_keywords"],
    )
    assert grade["score"] == 5 and grade["rationale_ratio"] == 1.0

    receipt = build_signed_receipt(
        repo_name="paypulse_ledger",
        language="python",
        git_commit_sha="testsha",
        candidate_name="Shaik Fouzia Firdouz",
        critical_modules=list(roles.keys()),
        fault_id=py_faults[0]["fault_id"],
        fault_file=py_faults[0]["file"],
        fault_detected=True,
        patch_passed=True,
        tests_run=6,
        sandbox_mode=py_base["sandbox_mode"],
        trace_grade=grade,
        duration_seconds=95.2,
    )
    assert verify_receipt(receipt)["valid"]
    # Simulate JavaScript JSON.parse/stringify turning 35.0 -> 35 and 1.0 -> 1
    js_roundtrip = json.loads(json.dumps(receipt).replace(".0", ""))
    assert verify_receipt(js_roundtrip)["valid"], "Receipt failed after JS-style float->int normalization!"
    t_payload = copy.deepcopy(receipt)
    t_payload["payload"]["comprehension_score"] = 99
    assert not verify_receipt(t_payload)["valid"]

    t_sig = copy.deepcopy(receipt)
    last = t_sig["signature_ed25519"][-1]
    t_sig["signature_ed25519"] = t_sig["signature_ed25519"][:-1] + ("0" if last != "0" else "1")
    assert not verify_receipt(t_sig)["valid"]

    report["ed25519_receipt"] = {
        "status": "PASS",
        "receipt_id": receipt["payload"]["receipt_id"],
        "score": receipt["payload"]["comprehension_score"],
        "confidence": receipt["payload"]["evidence_confidence"]["level"],
        "tamper_payload_rejected": True,
        "tamper_sig_rejected": True,
    }
    return report


if __name__ == "__main__":
    print(json.dumps(run_all_checks(), indent=2))
