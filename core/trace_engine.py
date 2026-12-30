"""Multi-type reasoning defense engine: counterfactual, execution trace, bug diagnosis, adaptive follow-up & consequence check."""
from __future__ import annotations

import re


def generate_trace_questions(analysis: dict) -> dict:
    """Return structured questions (Q1 counterfactual, Q2 execution-trace, Q3 bug diagnosis, Q4 adaptive follow-up, Q5 patch consequence)."""
    funcs_by_id = {f["id"]: f for f in analysis["functions"]}
    lang = analysis.get("language", "python")

    if lang == "python" and "auth.verify_token" in funcs_by_id and "fees.calculate_fee" in funcs_by_id:
        vt = funcs_by_id.get("auth.verify_token", {})
        cf = funcs_by_id.get("fees.calculate_fee", {})
        tr = funcs_by_id.get("ledger.transfer", {})
        questions = [
            {
                "id": "Q1",
                "type": "counterfactual",
                "weight_group": "trace",
                "target": f"auth.py :: verify_token (line {vt.get('line', 18)})",
                "prompt": "What breaks if `verify_token` returns `user_id` even when `current > expires`?",
                "options": [
                    {"key": "A", "text": "`api.post_transfer` accepts expired tokens and settles unauthorized transfers via `Ledger.transfer`."},
                    {"key": "B", "text": "`fees.calculate_fee` raises a ValueError because expired tokens pass a negative tier."},
                    {"key": "C", "text": "`AuditLog.verify_chain` crashes immediately due to a missing `prev_hash` field."},
                ],
                "correct": "A",
                "call_path": "api.post_transfer → auth.verify_token → ledger.transfer → audit.record",
                "explanation": "`api.post_transfer` trusts `verify_token(...) is None` as its sole session-expiry guard before calling `Ledger.transfer`.",
            },
            {
                "id": "Q2",
                "type": "execution-trace",
                "weight_group": "trace",
                "target": f"ledger.py :: transfer (line {tr.get('line', 34)})",
                "prompt": "Alice has balance `500.0`. If the balance guard is moved AFTER debiting or checks `< amount` instead of `< total_debit`, what happens on `transfer('alice', 'bob', 499.0, 'standard')`?",
                "options": [
                    {"key": "A", "text": "`InsufficientFundsError` is still raised and balance remains `500.0`."},
                    {"key": "B", "text": "The guard passes (`500 < 499` is False), `fee = 7.48` is subtracted too, and Alice's balance drops to `-6.48`."},
                    {"key": "C", "text": "`bob` receives `506.48` because the fee is credited to the recipient."},
                ],
                "correct": "B",
                "call_path": "ledger.transfer → fees.calculate_fee(499.0) = 7.48 → balance guard → debit",
                "explanation": "`total_debit = 499.0 + 7.48 = 506.48`. Checking only `< amount` allows the overdraft to `-6.48`.",
            },
            {
                "id": "Q3",
                "type": "bug-diagnosis",
                "weight_group": "diagnosis",
                "target": f"fees.py :: calculate_fee (line {cf.get('line', 4)})",
                "prompt": "Test `test_fee_calculation_and_minimum` fails with `AssertionError: 0.15 != 1.0`. Which module and rule caused this failure?",
                "options": [
                    {"key": "A", "text": "`auth.require_role`, because fees depend on RBAC permissions."},
                    {"key": "B", "text": "`fees.calculate_fee` dropped its `max(raw_fee, 1.0)` floor for the `standard` tier, so `$10 * 0.015 = 0.15` leaks through."},
                    {"key": "C", "text": "`audit.verify_chain`, because it rounds fees to 2 decimals."},
                ],
                "correct": "B",
                "call_path": "test_fee_calculation_and_minimum → fees.calculate_fee(10.0, 'standard')",
                "explanation": "On `amount = 10.0`, `raw_fee = 0.15`. Removing `max(raw_fee, 1.0)` breaks the minimum fee floor invariant.",
            },
            {
                "id": "Q4",
                "type": "adaptive-followup",
                "weight_group": "diagnosis",
                "target": "ledger.py → audit.py (downstream impact)",
                "prompt": "Follow-up: When `Ledger.transfer` rejects a transfer for insufficient funds, what MUST happen to the hash-chained `AuditLog`?",
                "options": [
                    {"key": "A", "text": "Nothing is recorded at all so the log stays empty."},
                    {"key": "B", "text": "It appends a `REJECTED_FUNDS` entry linked to `prev_hash` while keeping sender/recipient balances unchanged."},
                    {"key": "C", "text": "It deletes the previous audit entry to roll back the hash chain."},
                ],
                "correct": "B",
                "call_path": "ledger.transfer → audit.record('REJECTED_FUNDS') → prev_hash link intact",
                "explanation": "Rejection must still be auditable without mutating balances or breaking the SHA-256 chain.",
            },
            {
                "id": "Q5",
                "type": "patch-consequence",
                "weight_group": "consequence",
                "target": "Your Live Patch (expected behavior)",
                "prompt": "After restoring `if self.balances[sender] < total_debit:`, which statement holds true for a valid transfer of `200.0` (standard tier) from Alice (`500.0`) to Bob (`100.0`)?",
                "options": [
                    {"key": "A", "text": "Alice becomes `297.0`, Bob becomes `300.0`, and `verify_chain()` returns `True`."},
                    {"key": "B", "text": "Alice becomes `300.0`, Bob becomes `297.0`, and `daily_spent` stays `0.0`."},
                    {"key": "C", "text": "Alice becomes `297.0`, Bob becomes `303.0`, and fee is ignored."},
                ],
                "correct": "A",
                "call_path": "api.post_transfer → ledger.transfer → balances + daily_spent + audit.verify_chain",
                "explanation": "Fee is `200 * 0.015 = 3.0`. Sender pays `203.0` (`297.0` left), recipient gets `200.0` (`300.0` total), chain stays valid.",
            },
        ]
        return {
            "questions": questions,
            "rationale_keywords": ["fee", "total_debit", "balance", "negative", "guard", "insufficient", "overdraft"],
            "rationale_prompt": "In 1 short sentence, explain why your patch prevents the bug (technical facts only — writing style is NOT penalized).",
        }

    if lang == "javascript" and "checkout.processCheckout" in funcs_by_id:
        questions = [
            {
                "id": "Q1",
                "type": "counterfactual",
                "weight_group": "trace",
                "target": "auth.mjs :: validateSession (line 3)",
                "prompt": "What breaks if `validateSession` skips checking `nowMs > session.expiresAt`?",
                "options": [
                    {"key": "A", "text": "`processCheckout` authorizes expired sessions and mutates `stockMap` in `reserveStock`."},
                    {"key": "B", "text": "`applyDiscount` throws a syntax error on valid coupons."},
                    {"key": "C", "text": "`calculateTotal` sets the tax rate to zero."},
                ],
                "correct": "A",
                "call_path": "checkout.processCheckout → auth.validateSession → inventory.reserveStock",
                "explanation": "`processCheckout` only calls `reserveStock` after `auth.valid` returns true.",
            },
            {
                "id": "Q2",
                "type": "execution-trace",
                "weight_group": "trace",
                "target": "pricing.mjs :: applyDiscount → calculateTotal",
                "prompt": "Trace `subtotal = 100`, `couponCode = 'WELCOME20'`, `taxRate = 0.18`. What does `calculateTotal` return?",
                "options": [
                    {"key": "A", "text": "`98.0` (tax on 100 minus 20 discount)."},
                    {"key": "B", "text": "`94.4` (`discount = 20`, `taxable = 80`, `tax = 14.4`, `total = 94.4`)."},
                    {"key": "C", "text": "`118.0` (coupon ignored)."},
                ],
                "correct": "B",
                "call_path": "applyDiscount(100, 'WELCOME20') = 20 → calculateTotal(100, 20, 0.18) = 94.4",
                "explanation": "Discount reduces the taxable base to 80 before applying 18% tax (`80 * 1.18 = 94.4`).",
            },
            {
                "id": "Q3",
                "type": "bug-diagnosis",
                "weight_group": "diagnosis",
                "target": "inventory.mjs :: reserveStock (line 3)",
                "prompt": "Checkout allows `qty = 3` when `stockMap.SKU1 = 2`, leaving stock at `-1`. Which check failed?",
                "options": [
                    {"key": "A", "text": "`if (available < qty)` was flipped to `if (available > qty)`, blocking valid orders and allowing oversells."},
                    {"key": "B", "text": "`validateSession` forgot to return `userId`."},
                    {"key": "C", "text": "`applyDiscount` capped discount at 30%."},
                ],
                "correct": "A",
                "call_path": "processCheckout → reserveStock(stockMap, 'SKU1', 3)",
                "explanation": "Flipping `<` to `>` reverses the stock guard invariant.",
            },
            {
                "id": "Q4",
                "type": "adaptive-followup",
                "weight_group": "diagnosis",
                "target": "checkout.mjs :: processCheckout",
                "prompt": "Follow-up: If `reserveStock` throws `Insufficient stock`, what HTTP-like status does `processCheckout` return and what happens to `stockMap`?",
                "options": [
                    {"key": "A", "text": "Status `400` with error message, and `stockMap` stays unchanged at its original count."},
                    {"key": "B", "text": "Status `401` and `stockMap` is deleted."},
                    {"key": "C", "text": "Status `200` and stock resets to `0`."},
                ],
                "correct": "A",
                "call_path": "processCheckout try/catch → reserveStock throw → { status: 400 }",
                "explanation": "The guard throws before decrementing `stockMap[sku]`, and `processCheckout` catches it as status 400.",
            },
            {
                "id": "Q5",
                "type": "patch-consequence",
                "weight_group": "consequence",
                "target": "Your Live Patch (expected behavior)",
                "prompt": "After fixing the bug in `cartguard_js`, what happens on a valid order of `qty = 2, unitPrice = 100, SAVE10` with starting stock `5`?",
                "options": [
                    {"key": "A", "text": "Returns status `200`, `total = 212.4`, and `stockMap.SKU1` becomes `3`."},
                    {"key": "B", "text": "Returns status `400`, because `5 < 2`."},
                    {"key": "C", "text": "Returns status `200`, `total = 236.0`, and stock stays `5`."},
                ],
                "correct": "A",
                "call_path": "reserveStock(5→3) → applyDiscount(200→20) → calculateTotal(200, 20, 0.18) = 212.4",
                "explanation": "`200 - 20 = 180`; `180 * 1.18 = 212.4`; stock decrements `5 → 3`.",
            },
        ]
        return {
            "questions": questions,
            "rationale_keywords": ["stock", "available", "qty", "negative", "oversell", "guard", "discount", "tax", "expires"],
            "rationale_prompt": "In 1 short sentence, explain why your patch restores the invariant (writing style is NOT penalized).",
        }

    # Dynamic call-graph fallback for arbitrary Python / JS / TS repos
    questions = []
    used = set()
    for edge in analysis["call_edges"][:8]:
        if len(questions) >= 3:
            break
        src, dst = edge["source"], edge["target"]
        if dst in used:
            continue
        used.add(dst)
        dst_info = funcs_by_id.get(dst, {})
        other_funcs = [f["id"] for f in analysis["functions"] if f["id"] not in {src, dst}]
        decoy1 = other_funcs[0] if other_funcs else "unrelated_helper"
        decoy2 = other_funcs[1] if len(other_funcs) > 1 else "config_loader"
        qtype = ["counterfactual", "execution-trace", "bug-diagnosis"][len(questions)]
        questions.append({
            "id": f"Q{len(questions) + 1}",
            "type": qtype,
            "weight_group": "trace" if len(questions) < 2 else "diagnosis",
            "target": f"{dst_info.get('file', dst)} :: {dst_info.get('name', dst)} (line {dst_info.get('line', 1)})",
            "prompt": f"Which caller directly breaks if `{dst}` raises an error or returns an unexpected value?",
            "options": [
                {"key": "A", "text": f"`{src}` — directly invokes `{dst}` along its execution path."},
                {"key": "B", "text": f"`{decoy1}` — no direct edge in the static call graph."},
                {"key": "C", "text": f"`{decoy2}` — isolated from `{dst}` in the dependency map."},
            ],
            "correct": "A",
            "call_path": f"{src} → {dst}",
            "explanation": f"Derived directly from static call edge `{src}` → `{dst}`.",
        })
    return {
        "questions": questions,
        "rationale_keywords": ["guard", "condition", "return", "error", "test", "boundary", "caller", "fix"],
        "rationale_prompt": "Briefly explain what your patch changed and why the failing test now passes.",
    }


