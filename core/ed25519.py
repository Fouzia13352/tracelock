"""Pure-Python RFC 8032 Ed25519 public-key signing & verification (zero external deps)."""
from __future__ import annotations

import hashlib

# Ed25519 curve constants (RFC 8032 Section 5.1)
_B = 256
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493


def _inv(z: int) -> int:
    return pow(z, _Q - 2, _Q)


_D = (-121665 * _inv(121666)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * _inv(_D * y * y + 1) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * _inv(5)) % _Q
_BX = _xrecover(_BY)
_BASE = (_BX % _Q, _BY % _Q, 1, (_BX * _BY) % _Q)
_IDENT = (0, 1, 1, 0)


def _edwards_add(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = ((y1 - x1) * (y2 - x2)) % _Q
    b = ((y1 + x1) * (y2 + x2)) % _Q
    c = (2 * t1 * t2 * _D) % _Q
    d = (2 * z1 * z2) % _Q
    e = (b - a) % _Q
    f = (d - c) % _Q
    g = (d + c) % _Q
    h = (b + a) % _Q
    return ((e * f) % _Q, (g * h) % _Q, (f * g) % _Q, (e * h) % _Q)


def _scalarmult(p: tuple[int, int, int, int], e: int) -> tuple[int, int, int, int]:
    r = _IDENT
    addend = p
    while e > 0:
        if e & 1:
            r = _edwards_add(r, addend)
        addend = _edwards_add(addend, addend)
        e >>= 1
    return r


def _encodepoint(p: tuple[int, int, int, int]) -> bytes:
    x, y, z, _ = p
    zi = _inv(z)
    xp = (x * zi) % _Q
    yp = (y * zi) % _Q
    bits = yp | ((xp & 1) << 255)
    return bits.to_bytes(32, "little")


def _decodepoint(s: bytes) -> tuple[int, int, int, int]:
    if len(s) != 32:
        raise ValueError("Invalid Ed25519 point length")
    y_int = int.from_bytes(s, "little")
    sign = (y_int >> 255) & 1
    y = y_int & ((1 << 255) - 1)
    if y >= _Q:
        raise ValueError("Invalid Ed25519 point y coordinate")
    xx = (y * y - 1) * _inv(_D * y * y + 1) % _Q
    if xx == 0:
        if sign:
            raise ValueError("Invalid Ed25519 sign bit")
        x = 0
    else:
        x = pow(xx, (_Q + 3) // 8, _Q)
        if (x * x - xx) % _Q != 0:
            x = (x * _I) % _Q
        if (x * x - xx) % _Q != 0:
            raise ValueError("Point does not lie on Ed25519 curve")
        if (x & 1) != sign:
            x = _Q - x
    return (x, y, 1, (x * y) % _Q)


def _hint(m: bytes) -> int:
    return int.from_bytes(hashlib.sha512(m).digest(), "little")


def _clamp(h: bytes) -> int:
    a = bytearray(h[:32])
    a[0] &= 248
    a[31] &= 127
    a[31] |= 64
    return int.from_bytes(a, "little")


def public_key_from_seed(seed: bytes) -> bytes:
    """Derive 32-byte Ed25519 public key from a 32-byte private seed."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = _clamp(h)
    return _encodepoint(_scalarmult(_BASE, a))


def sign(message: bytes, seed: bytes) -> bytes:
    """Sign message using 32-byte Ed25519 private seed; returns 64-byte signature."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = _clamp(h)
    prefix = h[32:64]
    pk = _encodepoint(_scalarmult(_BASE, a))
    r = _hint(prefix + message) % _L
    r_point = _encodepoint(_scalarmult(_BASE, r))
    k = _hint(r_point + pk + message) % _L
    s = (r + k * a) % _L
    return r_point + s.to_bytes(32, "little")


def verify(message: bytes, signature: bytes, public_key: bytes) -> bool:
    """Verify 64-byte Ed25519 signature using 32-byte public key."""
    if len(signature) != 64 or len(public_key) != 32:
        return False
    try:
        a_point = _decodepoint(public_key)
        r_bytes = signature[:32]
        r_point = _decodepoint(r_bytes)
        s = int.from_bytes(signature[32:], "little")
        if s >= _L:
            return False
    except ValueError:
        return False
    k = _hint(r_bytes + public_key + message) % _L
    lhs = _scalarmult(_BASE, s)
    rhs = _edwards_add(r_point, _scalarmult(a_point, k))
    return _encodepoint(lhs) == _encodepoint(rhs)
