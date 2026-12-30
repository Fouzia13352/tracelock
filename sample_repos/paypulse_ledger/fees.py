"""Fee and daily limit policy calculations for PayPulse Ledger."""


def calculate_fee(amount: float, tier: str = "standard") -> float:
    """Compute platform transfer fee rounded to 2 decimals."""
    if amount <= 0:
        raise ValueError("Transfer amount must be positive")
    rates = {
        "standard": 0.015,
        "pro": 0.005,
        "institutional": 0.001,
    }
    rate = rates.get(tier, rates["standard"])
    raw_fee = round(amount * rate, 2)
    if tier == "standard":
        return max(raw_fee, 1.0)
    return raw_fee


def exceeds_daily_limit(spent_today: float, amount: float, daily_limit: float = 5000.0) -> bool:
    """Return True if adding amount would exceed the allowed daily cap."""
    return (spent_today + amount) > daily_limit
