"""Subtle AST-guided fault injection for Python & JavaScript/TypeScript repositories."""
from __future__ import annotations

import difflib
from dataclasses import dataclass


@dataclass
class FaultTemplate:
    fault_id: str
    title: str
    file: str
    function: str
    line_hint: int
    original_snippet: str
    faulty_snippet: str
    category: str
    description: str
    hint: str


BUILTIN_FAULTS: list[FaultTemplate] = [
    # Python fintech ledger faults
    FaultTemplate(
        fault_id="F-LEDGER-FEE-BYPASS",
        title="Omit platform fee from balance sufficiency guard",
        file="ledger.py",
        function="transfer",
        line_hint=47,
        original_snippet="        if self.balances[sender] < total_debit:",
        faulty_snippet="        if self.balances[sender] < amount:",
        category="invariant-bypass",
        description=(
            "The balance check now compares sender balance against `amount` instead of "
            "`total_debit` (`amount + fee`). Transfers near a user's full balance slip past "
            "the guard and drive the account negative once the fee is subtracted."
        ),
        hint="Compare what is checked before debiting vs. what is actually subtracted on line 51.",
    ),
    FaultTemplate(
        fault_id="F-AUTH-EXPIRY-FLIP",
        title="Invert session token expiration check",
        file="auth.py",
        function="verify_token",
        line_hint=33,
        original_snippet="    if current > expires:",
        faulty_snippet="    if current < expires:",
        category="auth-boundary",
        description=(
            "The expiry comparator is inverted from `>` to `<`, causing freshly issued "
            "valid tokens to be rejected while expired tokens are silently accepted."
        ),
        hint="Trace what happens when `now=1030` and `expires=1060` in `verify_token`.",
    ),
    FaultTemplate(
        fault_id="F-FEES-MIN-DROP",
        title="Disable minimum fee floor on standard tier",
        file="fees.py",
        function="calculate_fee",
        line_hint=15,
        original_snippet="        return max(raw_fee, 1.0)",
        faulty_snippet="        return raw_fee",
        category="policy-logic",
        description=(
            "Small standard-tier transfers no longer enforce the $1.00 minimum fee floor, "
            "silently under-charging micro-transfers."
        ),
        hint="Check what `calculate_fee(10.0, 'standard')` returns when `raw_fee` is 0.15.",
    ),
    # JavaScript checkout faults
    FaultTemplate(
        fault_id="F-JS-STOCK-GUARD",
        title="Allow checkout to reserve more stock than available",
        file="inventory.mjs",
        function="reserveStock",
        line_hint=6,
        original_snippet="  if (available < qty) {",
        faulty_snippet="  if (available > qty) {",
        category="state-flow",
        description=(
            "The inventory guard comparator is inverted from `<` to `>`, causing valid orders "
            "to fail while over-sold orders drive remaining stock negative."
        ),
        hint="Trace `reserveStock({ SKU1: 2 }, 'SKU1', 3)` on line 6.",
    ),
    FaultTemplate(
        fault_id="F-JS-TAX-BASE",
        title="Apply tax before subtracting coupon discount",
        file="pricing.mjs",
        function="calculateTotal",
        line_hint=17,
        original_snippet="  const taxable = Math.max(0, subtotal - discount);",
        faulty_snippet="  const taxable = Math.max(0, subtotal);",
        category="policy-logic",
        description=(
            "Tax is now computed on the full pre-discount subtotal instead of the discounted "
            "amount, silently overcharging every customer who uses a coupon."
        ),
        hint="Inspect line 17 in `calculateTotal` — should `discount` reduce `taxable`?",
    ),
    FaultTemplate(
        fault_id="F-JS-AUTH-EXPIRY",
        title="Accept expired checkout sessions",
        file="auth.mjs",
        function="validateSession",
        line_hint=7,
        original_snippet="  if (nowMs > session.expiresAt) {",
        faulty_snippet="  if (nowMs < session.expiresAt) {",
        category="auth-boundary",
        description=(
            "Inverted expiration comparison causes expired sessions to pass checkout "
            "authorization while active sessions are blocked."
        ),
        hint="Trace `validateSession({ userId: 'u1', expiresAt: 1000 }, 1500)`.",
    ),
]


def _make_diff(file_name: str, original: str, mutated: str) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            mutated.splitlines(keepends=True),
            fromfile=f"a/{file_name}",
            tofile=f"b/{file_name}",
            n=2,
        )
    )


def list_faults_for_repo(files_map: dict[str, str]) -> list[dict]:
    """Return applicable faults (catalog matches first, then generic comparison flips for Py/JS/TS)."""
    applicable: list[dict] = []
    for tpl in BUILTIN_FAULTS:
        if tpl.file in files_map and tpl.original_snippet in files_map[tpl.file]:
            applicable.append({
                "fault_id": tpl.fault_id,
                "title": tpl.title,
                "file": tpl.file,
                "function": tpl.function,
                "line_hint": tpl.line_hint,
                "category": tpl.category,
                "description": tpl.description,
                "hint": tpl.hint,
                "original_snippet": tpl.original_snippet,
                "faulty_snippet": tpl.faulty_snippet,
            })
    if applicable:
        return applicable

    replacements = [(" < ", " <= "), (" > ", " < "), (" == ", " != "), (" === ", " !== "), (" >= ", " > ")]
    for rel_path, content in sorted(files_map.items()):
        if "test" in rel_path.lower() or "spec" in rel_path.lower():
            continue
        for idx, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#") or stripped.startswith("//"):
                continue
            if not (stripped.startswith("if ") or stripped.startswith("if(")):
                continue
            for old, new in replacements:
                if old in line:
                    mutated_line = line.replace(old, new, 1)
                    applicable.append({
                        "fault_id": f"F-AUTO-{rel_path.replace('/', '_')}-{idx}",
                        "title": f"Flip comparison operator `{old.strip()}` → `{new.strip()}` in {rel_path}",
                        "file": rel_path,
                        "function": "conditional-guard",
                        "line_hint": idx,
                        "category": "auto-mutation",
                        "description": f"Automated boundary mutation on line {idx} of `{rel_path}`.",
                        "hint": f"Inspect the boundary condition on line {idx} of `{rel_path}`.",
                        "original_snippet": line,
                        "faulty_snippet": mutated_line,
                    })
                    if len(applicable) >= 3:
                        return applicable
                    break
    return applicable


def apply_fault(original_source: str, fault: dict) -> tuple[str, str]:
    orig_snip = fault["original_snippet"]
    bad_snip = fault["faulty_snippet"]
    if orig_snip not in original_source:
        raise ValueError(f"Fault snippet not found in target file: {fault['file']}")
    mutated = original_source.replace(orig_snip, bad_snip, 1)
    diff = _make_diff(fault["file"], original_source, mutated)
    return mutated, diff
