"""Reproducible controlled evaluation harness for TraceLock v2 (no invented user claims)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from core.ast_analyzer import analyze_repository
from core.fault_injector import apply_fault, list_faults_for_repo
from core.receipt import build_signed_receipt, verify_receipt
from core.sandbox import run_repo_tests
from core.trace_engine import generate_trace_questions, grade_trace_answers

ROOT = Path(__file__).resolve().parent


def benchmark_repo(repo_dir: Path, ext_glob: str) -> dict:
    t0 = time.perf_counter()
    analysis = analyze_repository(repo_dir, top_k=5)
    parse_ms = round((time.perf_counter() - t0) * 1000, 2)

    lang = analysis["language"]
    files_map = {p.name: p.read_text(encoding="utf-8") for p in repo_dir.glob(ext_glob)}
    faults = list_faults_for_repo(files_map)
    baseline = run_repo_tests(repo_dir, language=lang)

    caught = 0
    recovered = 0
    for f in faults:
        orig = files_map[f["file"]]
        mutated, _ = apply_fault(orig, f)
        bad = run_repo_tests(repo_dir, overrides={f["file"]: mutated}, language=lang)
        if not bad["passed"]:
            caught += 1
        fixed = run_repo_tests(repo_dir, overrides={f["file"]: orig}, language=lang)
        if fixed["passed"]:
            recovered += 1

    qb = generate_trace_questions(analysis)
    answers = {q["id"]: q["correct"] for q in qb["questions"]}
    grade_a = grade_trace_answers(qb["questions"], answers, "Fixed guard to preserve invariant")
    grade_b = grade_trace_answers(qb["questions"], answers, "Fixed guard to preserve invariant")
    consistent = grade_a["score"] == grade_b["score"]

    tv = time.perf_counter()
    rec = build_signed_receipt(
        repo_name=analysis["repo_name"],
        language=lang,
        candidate_name="Benchmark Probe",
        critical_modules=[m["file"] for m in analysis["critical_modules"]],
        fault_id=faults[0]["fault_id"],
        fault_file=faults[0]["file"],
        fault_detected=True,
        patch_passed=True,
        tests_run=baseline["tests_run"],
        sandbox_mode=baseline["sandbox_mode"],
        trace_grade=grade_a,
        duration_seconds=120.0,
    )
    ok = verify_receipt(rec)
    sign_verify_ms = round((time.perf_counter() - tv) * 1000, 2)

    return {
        "repository": analysis["repo_name"],
        "language": lang,
        "analysis_time_ms": parse_ms,
        "source_files": analysis["source_file_count"],
        "entry_points": analysis["entry_points"],
        "execution_paths_found": len(analysis["execution_paths"]),
        "baseline_tests": baseline["tests_run"],
        "baseline_passed": baseline["passed"],
        "faults_tested": len(faults),
        "faults_caught": caught,
        "fault_kill_rate_pct": round((caught / max(1, len(faults))) * 100),
        "recovery_rate_pct": round((recovered / max(1, len(faults))) * 100),
        "questions_generated": len(qb["questions"]),
        "scoring_consistent": consistent,
        "ed25519_sign_and_verify_ms": sign_verify_ms,
        "receipt_verified": ok["valid"],
    }


def main() -> None:
    results = [
        benchmark_repo(ROOT / "sample_repos" / "paypulse_ledger", "*.py"),
        benchmark_repo(ROOT / "sample_repos" / "cartguard_js", "*.mjs"),
    ]
    print(json.dumps({
        "benchmark_note": "Actual local system measurements only. Human participant pilot metrics should be recorded separately.",
        "repositories": results,
    }, indent=2))


if __name__ == "__main__":
    main()
