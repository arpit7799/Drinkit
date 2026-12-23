export interface CategoryResponse {
  id: string;
  name: string;
  slug: string;
  parent_id: string | null;
  regulated_class: string;
  min_age_required: number;
  is_parody: boolean;
  is_active: boolean;
  sort_order: number;
}

export interface StorefrontETAResponse {
  serviceable: boolean;
  postal_code: string;
  dark_store_id: string | null;
  dark_store_code: string | null;
  dark_store_name: string | null;
  eta_minutes: number;
  eta_label: string;
  active_queue_tasks: number;
  available_couriers: number;
  is_late_night: boolean;
  surge_reason: string | null;
}

export interface StorefrontBanner {
  id: string;
  title: string;
  subtitle: string;
  badge: string;
  cta_category_slug: string | null;
  theme_color: string;
}

export interface StorefrontProductCard {
  product_id: string;
  variant_id: string;
  sku: string;
  name: string;
  slug: string;
  brand: string | null;
  variant_name: string;
  price_minor: number | null;
  currency_code: string;
  in_stock: boolean;
  stock_quantity: string;
  is_alcoholic: boolean;
  regulated_class: string;
  min_age_required: number;
  is_parody: boolean;
  parody_disclaimer: string | null;
}

export interface StorefrontSection {
  key: string;
  title: string;
  subtitle: string;
  items: StorefrontProductCard[];
}

export interface StorefrontHomeResponse {
  eta: StorefrontETAResponse;
  banners: StorefrontBanner[];
  categories: CategoryResponse[];
  sections: StorefrontSection[];
}

export interface FeeQuote {
  subtotal_minor: number;
  base_delivery_fee_minor: number;
  small_cart_fee_minor: number;
  handling_fee_minor: number;
  surge_fee_minor: number;
  surge_reason: string | null;
  vip_delivery_waived_minor: number;
  effective_delivery_fee_minor: number;
  total_fees_minor: number;
  nudge_message: string | null;
}

export interface CartEntry {
  item: StorefrontProductCard;
  qty: number;
}