def grade_trace_answers(
    questions: list[dict],
    answers: dict[str, str],
    rationale_text: str = "",
    rationale_keywords: list[str] | None = None,
) -> dict:
    """Grade all questions deterministically and evaluate technical rationale facts (not writing style)."""
    results = []
    group_totals: dict[str, int] = {"trace": 0, "diagnosis": 0, "consequence": 0}
    group_correct: dict[str, int] = {"trace": 0, "diagnosis": 0, "consequence": 0}

    correct_count = 0
    for q in questions:
        grp = q.get("weight_group", "trace")
        group_totals[grp] = group_totals.get(grp, 0) + 1
        chosen = (answers.get(q["id"]) or "").strip().upper()
        is_ok = chosen == q["correct"]
        if is_ok:
            correct_count += 1
            group_correct[grp] = group_correct.get(grp, 0) + 1
        results.append({
            "id": q["id"],
            "type": q.get("type", "counterfactual"),
            "weight_group": grp,
            "target": q["target"],
            "chosen": chosen or None,
            "correct": q["correct"],
            "passed": is_ok,
            "call_path": q["call_path"],
            "explanation": q["explanation"],
        })

    # Optional technical rationale check (counts concrete domain invariants mentioned, never style)
    clean_text = (rationale_text or "").strip().lower()
    words = re.findall(r"[a-z_][a-z0-9_]*", clean_text)
    kws = rationale_keywords or []
    matched_kws = sorted({k for k in kws if k in clean_text})
    if not clean_text:
        rationale_ratio = 0.0
        rationale_note = "No written explanation submitted (MCQ consequence check still counted)."
    elif len(matched_kws) >= 2:
        rationale_ratio = 1.0
        rationale_note = f"Identified concrete invariant terms: {', '.join(matched_kws[:4])}."
    elif len(matched_kws) == 1 or len(words) >= 5:
        rationale_ratio = 0.6
        rationale_note = f"Partial invariant detail ({', '.join(matched_kws) if matched_kws else 'general description'})."
    else:
        rationale_ratio = 0.2
        rationale_note = "Explanation too brief to verify specific invariant."

    return {
        "score": correct_count,
        "total": len(questions),
        "percent": round((correct_count / max(1, len(questions))) * 100),
        "group_totals": group_totals,
        "group_correct": group_correct,
        "rationale_ratio": rationale_ratio,
        "rationale_matched_keywords": matched_kws,
        "rationale_note": rationale_note,
        "results": results,
    }
