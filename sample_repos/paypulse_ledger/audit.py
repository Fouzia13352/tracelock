"""Immutable audit trail recorder for financial transfers."""
import hashlib
import json
import time


class AuditLog:
    """Hash-chained append-only audit log for transfer events."""

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def record(self, sender: str, recipient: str, amount: float, fee: float, status: str) -> dict:
        prev_hash = self.entries[-1]["hash"] if self.entries else "0" * 64
        body = {
            "index": len(self.entries),
            "timestamp": round(time.time(), 3),
            "sender": sender,
            "recipient": recipient,
            "amount": round(amount, 2),
            "fee": round(fee, 2),
            "status": status,
            "prev_hash": prev_hash,
        }
        canonical = json.dumps(body, sort_keys=True)
        entry_hash = hashlib.sha256(canonical.encode()).hexdigest()
        entry = {**body, "hash": entry_hash}
        self.entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        """Verify no audit record has been altered or removed."""
        prev_hash = "0" * 64
        for idx, entry in enumerate(self.entries):
            if entry["index"] != idx or entry["prev_hash"] != prev_hash:
                return False
            body = {k: v for k, v in entry.items() if k != "hash"}
            recomputed = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            if recomputed != entry["hash"]:
                return False
            prev_hash = entry["hash"]
        return True
