"""HTTP-style route handler layer connecting auth and ledger services."""
from auth import verify_token
from ledger import InsufficientFundsError, Ledger, LimitExceededError


class PaymentAPI:
    """Thin API controller delegating verified calls to Ledger."""

    def __init__(self, ledger: Ledger) -> None:
        self.ledger = ledger

    def post_transfer(self, token: str, recipient: str, amount: float, tier: str = "standard", now: int | None = None) -> dict:
        sender = verify_token(token, now=now)
        if sender is None:
            return {"status": 401, "error": "Unauthorized or expired token"}

        try:
            receipt = self.ledger.transfer(sender, recipient, amount, tier=tier)
            return {"status": 200, "data": receipt, "sender_balance": self.ledger.get_balance(sender)}
        except (ValueError, KeyError) as exc:
            return {"status": 400, "error": str(exc)}
        except (InsufficientFundsError, LimitExceededError) as exc:
            return {"status": 403, "error": str(exc)}
