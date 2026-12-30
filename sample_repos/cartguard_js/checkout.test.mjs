import test from "node:test";
import assert from "node:assert/strict";
import { processCheckout } from "./checkout.mjs";
import { validateSession } from "./auth.mjs";
import { applyDiscount, calculateTotal } from "./pricing.mjs";

test("rejects expired checkout session", () => {
  const res = validateSession({ userId: "u1", expiresAt: 1000 }, 1500);
  assert.equal(res.valid, false);
});

test("applies coupon and computes tax on discounted subtotal", () => {
  const discount = applyDiscount(100, "WELCOME20");
  assert.equal(discount, 20);
  assert.equal(calculateTotal(100, discount, 0.18), 94.4);
});

test("blocks checkout when stock is insufficient", () => {
  const stock = { SKU1: 2 };
  const res = processCheckout({
    session: { userId: "u1", expiresAt: 5000 },
    stockMap: stock,
    sku: "SKU1",
    qty: 3,
    unitPrice: 50,
    couponCode: "SAVE10",
    nowMs: 1000,
  });
  assert.equal(res.status, 400);
  assert.equal(stock.SKU1, 2);
});

test("completes valid checkout and reserves stock", () => {
  const stock = { SKU1: 5 };
  const res = processCheckout({
    session: { userId: "u1", expiresAt: 5000 },
    stockMap: stock,
    sku: "SKU1",
    qty: 2,
    unitPrice: 100,
    couponCode: "SAVE10",
    nowMs: 1000,
  });
  assert.equal(res.status, 200);
  assert.equal(res.total, 212.4);
  assert.equal(stock.SKU1, 3);
});
