// Session guard and checkout authorization boundary.

export function validateSession(session, nowMs = Date.now()) {
  if (!session || !session.userId || !session.expiresAt) {
    return { valid: false, reason: "Missing session fields" };
  }
  if (nowMs > session.expiresAt) {
    return { valid: false, reason: "Session expired" };
  }
  return { valid: true, userId: session.userId };
}
