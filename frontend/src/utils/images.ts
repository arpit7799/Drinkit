const SLUG_IMAGE_MAP: Record<string, string> = {
  "jameson-irish-whiskey-750": "/static/images/prod_whiskey.jpg",
  "johnnie-walker-black-750": "/static/images/prod_whiskey.jpg",
  "glenfiddich-12-single-malt": "/static/images/prod_whiskey.jpg",
  "jack-daniels-old-no7": "/static/images/prod_whiskey.jpg",
  "chivas-regal-12-750": "/static/images/prod_whiskey.jpg",
  "royal-stag-deluxe-750": "/static/images/prod_whiskey.jpg",
  "blenders-pride-rare-750": "/static/images/prod_whiskey.jpg",
  "old-monk-xxx-rum-750": "/static/images/prod_whiskey.jpg",
  "paul-john-brilliance-750": "/static/images/prod_whiskey.jpg",
  "absolut-vodka-750": "/static/images/prod_whiskey.jpg",
  "kingfisher-ultra-6pack": "/static/images/prod_beer.svg",
  "budweiser-magnum-4pack": "/static/images/prod_beer.svg",
  "corona-extra-6pack": "/static/images/prod_beer.svg",
  "bira-91-white-6pack": "/static/images/prod_beer.svg",
  "marlboro-gold-pack-20": "/static/images/prod_cigarettes.jpg",
  "marlboro-red-classic-20": "/static/images/prod_cigarettes.jpg",
  "classic-milds-pack-20": "/static/images/prod_cigarettes.jpg",
  "classic-ice-burst-20": "/static/images/prod_cigarettes.jpg",
  "dunhill-switch-20": "/static/images/prod_cigarettes.jpg",
  "esse-lights-slim-20": "/static/images/prod_cigarettes.jpg",
  "cohiba-robusto-single-cigar": "/static/images/prod_cigar.jpg",
  "montecristo-no2-torpedo": "/static/images/prod_cigar.jpg",
  "romeo-julieta-churchill": "/static/images/prod_cigar.jpg",
  "davidoff-grand-cru-3pack": "/static/images/prod_cigar.jpg",
  "cafe-creme-cigarillos-10": "/static/images/prod_cigar.jpg",
  "golden-virginia-rolling-pouch": "/static/images/prod_rolling.svg",
  "raw-classic-rolling-papers-tips": "/static/images/prod_rolling.svg",
  "partysmart-hangover-capsules": "/static/images/prod_hangover.svg",
  "morning-fresh-hangover-shot": "/static/images/prod_hangover.svg",
  "liquid-iv-electrolyte-sticks": "/static/images/prod_hangover.svg",
  "ors-lemon-rehydration-4pack": "/static/images/prod_hangover.svg",
  "fastup-reload-effervescent": "/static/images/prod_hangover.svg",
  "crystal-party-ice-bag-2kg": "/static/images/prod_ice.svg",
  "jumbo-whisky-ice-spheres-1kg": "/static/images/prod_ice.svg",
  "schweppes-tonic-6pack": "/static/images/prod_tonic.svg",
  "bisleri-club-soda-6pack": "/static/images/prod_tonic.svg",
  "red-bull-energy-4pack": "/static/images/prod_tonic.svg",
};

export function resolveProductImage(
  slug: string,
  regulatedClass: string,
  _isParody: boolean
): string {
  if (SLUG_IMAGE_MAP[slug]) {
    return SLUG_IMAGE_MAP[slug];
  }
  if (slug.includes("hangover") || slug.includes("partysmart") || slug.includes("ors")) {
    return "/static/images/prod_hangover.svg";
  }
  if (slug.includes("ice")) {
    return "/static/images/prod_ice.svg";
  }
  if (slug.includes("beer")) {
    return "/static/images/prod_beer.svg";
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
