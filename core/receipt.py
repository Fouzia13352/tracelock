"""Cryptographically signed, tamper-evident Comprehension Receipt (SHA-256 + HMAC-SHA256)."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone

# Server signing secret (env-configurable; ephemeral fallback for local demo runs)
SIGNING_SECRET = os.environ.get("TRACELOCK_SIGNING_SECRET", "tracelock-openverse26-demo-hmac-key-v1")


def _canonical_json(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def build_signed_receipt(
    *,
    repo_name: str,
    candidate_name: str,
    critical_modules: list[str],
    fault_id: str,
    fault_file: str,
    fault_detected: bool,
    patch_passed: bool,
    tests_run: int,
    trace_score: int,
    trace_total: int,
    duration_seconds: float,
) -> dict:
    """Issue a canonical JSON Comprehension Receipt with SHA-256 digest and HMAC-SHA256 signature."""
    trace_ratio = trace_score / max(1, trace_total)
    patch_score = 1.0 if patch_passed else 0.0
    fault_score = 1.0 if fault_detected else 0.0
    overall = round((trace_ratio * 0.50 + patch_score * 0.40 + fault_score * 0.10) * 100)

    verdict = "VERIFIED" if (patch_passed and trace_score >= 2) else ("PARTIAL" if (patch_passed or trace_score >= 2) else "UNVERIFIED")
    issued_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    receipt_id = f"TL-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"

    payload = {
        "schema_version": "tracelock.receipt.v1",
        "receipt_id": receipt_id,
        "issued_at_utc": issued_at,
        "candidate": candidate_name.strip() or "Anonymous Builder",
        "repository": repo_name,
        "critical_modules_tested": critical_modules,
        "fault_injection": {
            "fault_id": fault_id,
            "target_file": fault_file,
            "baseline_bug_confirmed": bool(fault_detected),
            "student_patch_passed_tests": bool(patch_passed),
            "sandbox_tests_executed": tests_run,
        },
        "counterfactual_trace": {
            "correct": trace_score,
            "total": trace_total,
        },
        "comprehension_score": overall,
        "verdict": verdict,
        "defense_duration_s": round(duration_seconds, 1),
        "algorithm": "SHA-256 + HMAC-SHA256",
        "nonce": hashlib.sha256(f"{receipt_id}:{time.time_ns()}".encode()).hexdigest()[:16],
    }

    canonical = _canonical_json(payload)
    payload_sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    signature = hmac.new(SIGNING_SECRET.encode("utf-8"), payload_sha256.encode("utf-8"), hashlib.sha256).hexdigest()

    base_url = os.environ.get("TRACELOCK_BASE_URL", "http://127.0.0.1:8765").rstrip("/")
    return {
        "payload": payload,
        "payload_sha256": payload_sha256,
        "signature_hmac_sha256": signature,
        "verify_url": f"{base_url}/?verify={receipt_id}&sha256={payload_sha256[:16]}",
        "fingerprint_svg": generate_hash_matrix_svg(payload_sha256),
    }


def verify_receipt(receipt: dict) -> dict:
    """Recompute SHA-256 + HMAC-SHA256 and detect even a single-byte mutation."""
    try:
        payload = receipt["payload"]
        claimed_sha = receipt["payload_sha256"]
        claimed_sig = receipt["signature_hmac_sha256"]
    except (KeyError, TypeError):
        return {"valid": False, "reason": "Malformed receipt structure (missing payload, sha256, or signature)."}

    canonical = _canonical_json(payload)
    expected_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    expected_sig = hmac.new(SIGNING_SECRET.encode("utf-8"), expected_sha.encode("utf-8"), hashlib.sha256).hexdigest()

    hash_match = hmac.compare_digest(expected_sha, str(claimed_sha))
    sig_match = hmac.compare_digest(expected_sig, str(claimed_sig))

    if hash_match and sig_match:
        return {
            "valid": True,
            "reason": "Cryptographic integrity verified. Payload hash and HMAC-SHA256 signature match exactly.",
            "expected_sha256": expected_sha,
            "claimed_sha256": claimed_sha,
        }
    return {
        "valid": False,
        "reason": "TAMPER DETECTED: " + ("Payload SHA-256 mismatch." if not hash_match else "HMAC-SHA256 signature mismatch."),
        "expected_sha256": expected_sha,
        "claimed_sha256": claimed_sha,
    }


def generate_hash_matrix_svg(digest_hex: str, size: int = 128) -> str:
    """Render a deterministic 16x16 SHA-256 visual fingerprint matrix (SVG) with finder corners."""
    bits = bin(int(digest_hex, 16))[2:].zfill(256)
    cells = 19  # 16x16 digest + quiet border + 3 corner markers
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
            in_tl = r < 7 and c < 7
            in_tr = r < 7 and c >= cells - 7
            in_bl = r >= cells - 7 and c < 7
            if in_tl or in_tr or in_bl:
                continue
            if bits[bit_idx % 256] == "1":
                color = "#003335" if (r + c) % 3 else "#6E63FF"
                rects.append(f'<rect x="{c*cell_px:.2f}" y="{r*cell_px:.2f}" width="{cell_px-0.6:.2f}" height="{cell_px-0.6:.2f}" rx="0.8" fill="{color}"/>')
            bit_idx += 1

    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{"".join(rects)}</svg>'
