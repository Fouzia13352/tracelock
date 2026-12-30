// Inventory reservation and stock guard.

export function reserveStock(stockMap, sku, qty) {
  if (qty <= 0) throw new Error("Quantity must be positive");
  const available = stockMap[sku] ?? 0;
  if (available < qty) {
    throw new Error(`Insufficient stock for ${sku}`);
  }
  stockMap[sku] = available - qty;
  return stockMap[sku];
}
