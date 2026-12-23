const SLUG_IMAGE_MAP: Record<string, string> = {
  "jameson-irish-whiskey-750": "/static/images/prod_whiskey.jpg",
  "marlboro-gold-pack-20": "/static/images/prod_cigarettes.jpg",
  "cohiba-robusto-single-cigar": "/static/images/prod_cigar.jpg",
  "golden-virginia-rolling-pouch": "/static/images/prod_rolling.svg",
  "parody-desi-ganja-oregano-prank": "/static/images/prod_prank_ganja.svg",
  "parody-royal-afeem-tea-resin-prank": "/static/images/prod_prank_afeem.svg",
  "schweppes-tonic-6pack": "/static/images/prod_tonic.svg",
};

export function resolveProductImage(
  slug: string,
  regulatedClass: string,
  isParody: boolean
): string {
  if (SLUG_IMAGE_MAP[slug]) {
    return SLUG_IMAGE_MAP[slug];
  }
  if (isParody || regulatedClass === "parody_novelty") {
    return "/static/images/prod_prank_ganja.svg";
  }
  switch (regulatedClass) {
    case "alcohol":
      return "/static/images/prod_whiskey.jpg";
    case "cigarettes":
      return "/static/images/prod_cigarettes.jpg";
    case "cigars":
      return "/static/images/prod_cigar.jpg";
    case "tobacco":
      return "/static/images/prod_rolling.svg";
    default:
      return "/static/images/prod_tonic.svg";
  }
}
