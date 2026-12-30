"""Automated unit tests for PayPulse Ledger."""
import unittest

from api import PaymentAPI
from auth import sign_token, verify_token
from fees import calculate_fee, exceeds_daily_limit
from ledger import InsufficientFundsError, Ledger, LimitExceededError


class TestPayPulseLedger(unittest.TestCase):
    def setUp(self) -> None:
        self.ledger = Ledger(daily_limit=1000.0)
        self.ledger.create_account("alice", 500.0)
        self.ledger.create_account("bob", 100.0)
        self.api = PaymentAPI(self.ledger)

    def test_token_expiry_enforced(self) -> None:
        tok = sign_token("alice", ttl_seconds=60, now=1000)
        self.assertEqual(verify_token(tok, now=1030), "alice")
        self.assertIsNone(verify_token(tok, now=1061))

    def test_fee_calculation_and_minimum(self) -> None:
        self.assertEqual(calculate_fee(10.0, "standard"), 1.0)
        self.assertEqual(calculate_fee(200.0, "standard"), 3.0)
        self.assertEqual(calculate_fee(200.0, "pro"), 1.0)

    def test_transfer_debits_amount_plus_fee(self) -> None:
        tok = sign_token("alice", ttl_seconds=300, now=1000)
        resp = self.api.post_transfer(tok, "bob", 200.0, tier="standard", now=1050)
        self.assertEqual(resp["status"], 200)
        self.assertEqual(self.ledger.get_balance("alice"), 297.0)
        self.assertEqual(self.ledger.get_balance("bob"), 300.0)
        self.assertTrue(self.ledger.audit.verify_chain())

    def test_insufficient_funds_includes_fee(self) -> None:
        # Balance is 500.0; amount 499.0 + fee 7.48 = 506.48 > 500.0
        with self.assertRaises(InsufficientFundsError):
            self.ledger.transfer("alice", "bob", 499.0, tier="standard")
        self.assertEqual(self.ledger.get_balance("alice"), 500.0)
        self.assertEqual(self.ledger.audit.entries[-1]["status"], "REJECTED_FUNDS")

    def test_daily_limit_blocks_excess_transfer(self) -> None:
        self.assertTrue(exceeds_daily_limit(800.0, 250.0, 1000.0))
        self.ledger.create_account("whale", 5000.0)
        with self.assertRaises(LimitExceededError):
            self.ledger.transfer("whale", "bob", 1001.0)

    def test_unauthorized_token_rejected(self) -> None:
        resp = self.api.post_transfer("bad:999999:deadbeef", "bob", 50.0, now=1000)
        self.assertEqual(resp["status"], 401)
        self.assertEqual(self.ledger.get_balance("bob"), 100.0)


if __name__ == "__main__":
    unittest.main()
