"""Automated end-to-end verification suite for TraceLock MVP."""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

from core.ast_analyzer import analyze_repository
from core.fault_injector import apply_fault, list_faults_for_repo
from core.receipt import build_signed_receipt, verify_receipt
from core.sandbox import run_repo_tests
from core.trace_engine import generate_trace_questions, grade_trace_answers

SAMPLE_REPO = Path(__file__).resolve().parent / "sample_repos" / "paypulse_ledger"


def run_all_checks() -> dict:
    report: dict = {}

    # 1. AST & Dependency Mapping
    t0 = time.perf_counter()
    analysis = analyze_repository(SAMPLE_REPO, top_k=5)
    parse_ms = round((time.perf_counter() - t0) * 1000, 2)
    assert analysis["source_file_count"] == 5, f"Expected 5 source files, got {analysis['source_file_count']}"
    assert len(analysis["critical_modules"]) == 5
    assert len(analysis["call_edges"]) >= 4, f"Expected >=4 call edges, got {len(analysis['call_edges'])}"
    report["ast_analysis"] = {
        "status": "PASS",
        "parse_ms": parse_ms,
        "source_files": analysis["source_file_count"],
        "total_lines": analysis["total_lines"],
        "total_functions": analysis["total_functions"],
        "import_edges": len(analysis["import_edges"]),
        "call_edges": len(analysis["call_edges"]),
        "top_module": analysis["critical_modules"][0]["file"],
        "top_score": analysis["critical_modules"][0]["criticality_score"],
    }

    # 2. Baseline Sandbox Execution
    baseline = run_repo_tests(SAMPLE_REPO)
    assert baseline["passed"] and baseline["tests_run"] == 6, f"Baseline failed: {baseline}"
    report["baseline_sandbox"] = {
        "status": "PASS",
        "tests_run": baseline["tests_run"],
        "duration_ms": baseline["duration_ms"],
    }

    # 3. Fault Injection Kill Rate (all 3 built-in subtle bugs MUST break real tests!)
    files_map = {p.name: p.read_text(encoding="utf-8") for p in SAMPLE_REPO.glob("*.py")}
    faults = list_faults_for_repo(files_map)
    assert len(faults) == 3
    fault_results = []
    for f in faults:
        orig = files_map[f["file"]]
        mutated, _ = apply_fault(orig, f)
        bad_run = run_repo_tests(SAMPLE_REPO, overrides={f["file"]: mutated})
        assert not bad_run["passed"], f"Fault {f['fault_id']} was NOT caught by tests!"
        # Now restore original code as student fix and verify recovery
        fixed_run = run_repo_tests(SAMPLE_REPO, overrides={f["file"]: orig})
        assert fixed_run["passed"], f"Restored fix failed for {f['fault_id']}"
        fault_results.append({
            "fault_id": f["fault_id"],
            "file": f["file"],
            "failed_tests": bad_run["failed_tests"],
            "fault_run_ms": bad_run["duration_ms"],
            "recovery_passed": fixed_run["passed"],
        })
    report["fault_injection"] = {
        "status": "PASS",
        "faults_tested": len(fault_results),
        "faults_caught": len(fault_results),
        "kill_rate_percent": 100,
        "details": fault_results,
    }

    # 4. Counterfactual Trace Defense
    questions = generate_trace_questions(analysis)
    assert len(questions) == 3
    perfect_answers = {q["id"]: q["correct"] for q in questions}
    grade = grade_trace_answers(questions, perfect_answers)
    assert grade["score"] == 3 and grade["total"] == 3
    partial_grade = grade_trace_answers(questions, {"Q1": "A", "Q2": "A", "Q3": "B"})
    assert partial_grade["score"] == 2
    report["trace_engine"] = {
        "status": "PASS",
        "questions_generated": len(questions),
        "perfect_score": f"{grade['score']}/{grade['total']}",
        "partial_score_check": f"{partial_grade['score']}/{partial_grade['total']}",
    }

    # 5. Cryptographic Receipt Signing & Single-Byte Tamper Detection
    receipt = build_signed_receipt(
        repo_name="paypulse_ledger",
        candidate_name="Demo Builder",
        critical_modules=[m["file"] for m in analysis["critical_modules"]],
        fault_id=faults[0]["fault_id"],
        fault_file=faults[0]["file"],
        fault_detected=True,
        patch_passed=True,
        tests_run=baseline["tests_run"],
        trace_score=3,
        trace_total=3,
        duration_seconds=142.4,
    )
    ok_check = verify_receipt(receipt)
    assert ok_check["valid"], f"Valid receipt rejected: {ok_check}"

    # Tamper 1 field: inflate comprehension_score from 100 to 99
    tampered = copy.deepcopy(receipt)
    tampered["payload"]["comprehension_score"] = 99
    bad_check = verify_receipt(tampered)
    assert not bad_check["valid"], "Tampered receipt was NOT detected!"

    # Tamper signature by 1 hex character
    tampered_sig = copy.deepcopy(receipt)
    last = tampered_sig["signature_hmac_sha256"][-1]
    tampered_sig["signature_hmac_sha256"] = tampered_sig["signature_hmac_sha256"][:-1] + ("0" if last != "0" else "1")
    sig_check = verify_receipt(tampered_sig)
    assert not sig_check["valid"], "Tampered signature was NOT detected!"

    report["receipt_crypto"] = {
        "status": "PASS",
        "receipt_id": receipt["payload"]["receipt_id"],
        "valid_check": ok_check["valid"],
        "payload_tamper_detected": not bad_check["valid"],
        "sig_tamper_detected": not sig_check["valid"],
        "sample_sha256_prefix": receipt["payload_sha256"][:24],
    }

    return report


if __name__ == "__main__":
    results = run_all_checks()
    print(json.dumps(results, indent=2))
