const CUISINE_FALLBACKS: Record<string, string> = {
  biryani: "/assets/fallbacks/biryani.svg",
  "south indian": "/assets/fallbacks/dosa.svg",
  "north indian": "/assets/fallbacks/curry.svg",
  andhra: "/assets/fallbacks/curry.svg",
  chinese: "/assets/fallbacks/noodles.svg",
  italian: "/assets/fallbacks/pizza.svg",
  pizza: "/assets/fallbacks/pizza.svg",
  burgers: "/assets/fallbacks/burger.svg",
  healthy: "/assets/fallbacks/healthy.svg",
  "street food": "/assets/fallbacks/chaat.svg",
  seafood: "/assets/fallbacks/seafood.svg",
  desserts: "/assets/fallbacks/dessert.svg",
};

const KEYWORD_FALLBACKS: Array<[RegExp, string]> = [
  [/biryani|pulao|khichdi|rice/i, "/assets/fallbacks/biryani.svg"],
  [/dosa|idli|appam|pesarattu|parotta|uttapam/i, "/assets/fallbacks/dosa.svg"],
  [/pizza|margherita|garlic bread/i, "/assets/fallbacks/pizza.svg"],
  [/burger|melt|vada pav|dabeli/i, "/assets/fallbacks/burger.svg"],
  [/noodle|pasta|spaghetti|alfredo|penne|hakka|manchurian|kung pao/i, "/assets/fallbacks/noodles.svg"],
  [/cake|brownie|jamun|rasmalai|tiramisu|halwa|kesari|payasam|gelato|waffle|cheesecake|jalebi|sorbet|kaju|meetha|pootharekulu/i, "/assets/fallbacks/dessert.svg"],
  [/coffee|shake|brew|detox|chaas/i, "/assets/fallbacks/beverage.svg"],
  [/prawn|fish|surmai|calamari|royyala|seafood/i, "/assets/fallbacks/seafood.svg"],
  [/salad|quinoa|bowl|wrap|falafel|soup/i, "/assets/fallbacks/healthy.svg"],
  [/chaat|puri|momos|vada|samosa|bhature|fries|bruschetta/i, "/assets/fallbacks/chaat.svg"],
  [/tikka|kebab|tandoori|roast|lollipop|chicken 65|roll|tenders/i, "/assets/fallbacks/tandoori.svg"],
];

export function getFallbackFoodImage(
  name?: string | null,
  category?: string | null,
  cuisine?: string | null
): string {
  const combined = `${name || ""} ${category || ""}`;
  for (const [pattern, asset] of KEYWORD_FALLBACKS) {
    if (pattern.test(combined)) {
      return asset;
    }
  }
  const normCuisine = (cuisine || "").trim().toLowerCase();
  if (normCuisine && CUISINE_FALLBACKS[normCuisine]) {
    return CUISINE_FALLBACKS[normCuisine];
  }
  return "/assets/fallbacks/curry.svg";
}

export function resolveFoodImage(
  url?: string | null,
  name?: string | null,
  category?: string | null,
  cuisine?: string | null
): string {
  if (url && url.trim()) {
    return url.trim();
  }
  return getFallbackFoodImage(name, category, cuisine);
}
