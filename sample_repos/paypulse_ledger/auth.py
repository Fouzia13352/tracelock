"""Authentication and session token validation for PayPulse Ledger."""
import hashlib
import hmac
import time

SECRET_KEY = "paypulse-demo-signing-key"


def sign_token(user_id: str, ttl_seconds: int = 3600, now: int | None = None) -> str:
    """Create a signed expiring session token."""
    issued = int(time.time()) if now is None else int(now)
    expires = issued + ttl_seconds
    payload = f"{user_id}:{expires}"
    sig = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()[:16]
    return f"{payload}:{sig}"


def verify_token(token: str, now: int | None = None) -> str | None:
    """Validate signature and expiry. Returns user_id if valid, else None."""
    if not token or token.count(":") != 2:
        return None
    user_id, exp_str, provided_sig = token.split(":", 2)
    try:
        expires = int(exp_str)
    except ValueError:
        return None

    payload = f"{user_id}:{expires}"
    expected_sig = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()[:16]
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None

    current = int(time.time()) if now is None else int(now)
    if current > expires:
        return None
    return user_id


def require_role(user_roles: dict[str, list[str]], user_id: str, role: str) -> bool:
    """Check whether an authenticated user holds the required role."""
    roles = user_roles.get(user_id, [])
    return role in roles
