import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  Clock,
  Flame,
  Lock,
  Search,
  ShieldCheck,
  Sparkles,
  Star,
  Tag,
  Truck,
} from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { useCartUiStore } from "../store/cartUiStore";
import { API_BASE_URL } from "../services/apiClient";
import { commerceService } from "../services/commerceService";
import { getRecentRestaurants } from "../utils/locationStorage";
import { Navbar } from "../components/layout/Navbar";
import { Footer } from "../components/layout/Footer";
import { Button } from "../components/common/Button";
import { FoodImage } from "../components/common/FoodImage";
import { RestaurantCard } from "../components/restaurant/RestaurantCard";
import type { Restaurant } from "../types/api";

const FOOD_CATEGORIES = [
  { label: "Biryani", cuisine: "Biryani", img: "/assets/dishes_webp/biryani/hyderabadi-chicken-biryani.webp" },
  { label: "South Indian", cuisine: "South Indian", img: "/assets/dishes_webp/south-indian/mysore-masala-dosa.webp" },
  { label: "North Indian", cuisine: "North Indian", img: "/assets/dishes_webp/north-indian/paneer-butter-masala.webp" },
  { label: "Chinese", cuisine: "Chinese", img: "/assets/dishes_webp/chinese/veg-hakka-noodles.webp" },
  { label: "Street Food", cuisine: "Street Food", img: "/assets/dishes_webp/street-food/pani-puri.webp" },
  { label: "Healthy", cuisine: "Healthy", img: "/assets/dishes_webp/healthy/paneer-tikka-salad.webp" },
  { label: "Seafood", cuisine: "Seafood", img: "/assets/dishes_webp/seafood/prawn-curry.webp" },
  { label: "Desserts", cuisine: "Desserts", img: "/assets/dishes_webp/desserts/gulab-jamun.webp" },
];

const AI_QUICK_PROMPTS = [
  "Order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian",
  "Find the best biryani under ₹350",
  "Get me a light jain lunch, gluten free",
  "Show top rated restaurants in my city",
];

