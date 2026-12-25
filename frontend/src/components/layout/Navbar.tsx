import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  LogOut,
  MapPin,
  Menu,
  Package,
  Search,
  ShoppingBag,
  Sparkles,
  Store,
  UserCircle,
  X,
} from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuthStore } from "../../store/authStore";
import { useCartUiStore } from "../../store/cartUiStore";
import { useCart } from "../../hooks/useCart";
import { AVAILABLE_CITIES } from "../../utils/locationStorage";
import { Button } from "../common/Button";

const NAV_ITEMS = [
  { to: "/restaurants", label: "Explore", icon: Store },
  { to: "/chat", label: "Genie AI", icon: Sparkles },
  { to: "/orders", label: "Orders", icon: Package },
  { to: "/profile", label: "Profile", icon: UserCircle },
];

export function Navbar() {
  const { user, logout } = useAuthStore();
  const { openDrawer, selectedCity, setSelectedCity } = useCartUiStore();
  const { cart } = useCart();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [headerQuery, setHeaderQuery] = useState("");

  const itemCount = cart?.item_count ?? 0;
  const activeCity = user?.city || selectedCity;

  const handleHeaderSearch = (e: FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (headerQuery.trim()) params.set("query", headerQuery.trim());
    if (activeCity) params.set("city", activeCity);
    navigate(`/restaurants?${params.toString()}`);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-stone-200/80 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex items-center gap-4">
          <Link to="/" className="flex shrink-0 items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-orange-600 text-white shadow-xs">
              <Sparkles className="h-5 w-5" />
            </span>
            <div>
              <span className="block text-base font-extrabold tracking-tight text-stone-900">
                Twiggy Genie
              </span>
              <span className="hidden text-[10px] font-medium uppercase tracking-wider text-stone-500 xl:block">
                Smart Food Commerce
              </span>
            </div>
          </Link>

          <div className="hidden items-center gap-1.5 rounded-full border border-stone-200 bg-stone-50 px-3 py-1.5 sm:flex">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-orange-600" />
            <select
              aria-label="Select city"
              value={selectedCity}
              onChange={(e) => setSelectedCity(e.target.value)}
              className="bg-transparent text-xs font-semibold text-stone-800 focus:outline-none"
            >
              {AVAILABLE_CITIES.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </div>
        </div>

        <form
          onSubmit={handleHeaderSearch}
          className="hidden max-w-sm flex-1 items-center lg:flex"
        >
          <div className="relative w-full">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
            <input
              type="text"
              value={headerQuery}
              onChange={(e) => setHeaderQuery(e.target.value)}
              placeholder="Search biryani, dosa, pizza..."
              aria-label="Search food or restaurants"
              className="w-full rounded-full border border-stone-200 bg-stone-50 py-1.5 pl-9 pr-4 text-xs text-stone-800 placeholder:text-stone-400 focus:border-orange-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-orange-100"
            />
          </div>
        </form>

        {user ? (
          <>
            <nav className="hidden items-center gap-1 md:flex">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-orange-50 text-orange-700"
                        : "text-stone-600 hover:bg-stone-100 hover:text-stone-900"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </nav>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={openDrawer}
                aria-label="Open shopping cart"
                className="relative inline-flex items-center gap-2 rounded-full border border-stone-200 bg-white px-3.5 py-1.5 text-sm font-semibold text-stone-800 shadow-2xs transition-colors hover:border-orange-300 hover:bg-orange-50/50"
              >
                <ShoppingBag className="h-4 w-4 text-orange-600" />
                <span className="hidden sm:inline">Cart</span>
                <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-orange-600 px-1.5 text-xs font-bold text-white">
                  {itemCount}
                </span>
              </button>

              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                icon={<LogOut className="h-4 w-4" />}
                className="hidden sm:inline-flex"
              >
                Sign out
              </Button>

              <button
                type="button"
                onClick={() => setMobileOpen((v) => !v)}
                className="rounded-lg p-2 text-stone-600 hover:bg-stone-100 md:hidden"
                aria-label="Toggle navigation menu"
              >
                {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </div>
          </>
        ) : (
          <div className="flex items-center gap-2">
            <Link
              to="/restaurants"
              className="hidden rounded-lg px-3 py-2 text-sm font-medium text-stone-600 hover:bg-stone-100 hover:text-stone-900 sm:inline-flex"
            >
              Restaurants
            </Link>
            <Link to="/login">
              <Button variant="ghost" size="sm">
                Log in
              </Button>
            </Link>
            <Link to="/signup">
              <Button size="sm">Get Started</Button>
            </Link>
          </div>
        )}
      </div>

      {user && mobileOpen && (
        <div className="border-t border-stone-200 bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                    isActive ? "bg-orange-50 text-orange-700" : "text-stone-700 hover:bg-stone-100"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
            <button
              type="button"
              onClick={() => {
                setMobileOpen(false);
                logout();
                navigate("/login");
              }}
              className="mt-1 flex items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm font-medium text-red-600 hover:bg-red-50"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
