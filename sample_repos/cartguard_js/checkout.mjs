// Primary checkout API handler coordinating auth, inventory, and pricing.
import { validateSession } from "./auth.mjs";
import { reserveStock } from "./inventory.mjs";
import { applyDiscount, calculateTotal } from "./pricing.mjs";

export function processCheckout({ session, stockMap, sku, qty, unitPrice, couponCode, nowMs }) {
  const auth = validateSession(session, nowMs);
  if (!auth.valid) {
    return { status: 401, error: auth.reason };
  }

  try {
    const remainingStock = reserveStock(stockMap, sku, qty);
    const subtotal = Number((qty * unitPrice).toFixed(2));
    const discount = applyDiscount(subtotal, couponCode);
    const total = calculateTotal(subtotal, discount);
    return { status: 200, userId: auth.userId, sku, qty, subtotal, discount, total, remainingStock };
  } catch (err) {
    return { status: 400, error: err.message };
  }
}
