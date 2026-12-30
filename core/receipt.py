"""Tamper-evident Comprehension Receipt with Ed25519 public-key signatures, SHA-256, explainable rubric & Evidence Confidence."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone

from core import ed25519

# Deterministic default seed for demo consistency; override in production via env var!
_SEED_RAW = os.environ.get("TRACELOCK_ED25519_SEED") or os.environ.get(
    "TRACELOCK_SIGNING_SECRET", "tracelock-openverse26-round3-ed25519-key"
)
ED25519_SEED = hashlib.sha256(_SEED_RAW.encode("utf-8")).digest()
ED25519_PUBLIC_KEY = ed25519.public_key_from_seed(ED25519_SEED)
ED25519_PUBLIC_KEY_HEX = ED25519_PUBLIC_KEY.hex()
SIGNING_SECRET = os.environ.get("TRACELOCK_SIGNING_SECRET", "tracelock-openverse26-demo-hmac-key-v1")


def _norm_nums(obj):
    """Normalize whole-number floats (e.g. 35.0 -> 35) so JSON round-trips through JS match identically."""
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, float):
        return int(obj) if obj.is_integer() else obj
    if isinstance(obj, dict):
        return {k: _norm_nums(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_norm_nums(v) for v in obj]
    return obj


def _canonical_json(payload: dict) -> str:
    return json.dumps(_norm_nums(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def get_public_key_info() -> dict:
    return {
        "algorithm": "Ed25519",
        "key_id": f"tl-ed25519-{ED25519_PUBLIC_KEY_HEX[:12]}",
        "public_key_hex": ED25519_PUBLIC_KEY_HEX,
        "note": (
            "Anyone can independently verify TraceLock receipt signatures using this Ed25519 public key. "
            "A valid signature proves what assessment was performed and what results were recorded — "
            "not who typed the original repository."
        ),
    }


def _compute_rubric_and_confidence(
    *,
    fault_detected: bool,
    patch_passed: bool,
    tests_run: int,
    sandbox_mode: str,
    trace_grade: dict,
) -> tuple[list[dict], int, dict]:
    gt = trace_grade.get("group_totals", {})
    gc = trace_grade.get("group_correct", {})

    trace_ratio = gc.get("trace", 0) / max(1, gt.get("trace", 1))
    diag_ratio = gc.get("diagnosis", 0) / max(1, gt.get("diagnosis", 1)) if gt.get("diagnosis", 0) else trace_ratio
    cons_mcq_ratio = gc.get("consequence", 0) / max(1, gt.get("consequence", 1)) if gt.get("consequence", 0) else trace_ratio
    rat_ratio = float(trace_grade.get("rationale_ratio", 0.0))

    # Blend consequence MCQ (60%) + technical rationale facts (40%), never penalizing wording style
    # If user skipped optional rationale entirely, don't heavily punish a right MCQ prediction
    cons_combined = cons_mcq_ratio if rat_ratio == 0.0 else (cons_mcq_ratio * 0.65 + rat_ratio * 0.35)

    rubric = [
        {"criterion": "Counterfactual & Execution Trace", "weight": 35, "earned": round(trace_ratio * 35, 1), "detail": f"{gc.get('trace', 0)}/{gt.get('trace', 0)} trace predictions correct"},
        {"criterion": "Bug Diagnosis & Adaptive Follow-Up", "weight": 15, "earned": round(diag_ratio * 15, 1), "detail": f"{gc.get('diagnosis', 0)}/{gt.get('diagnosis', 0)} diagnosis/follow-up correct"},
        {"criterion": "Live Sandbox Bug Fix", "weight": 35, "earned": 35 if patch_passed else 0, "detail": f"Sandbox tests {'PASSED' if patch_passed else 'FAILED'} ({tests_run} tests executed)"},
        {"criterion": "Patch Consequence Understanding", "weight": 10, "earned": round(cons_combined * 10, 1), "detail": f"Consequence check + {trace_grade.get('rationale_note', '')}"},
        {"criterion": "Baseline Fault Confirmation", "weight": 5, "earned": 5 if fault_detected else 0, "detail": "Original passed & injected bug genuinely failed" if fault_detected else "Fault baseline unconfirmed"},
    ]
    rubric = [{**r, "earned": _norm_nums(r["earned"])} for r in rubric]
    total_score = round(min(100.0, sum(r["earned"] for r in rubric)))

    # Separate Evidence Confidence from Technical Correctness!
    signals = 0
    reasons = []
    if fault_detected:
        signals += 1
        reasons.append("Injected fault verified against passing baseline.")
    if tests_run >= 4:
        signals += 1
        reasons.append(f"Sufficient automated test coverage ({tests_run} tests executed).")
    else:
        reasons.append(f"Limited test suite size ({tests_run} tests) reduces evidence strength.")
    if trace_grade.get("total", 0) >= 4:
        signals += 1
        reasons.append(f"Multi-stage questioning ({trace_grade.get('total')} questions including follow-up).")
    if sandbox_mode == "docker-container":
        signals += 1
        reasons.append("Executed inside isolated Docker container (--network=none).")
    else:
        reasons.append("Executed in guarded local subprocess (Docker recommended for untrusted repos).")

    level = "HIGH" if signals >= 3 else ("MEDIUM" if signals == 2 else "LOW")
    return rubric, total_score, {"level": level, "signals_met": f"{signals}/4", "reasons": reasons}


def build_signed_receipt(
    *,
    repo_name: str,
    language: str = "python",
    git_commit_sha: str = "local-snapshot",
    candidate_name: str,
    critical_modules: list[str],
    fault_id: str,
    fault_file: str,
    fault_detected: bool,
    patch_passed: bool,
    tests_run: int,
    sandbox_mode: str = "ephemeral-subprocess-guarded",
    trace_grade: dict,
    duration_seconds: float,
) -> dict:
    """Issue a canonical JSON Comprehension Receipt signed with Ed25519 + SHA-256."""
    rubric, overall, confidence = _compute_rubric_and_confidence(
        fault_detected=fault_detected,
        patch_passed=patch_passed,
        tests_run=tests_run,
        sandbox_mode=sandbox_mode,
        trace_grade=trace_grade,
    )

    trace_score = trace_grade["score"]
    trace_total = trace_grade["total"]
    verdict = (
        "VERIFIED"
        if (patch_passed and trace_score >= max(2, int(trace_total * 0.6)))
        else ("PARTIAL" if (patch_passed or trace_score >= max(2, int(trace_total * 0.6))) else "UNVERIFIED")
    )
    issued_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    receipt_id = f"TL-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"

    payload = {
        "schema_version": "tracelock.receipt.v2",
        "receipt_id": receipt_id,
        "issued_at_utc": issued_at,
        "candidate": candidate_name.strip() or "Anonymous Builder",
        "repository": repo_name,
        "language": language,
        "git_commit_sha": git_commit_sha,
        "critical_modules_tested": critical_modules,
        "assessment_config": {
            "sandbox_mode": sandbox_mode,
            "fault_id": fault_id,
            "target_file": fault_file,
            "question_count": trace_total,
            "rubric_version": "v2-explainable",
        },
        "test_summary": {
            "baseline_bug_confirmed": bool(fault_detected),
            "student_patch_passed_tests": bool(patch_passed),
            "sandbox_tests_executed": tests_run,
        },
        "counterfactual_trace": {
            "correct": trace_score,
            "total": trace_total,
        },
        "rubric_breakdown": rubric,
        "comprehension_score": overall,
        "evidence_confidence": confidence,
        "verdict": verdict,
        "defense_duration_s": round(duration_seconds, 1),
        "scope_disclaimer": (
            "Proves what assessment was performed and what results were recorded; "
            "does not prove who typed the original repository."
        ),
        "nonce": hashlib.sha256(f"{receipt_id}:{time.time_ns()}".encode()).hexdigest()[:16],
    }

    canonical = _canonical_json(payload).encode("utf-8")
    payload_sha256 = hashlib.sha256(canonical).hexdigest()
    ed25519_sig = ed25519.sign(canonical, ED25519_SEED).hex()
    hmac_sig = hmac.new(SIGNING_SECRET.encode("utf-8"), payload_sha256.encode("utf-8"), hashlib.sha256).hexdigest()

    base_url = os.environ.get("TRACELOCK_BASE_URL", "http://127.0.0.1:8765").rstrip("/")
    return {
        "payload": payload,
        "payload_sha256": payload_sha256,
        "signature_algorithm": "Ed25519 + SHA-256 (public-key verifiable)",
        "public_key_id": f"tl-ed25519-{ED25519_PUBLIC_KEY_HEX[:12]}",
        "public_key_ed25519": ED25519_PUBLIC_KEY_HEX,
        "signature_ed25519": ed25519_sig,
        "signature_hmac_sha256": hmac_sig,
        "verify_url": f"{base_url}/?verify={receipt_id}#verify",
        "fingerprint_svg": generate_hash_matrix_svg(payload_sha256),
    }


def verify_receipt(receipt: dict) -> dict:
    """Verify Ed25519 public-key signature (v2) or legacy HMAC-SHA256 (v1) and detect any tampering."""
    try:
        payload = receipt["payload"]
        claimed_sha = str(receipt["payload_sha256"])
    except (KeyError, TypeError):
        return {"valid": False, "reason": "Malformed receipt JSON (missing payload or payload_sha256)."}

    canonical = _canonical_json(payload).encode("utf-8")
    expected_sha = hashlib.sha256(canonical).hexdigest()
    hash_match = hmac.compare_digest(expected_sha, claimed_sha)

    if not hash_match:
        return {
            "valid": False,
            "reason": "TAMPER DETECTED: Payload SHA-256 mismatch — one or more fields were altered after signing.",
            "expected_sha256": expected_sha,
            "claimed_sha256": claimed_sha,
            "algorithm": "SHA-256",
        }

    # v2 Ed25519 public-key verification
    if "signature_ed25519" in receipt:
        sig_hex = str(receipt.get("signature_ed25519", ""))
        pk_hex = str(receipt.get("public_key_ed25519") or ED25519_PUBLIC_KEY_HEX)
        try:
            sig_ok = ed25519.verify(canonical, bytes.fromhex(sig_hex), bytes.fromhex(pk_hex))
        except ValueError:
            sig_ok = False
        matches_server_key = hmac.compare_digest(pk_hex.lower(), ED25519_PUBLIC_KEY_HEX.lower())
        if sig_ok and matches_server_key:
            return {
                "valid": True,
                "reason": "Ed25519 public-key signature and SHA-256 digest verified against this TraceLock server key.",
                "expected_sha256": expected_sha,
                "claimed_sha256": claimed_sha,
                "algorithm": "Ed25519 + SHA-256",
                "public_key_match": True,
            }
        if sig_ok and not matches_server_key:
            return {
                "valid": False,
                "reason": "UNTRUSTED KEY: Signature is mathematically valid for an unknown public key, not this server.",
                "expected_sha256": expected_sha,
                "claimed_sha256": claimed_sha,
                "algorithm": "Ed25519 + SHA-256",
                "public_key_match": False,
            }
        return {
            "valid": False,
            "reason": "TAMPER DETECTED: Ed25519 signature verification failed.",
            "expected_sha256": expected_sha,
            "claimed_sha256": claimed_sha,
            "algorithm": "Ed25519 + SHA-256",
        }

    # Legacy v1 HMAC-SHA256 verification
    claimed_sig = str(receipt.get("signature_hmac_sha256", ""))
    expected_sig = hmac.new(SIGNING_SECRET.encode("utf-8"), expected_sha.encode("utf-8"), hashlib.sha256).hexdigest()
    sig_match = hmac.compare_digest(expected_sig, claimed_sig)
    if sig_match:
        return {
            "valid": True,
            "reason": "Legacy HMAC-SHA256 signature and SHA-256 digest verified.",
            "expected_sha256": expected_sha,
            "claimed_sha256": claimed_sha,
            "algorithm": "HMAC-SHA256 (v1)",
        }
    return {
        "valid": False,
        "reason": "TAMPER DETECTED: HMAC-SHA256 signature mismatch.",
        "expected_sha256": expected_sha,
        "claimed_sha256": claimed_sha,
        "algorithm": "HMAC-SHA256 (v1)",
    }


def generate_hash_matrix_svg(digest_hex: str, size: int = 128) -> str:
    """Deterministic visual SHA-256 digest matrix (not a scannable QR code)."""
    bits = bin(int(digest_hex, 16))[2:].zfill(256)
    cells = 19
    cell_px = size / cells
    rects = [f'<rect width="{size}" height="{size}" rx="8" fill="#ffffff"/>']

    def draw_finder(ox: int, oy: int) -> None:
        rects.append(f'<rect x="{ox*cell_px:.2f}" y="{oy*cell_px:.2f}" width="{5*cell_px:.2f}" height="{5*cell_px:.2f}" rx="1.5" fill="#003335"/>')
        rects.append(f'<rect x="{(ox+1)*cell_px:.2f}" y="{(oy+1)*cell_px:.2f}" width="{3*cell_px:.2f}" height="{3*cell_px:.2f}" fill="#ffffff"/>')
        rects.append(f'<rect x="{(ox+1.75)*cell_px:.2f}" y="{(oy+1.75)*cell_px:.2f}" width="{1.5*cell_px:.2f}" height="{1.5*cell_px:.2f}" fill="#6E63FF"/>')

    draw_finder(1, 1)
    draw_finder(cells - 6, 1)
    draw_finder(1, cells - 6)

    bit_idx = 0
    for r in range(1, cells - 1):
        for c in range(1, cells - 1):
            if (r < 7 and c < 7) or (r < 7 and c >= cells - 7) or (r >= cells - 7 and c < 7):
                continue
            if bits[bit_idx % 256] == "1":
                color = "#003335" if (r + c) % 3 else "#6E63FF"
                rects.append(f'<rect x="{c*cell_px:.2f}" y="{r*cell_px:.2f}" width="{cell_px-0.6:.2f}" height="{cell_px-0.6:.2f}" rx="0.8" fill="{color}"/>')
            bit_idx += 1

    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{"".join(rects)}</svg>'
