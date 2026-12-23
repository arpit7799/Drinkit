import { Clock } from "lucide-react";
import type { StorefrontProductCard } from "../types/storefront";
import { resolveProductImage } from "../utils/images";

interface ProductCardProps {
  item: StorefrontProductCard;
  etaMinutes: number;
  qty: number;
  onUpdateQty: (item: StorefrontProductCard, delta: number) => void;
}

export function ProductCard({ item, etaMinutes, qty, onUpdateQty }: ProductCardProps) {
  const img = resolveProductImage(item.slug, item.regulated_class, item.is_parody);
  const priceLabel = item.price_minor !== null ? `₹${Math.round(item.price_minor / 100)}` : "₹--";

  return (
    <article className="product-card" title={item.parody_disclaimer ?? undefined}>
      <div>
        <div className="prod-img-wrap">
          {item.is_parody && <span className="prank-ribbon">PRANK</span>}
          {item.min_age_required > 0 && (
            <span className="age-ribbon">{item.min_age_required}+</span>
          )}
          <img src={img} alt={item.name} loading="lazy" decoding="async" />
        </div>
        <div className="eta-chip">
          <Clock size={10} />
          <span>{etaMinutes} MINS</span>
        </div>
        <div className="prod-title">{item.name}</div>
        <div className="prod-unit">{item.variant_name}</div>
      </div>

      <div className="prod-foot">
        <div className="prod-price">{priceLabel}</div>
        {qty > 0 ? (
          <div className="stepper">
            <button onClick={() => onUpdateQty(item, -1)} aria-label="Decrease quantity">
              −
            </button>
            <span>{qty}</span>
            <button onClick={() => onUpdateQty(item, 1)} aria-label="Increase quantity">
              +
            </button>
          </div>
        ) : (
          <button className="add-btn" onClick={() => onUpdateQty(item, 1)}>
            ADD
          </button>
        )}
      </div>
    </article>
  );
}
