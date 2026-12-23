import type { FeeQuote, StorefrontHomeResponse } from "../types/storefront";

export async function fetchStorefrontHome(postalCode: string): Promise<StorefrontHomeResponse> {
  const res = await fetch(
    `/api/v1/storefront/home?postal_code=${encodeURIComponent(postalCode)}`
  );
  if (!res.ok) {
    throw new Error(`Failed to load storefront (${res.status})`);
  }
  return (await res.json()) as StorefrontHomeResponse;
}

export async function fetchFeeQuote(
  subtotalMinor: number,
  postalCode: string,
  isRainSurge = false
): Promise<FeeQuote> {
  const res = await fetch(
    `/api/v1/catalog/fees/quote?subtotal_minor=${subtotalMinor}&postal_code=${encodeURIComponent(
      postalCode
    )}&is_rain_surge=${isRainSurge}`
  );
  if (!res.ok) {
    throw new Error(`Failed to load fee quote (${res.status})`);
  }
  return (await res.json()) as FeeQuote;
}
