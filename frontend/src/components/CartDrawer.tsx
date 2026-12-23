import { useEffect, useRef } from "react";
import type { CartEntry, FeeQuote, StorefrontProductCard } from "../types/storefront";

interface CartDrawerProps {
  open: boolean;
  etaLabel: string;
  entries: CartEntry[];
  quote: FeeQuote | null;
  onClose: () => void;
  onUpdateQty: (item: StorefrontProductCard, delta: number) => void;
  onCheckout: () => void;
}

export function CartDrawer({
  open,
  etaLabel,
  entries,
  quote,
  onClose,
  onUpdateQty,
  onCheckout,
}: CartDrawerProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open && !dlg.open) dlg.showModal();
    if (!open && dlg.open) dlg.close();
  }, [open]);

  const subtotal = entries.reduce(
    (sum, e) => sum + (e.item.price_minor ?? 0) * e.qty,
    0
  );
  const grandTotal = subtotal + (quote?.total_fees_minor ?? 0);

  return (
    <dialog
      ref={dialogRef}
      className="cart-drawer"
      {...({ closedby: "any" } as Record<string, string>)}
      aria-label="My Cart"
      onClose={onClose}
    >
      <div className="drawer-head">
        <span>My Cart</span>
        <button
          aria-label="Close cart"
          style={{ background: "none", border: "none", fontSize: 20, cursor: "pointer" }}
          onClick={onClose}
        >
          ✕
        </button>
      </div>
      <div className="drawer-eta">⏱ {etaLabel}</div>

      <div className="drawer-body">
        {quote?.nudge_message && entries.length > 0 && (
          <div className="nudge-box">{quote.nudge_message}</div>
        )}

        <div className="drawer-card">
          {entries.length === 0 ? (
            <p style={{ margin: 0, color: "#666" }}>Your cart is empty.</p>
          ) : (
            entries.map(({ item, qty }) => (
              <div
                key={item.variant_id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginBottom: 10,
                }}
              >
                <div>
                  <div style={{ fontSize: 13, fontWeight: 700 }}>{item.name}</div>
                  <div style={{ fontSize: 11, color: "#666" }}>
                    {item.variant_name} • ₹{Math.round((item.price_minor ?? 0) / 100)}
                  </div>
                </div>
                <div className="stepper">
                  <button onClick={() => onUpdateQty(item, -1)}>−</button>
                  <span>{qty}</span>
                  <button onClick={() => onUpdateQty(item, 1)}>+</button>
                </div>
              </div>
            ))
          )}
        </div>

        {entries.length > 0 && quote && (
          <div className="drawer-card">
            <div style={{ fontWeight: 800, fontSize: 14, marginBottom: 8 }}>
              Bill details
            </div>
            <div className="bill-row">
              <span>Items total</span>
              <span>₹{Math.round(subtotal / 100)}</span>
            </div>
            <div className="bill-row">
              <span>Delivery charge</span>
              <span>₹{Math.round(quote.effective_delivery_fee_minor / 100)}</span>
            </div>
            <div className="bill-row">
              <span>Handling charge</span>
              <span>₹{Math.round(quote.handling_fee_minor / 100)}</span>
            </div>
            {quote.small_cart_fee_minor > 0 && (
              <div className="bill-row">
                <span>Small cart fee</span>
                <span>₹{Math.round(quote.small_cart_fee_minor / 100)}</span>
              </div>
            )}
            {quote.surge_fee_minor > 0 && (
              <div className="bill-row">
                <span>{quote.surge_reason || "Surge fee"}</span>
                <span>₹{Math.round(quote.surge_fee_minor / 100)}</span>
              </div>
            )}
            <div className="bill-row total">
              <span>Grand total</span>
              <span>₹{Math.round(grandTotal / 100)}</span>
            </div>
          </div>
        )}
      </div>

      <div className="drawer-foot">
        <button className="continue-btn" onClick={onCheckout}>
          Proceed to Checkout
        </button>
      </div>
    </dialog>
  );
}
