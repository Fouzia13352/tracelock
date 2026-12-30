// Pricing, coupon, and tax policy calculations for CartGuard checkout service.

export function applyDiscount(subtotal, couponCode) {
  if (subtotal <= 0) throw new Error("Subtotal must be positive");
  const coupons = {
    SAVE10: 0.1,
    WELCOME20: 0.2,
    STUDENT15: 0.15,
  };
  const rate = coupons[couponCode] ?? 0;
  const discount = Number((subtotal * rate).toFixed(2));
  // Cap discount at 30% of subtotal to protect gross margin
  const maxDiscount = Number((subtotal * 0.3).toFixed(2));
  return Math.min(discount, maxDiscount);
}

export function calculateTotal(subtotal, discount, taxRate = 0.18) {
  const taxable = Math.max(0, subtotal - discount);
  const tax = Number((taxable * taxRate).toFixed(2));
  return Number((taxable + tax).toFixed(2));
}
