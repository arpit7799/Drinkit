import type { CartEntry, CategoryResponse, StorefrontProductCard } from "../types/storefront";
import { resolveProductImage } from "../utils/images";
import { ProductCard } from "./ProductCard";

interface CategorySplitViewProps {
  categories: CategoryResponse[];
  activeSlug: string;
  products: StorefrontProductCard[];
  etaMinutes: number;
  cart: Record<string, CartEntry>;
  onSelectCategory: (slug: string) => void;
  onUpdateQty: (item: StorefrontProductCard, delta: number) => void;
  onBackHome: () => void;
}

export function CategorySplitView({
  categories,
  activeSlug,
  products,
  etaMinutes,
  cart,
  onSelectCategory,
  onUpdateQty,
  onBackHome,
}: CategorySplitViewProps) {
  const activeCat = categories.find((c) => c.slug === activeSlug) ?? categories[0];

  const filtered = activeCat
    ? products.filter((p) => {
        if (activeCat.is_parody) return p.is_parody;
        return p.regulated_class === activeCat.regulated_class && !p.is_parody;
      })
    : products;

  const displayItems = filtered.length > 0 ? filtered : products;

  return (
    <div className="split-view">
      <aside className="split-sidebar">
        {categories.map((c) => (
          <button
            key={c.id}
            className={`side-cat ${activeCat && c.id === activeCat.id ? "active" : ""}`}
            onClick={() => onSelectCategory(c.slug)}
          >
            <img
              src={resolveProductImage("", c.regulated_class, c.is_parody)}
              alt={c.name}
              loading="lazy"
            />
            <span>{c.name}</span>
          </button>
        ))}
      </aside>

      <section className="split-main">
        <div className="split-main-head">
          <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800 }}>
            {activeCat ? activeCat.name : "All Products"}
          </h2>
          <button
            className="see-all"
            style={{ fontSize: 14 }}
            onClick={onBackHome}
          >
            ← Back to Home
          </button>
        </div>

        <div className="product-row">
          {displayItems.map((item) => (
            <ProductCard
              key={item.variant_id}
              item={item}
              etaMinutes={etaMinutes}
              qty={cart[item.variant_id]?.qty ?? 0}
              onUpdateQty={onUpdateQty}
            />
          ))}
        </div>
      </section>
    </div>
  );
}
