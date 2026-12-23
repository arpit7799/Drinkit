import type { CategoryResponse } from "../types/storefront";
import { resolveProductImage } from "../utils/images";

interface CategoryGridProps {
  categories: CategoryResponse[];
  onSelectCategory: (slug: string) => void;
}

export function CategoryGrid({ categories, onSelectCategory }: CategoryGridProps) {
  return (
    <section className="cat-grid">
      {categories.map((c) => (
        <button
          key={c.id}
          className="cat-tile"
          onClick={() => onSelectCategory(c.slug)}
        >
          <div className="cat-tile-box">
            <img
              src={resolveProductImage("", c.regulated_class, c.is_parody)}
              alt={c.name}
              loading="lazy"
            />
          </div>
          <span>{c.name}</span>
        </button>
      ))}
    </section>
  );
}