export function LandingPage() {
  const { user, quickEvalLogin, isLoading } = useAuthStore();
  const selectedCity = useCartUiStore((s) => s.selectedCity);
  const navigate = useNavigate();

  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [heroSearch, setHeroSearch] = useState("");
  const [recentRestaurants, setRecentRestaurants] = useState<Restaurant[]>([]);

  const activeCity = user?.city || selectedCity || "Bengaluru";

  useEffect(() => {
    commerceService
      .checkHealth()
      .then(() => setBackendHealthy(true))
      .catch(() => setBackendHealthy(false));
    setRecentRestaurants(getRecentRestaurants());
  }, []);

  const topRestaurantsQuery = useQuery({
    queryKey: ["landing-restaurants", activeCity, Boolean(user)],
    queryFn: () =>
      commerceService.searchRestaurants({
        city: activeCity,
        sort_by: "rating",
        sort_order: "desc",
        only_open: true,
        respect_user_profile: Boolean(user),
        limit: 6,
      }),
    retry: false,
  });

  const recommendedDishesQuery = useQuery({
    queryKey: ["landing-dishes", activeCity, Boolean(user)],
    queryFn: () =>
      commerceService.searchDishes({
        city: activeCity,
        respect_user_profile: Boolean(user),
        limit: 6,
      }),
    retry: false,
  });

  const handleQuickStart = async () => {
    await quickEvalLogin({
      diet: "veg",
      allergens: ["peanuts"],
      city: activeCity,
      budget: 500,
    });
    navigate("/chat");
  };

  const handleHeroSearch = (e: FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (heroSearch.trim()) params.set("query", heroSearch.trim());
    if (activeCity) params.set("city", activeCity);
    navigate(`/restaurants?${params.toString()}`);
  };

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <Navbar />

      <main className="flex-1">
        {/* Hero Section */}
        <section className="border-b border-stone-200 bg-gradient-to-br from-orange-50 via-white to-amber-50/60">
          <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-12 lg:py-16">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-white px-3.5 py-1 text-xs font-semibold text-orange-700 shadow-2xs">
                <Sparkles className="h-3.5 w-3.5" />
                Your Food. Your Genie. One Conversation Away.
              </div>

              <h1 className="text-3xl font-extrabold tracking-tight text-stone-900 sm:text-5xl sm:leading-tight">
                Your cravings, your choice. Order smarter with{" "}
                <span className="text-orange-600">Twiggy Genie</span>.
              </h1>

              <p className="max-w-2xl text-base leading-relaxed text-stone-600">
                Discover restaurants, explore menus and order your favourite food with the power of
                AI. Protected by real-time dietary &amp; allergen guardrails, Haversine ETAs, and
                atomic order confirmation.
              </p>

              {/* Prominent Food Search Bar */}
              <form
                onSubmit={handleHeroSearch}
                className="flex max-w-xl flex-col gap-2 rounded-2xl border border-stone-200 bg-white p-2 shadow-sm sm:flex-row"
              >
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                  <input
                    type="text"
                    value={heroSearch}
                    onChange={(e) => setHeroSearch(e.target.value)}
                    placeholder={`Search biryani, dosa, pizza in ${activeCity}...`}
                    className="w-full rounded-xl py-2 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none"
                  />
                </div>
                <Button type="submit" size="md">
                  Find Food
                </Button>
              </form>

              <div className="flex flex-wrap items-center gap-3">
                {user ? (
                  <Link to="/chat">
                    <Button size="lg" icon={<ArrowRight className="h-4 w-4" />}>
                      Open Genie Chat
                    </Button>
                  </Link>
                ) : (
                  <>
                    <Link to="/restaurants">
                      <Button size="lg" icon={<ArrowRight className="h-4 w-4" />}>
                        Browse {activeCity} Menus
                      </Button>
                    </Link>
                    <Button
                      variant="outline"
                      size="lg"
                      loading={isLoading}
                      onClick={() => void handleQuickStart()}
                      icon={<Sparkles className="h-4 w-4 text-orange-600" />}
                    >
                      Instant AI Demo
                    </Button>
                    <Link to="/signup">
                      <Button variant="ghost" size="lg">
                        Create Account
                      </Button>
                    </Link>
                  </>
                )}
              </div>

              <div className="flex items-center gap-2 text-xs font-medium">
                <span
                  className={`inline-block h-2.5 w-2.5 rounded-full ${
                    backendHealthy === true
                      ? "bg-emerald-500"
                      : backendHealthy === false
                        ? "bg-red-500"
                        : "bg-stone-300"
                  }`}
                />
                <span className="text-stone-600">
                  {backendHealthy === true
                    ? `Backend API Online (${API_BASE_URL || "http://127.0.0.1:8000"})`
                    : backendHealthy === false
                      ? import.meta.env.DEV
                        ? "Backend API Offline — start uvicorn app.main:app on port 8000"
                        : `Backend API Offline (${API_BASE_URL})`
                      : "Checking backend connectivity..."}
                </span>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:col-span-5">
              {[
                {
                  icon: ShieldCheck,
                  title: "Dietary & Allergen Guardrails",
                  desc: "Veg, Jain, Eggetarian, Non-Veg & allergen checks enforced strictly in backend & MCP.",
                },
                {
                  icon: Lock,
                  title: "Two-Step Confirmation",
                  desc: "Single-use confirmation IDs with cart snapshots & explicit approval above ₹2,000.",
                },
                {
                  icon: Sparkles,
                  title: "Cuisine-Matched Menus",
                  desc: "120 partner kitchens across 6 cities with 2,118 cleaned, zero-duplicate menu dishes.",
                },
                {
                  icon: Truck,
                  title: "Live Order Tracking",
                  desc: "Distance-based Haversine ETAs & automated lifecycle simulator from PLACED to DELIVERED.",
                },
              ].map(({ icon: Icon, title, desc }) => (
                <div
                  key={title}
                  className="rounded-2xl border border-stone-200 bg-white p-4 shadow-2xs"
                >
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-orange-50 text-orange-600">
                    <Icon className="h-5 w-5" />
                  </span>
                  <h2 className="mt-3 text-sm font-bold text-stone-900">{title}</h2>
                  <p className="mt-1 text-xs leading-relaxed text-stone-600">{desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <div className="mx-auto max-w-7xl space-y-12 px-4 py-10 sm:px-6">
          {/* Category Navigation */}
          <section className="space-y-4">
            <div className="flex items-end justify-between">
              <div>
                <h2 className="text-xl font-extrabold text-stone-900">What are you craving?</h2>
                <p className="text-xs text-stone-500">
                  Explore authentic kitchens by specialty cuisine
                </p>
              </div>
              <Link
                to="/restaurants"
                className="text-xs font-semibold text-orange-600 hover:text-orange-700"
              >
                View all restaurants →
              </Link>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
              {FOOD_CATEGORIES.map((cat) => (
                <Link
                  key={cat.label}
                  to={`/restaurants?cuisine=${encodeURIComponent(cat.cuisine)}&city=${encodeURIComponent(activeCity)}`}
                  className="group flex flex-col items-center rounded-2xl border border-stone-200 bg-white p-2.5 text-center shadow-2xs transition-all hover:-translate-y-0.5 hover:border-orange-300 hover:shadow-sm"
                >
                  <div className="h-14 w-14 overflow-hidden rounded-xl border border-stone-100">
                    <FoodImage
                      src={cat.img}
                      alt={cat.label}
                      cuisine={cat.cuisine}
                      className="h-full w-full object-cover transition-transform group-hover:scale-105"
                    />
                  </div>
                  <span className="mt-2 text-[11px] font-bold text-stone-800 group-hover:text-orange-600">
                    {cat.label}
                  </span>
                </Link>
              ))}
            </div>
          </section>

          {/* Special Offers Strip */}
          <section className="grid gap-4 md:grid-cols-3">
            <Link
              to="/restaurants?max_eta=30"
              className="flex items-center gap-4 rounded-2xl border border-orange-200 bg-gradient-to-r from-orange-600 to-orange-500 p-5 text-white shadow-sm transition-transform hover:-translate-y-0.5"
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-white/20">
                <Truck className="h-6 w-6" />
              </span>
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-100">
                  Free Delivery Above ₹499
                </span>
                <h3 className="text-base font-extrabold">Express 30-Min Kitchens</h3>
                <p className="text-xs text-orange-100">Zero delivery fee on orders ₹500+</p>
              </div>
            </Link>

            <Link
              to="/restaurants?veg_only=true"
              className="flex items-center gap-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 text-emerald-950 shadow-2xs transition-transform hover:-translate-y-0.5"
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-600 text-white">
                <ShieldCheck className="h-6 w-6" />
              </span>
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                  100% Guarded Menus
                </span>
                <h3 className="text-base font-extrabold">Veg &amp; Jain Verified Picks</h3>
                <p className="text-xs text-emerald-800">Allergen-checked on every dish</p>
              </div>
            </Link>

            <Link
              to={user ? "/chat" : "/signup"}
              className="flex items-center gap-4 rounded-2xl border border-stone-200 bg-stone-900 p-5 text-white shadow-2xs transition-transform hover:-translate-y-0.5"
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-orange-600 text-white">
                <Tag className="h-6 w-6" />
              </span>
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-orange-400">
                  Natural Language Ordering
                </span>
                <h3 className="text-base font-extrabold">Ask Genie For Under ₹300</h3>
                <p className="text-xs text-stone-300">Powered by authenticated MCP tools</p>
              </div>
            </Link>
          </section>

          {/* AI-Powered Food Recommendation Section */}
          <section className="rounded-3xl border border-orange-200/80 bg-gradient-to-r from-stone-900 via-stone-900 to-orange-950 p-6 text-white shadow-md sm:p-8">
            <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
              <div className="max-w-xl space-y-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-600/20 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-orange-400">
                  <Sparkles className="h-3.5 w-3.5" />
                  Genie AI Personal Concierge
                </span>
                <h2 className="text-xl font-extrabold sm:text-2xl">
                  Tell Genie what you want — over authenticated MCP tools
                </h2>
                <p className="text-xs leading-relaxed text-stone-300 sm:text-sm">
                  Every AI recommendation uses real menus, live prep/travel ETAs, allergen checks,
                  and explicit two-step order confirmation.
                </p>
              </div>

              <div className="flex flex-wrap gap-2 lg:max-w-lg lg:justify-end">
                {AI_QUICK_PROMPTS.map((promptText) => (
                  <button
                    key={promptText}
                    type="button"
                    onClick={async () => {
                      if (!user) {
                        await quickEvalLogin({
                          diet: "veg",
                          allergens: ["peanuts"],
                          city: activeCity,
                          budget: 500,
                        });
                      }
                      navigate(`/chat?prompt=${encodeURIComponent(promptText)}`);
                    }}
                    className="rounded-full border border-white/15 bg-white/10 px-3.5 py-2 text-left text-xs font-medium text-white transition-colors hover:border-orange-400 hover:bg-orange-600"
                  >
                    “{promptText}”
                  </button>
                ))}
              </div>
            </div>
          </section>

          {/* Recently Viewed Restaurants */}
          {recentRestaurants.length > 0 && (
            <section className="space-y-4">
              <h2 className="text-xl font-extrabold text-stone-900">Recently Viewed</h2>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {recentRestaurants.slice(0, 3).map((r) => (
                  <RestaurantCard key={r.id} restaurant={r} />
                ))}
              </div>
            </section>
          )}

          {/* Best-Rated / Popular Restaurants */}
          <section className="space-y-4">
            <div className="flex items-end justify-between">
              <div>
                <h2 className="text-xl font-extrabold text-stone-900">
                  Best-Rated in {activeCity}
                </h2>
                <p className="text-xs text-stone-500">
                  Top partner kitchens curated by ratings and live open status
                </p>
              </div>
              <Link
                to={`/restaurants?city=${encodeURIComponent(activeCity)}`}
                className="text-xs font-semibold text-orange-600 hover:text-orange-700"
              >
                See all in {activeCity} →
              </Link>
            </div>

            {topRestaurantsQuery.data && topRestaurantsQuery.data.length > 0 ? (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {topRestaurantsQuery.data.map((r) => (
                  <RestaurantCard key={r.id} restaurant={r} />
                ))}
              </div>
            ) : (
              <div className="rounded-2xl border border-stone-200 bg-white p-6 text-center text-xs text-stone-500">
                {topRestaurantsQuery.isLoading
                  ? "Loading popular restaurants..."
                  : "Browse restaurants once backend API is online."}
              </div>
            )}
          </section>

          {/* Recommended Dishes */}
          {recommendedDishesQuery.data && recommendedDishesQuery.data.length > 0 && (
            <section className="space-y-4">
              <div>
                <h2 className="text-xl font-extrabold text-stone-900">
                  Recommended Dishes in {activeCity}
                </h2>
                <p className="text-xs text-stone-500">
                  Popular dishes prepared fresh by top kitchens near you
                </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {recommendedDishesQuery.data.map((dish) => (
                  <Link
                    key={dish.id}
                    to={`/restaurants/${dish.restaurant_id}`}
                    className="group flex gap-3.5 rounded-2xl border border-stone-200 bg-white p-3.5 shadow-2xs transition-all hover:border-orange-300 hover:shadow-sm"
                  >
                    <div className="h-20 w-20 shrink-0 overflow-hidden rounded-xl border border-stone-100 bg-stone-100">
                      <FoodImage
                        src={dish.image_url}
                        alt={dish.name}
                        category={dish.category}
                        cuisine={dish.cuisine}
                      />
                    </div>
                    <div className="flex min-w-0 flex-1 flex-col justify-between">
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[10px] font-bold uppercase tracking-wide text-orange-600">
                            {dish.cuisine} · {dish.category}
                          </span>
                          <span className="inline-flex items-center gap-0.5 text-xs font-bold text-emerald-700">
                            <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
                            {dish.rating.toFixed(1)}
                          </span>
                        </div>
                        <h3 className="mt-0.5 truncate text-sm font-bold text-stone-900 group-hover:text-orange-600">
                          {dish.name}
                        </h3>
                        <p className="line-clamp-1 text-[11px] text-stone-500">
                          {dish.description}
                        </p>
                      </div>
                      <div className="mt-2 flex items-center justify-between text-xs">
                        <span className="font-extrabold text-stone-900">
                          ₹{dish.price.toFixed(0)}
                        </span>
                        <div className="flex items-center gap-2 text-[11px] text-stone-500">
                          <span className="inline-flex items-center gap-0.5">
                            <Flame className="h-3 w-3 text-orange-500" />
                            {dish.spice_level}/5
                          </span>
                          <span className="inline-flex items-center gap-0.5">
                            <Clock className="h-3 w-3" />
                            {dish.estimated_eta_minutes || dish.prep_minutes + 12}m
                          </span>
                        </div>
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
