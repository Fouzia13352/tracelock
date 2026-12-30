"""Core account ledger engine managing balances, fees, and invariants."""
from audit import AuditLog
from fees import calculate_fee, exceeds_daily_limit


class InsufficientFundsError(Exception):
    pass


class LimitExceededError(Exception):
    pass


class Ledger:
    """Atomic in-memory double-entry style balance ledger."""

    def __init__(self, daily_limit: float = 5000.0) -> None:
        self.balances: dict[str, float] = {}
        self.daily_spent: dict[str, float] = {}
        self.daily_limit = daily_limit
        self.audit = AuditLog()

    def create_account(self, user_id: str, opening_balance: float = 0.0) -> None:
        if opening_balance < 0:
            raise ValueError("Opening balance cannot be negative")
        self.balances[user_id] = round(opening_balance, 2)
        self.daily_spent[user_id] = 0.0

    def get_balance(self, user_id: str) -> float:
        if user_id not in self.balances:
            raise KeyError(f"Unknown account: {user_id}")
        return round(self.balances[user_id], 2)

    def transfer(self, sender: str, recipient: str, amount: float, tier: str = "standard") -> dict:
        if amount <= 0:
            raise ValueError("Amount must be greater than zero")
        if sender == recipient:
            raise ValueError("Cannot transfer to same account")
        if sender not in self.balances or recipient not in self.balances:
            raise KeyError("Both sender and recipient accounts must exist")

        fee = calculate_fee(amount, tier)
        total_debit = round(amount + fee, 2)

        if exceeds_daily_limit(self.daily_spent[sender], amount, self.daily_limit):
            self.audit.record(sender, recipient, amount, fee, "REJECTED_LIMIT")
            raise LimitExceededError("Daily transfer limit exceeded")

        if self.balances[sender] < total_debit:
            self.audit.record(sender, recipient, amount, fee, "REJECTED_FUNDS")
            raise InsufficientFundsError("Insufficient funds for amount plus fee")

        self.balances[sender] = round(self.balances[sender] - total_debit, 2)
        self.balances[recipient] = round(self.balances[recipient] + amount, 2)
        self.daily_spent[sender] = round(self.daily_spent[sender] + amount, 2)

        return self.audit.record(sender, recipient, amount, fee, "SETTLED")
