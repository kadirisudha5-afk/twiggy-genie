import { NavLink } from "react-router-dom";
import { MapPin, Package, ShieldCheck, Sparkles, Store, UserCircle, Wallet } from "lucide-react";
import { useAuthStore } from "../../store/authStore";

const LINKS = [
  { to: "/chat", label: "Genie Chat", icon: Sparkles },
  { to: "/restaurants", label: "Browse Restaurants", icon: Store },
  { to: "/orders", label: "Order Tracking", icon: Package },
  { to: "/profile", label: "Diet & Profile", icon: UserCircle },
];

export function Sidebar() {
  const user = useAuthStore((s) => s.user);
  if (!user) return null;

  return (
    <aside className="hidden w-64 shrink-0 border-r border-stone-200 bg-white p-4 lg:flex lg:flex-col lg:justify-between">
      <div className="space-y-6">
        <nav className="space-y-1">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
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

        <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-stone-800">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Active Guardrails
          </div>
          <dl className="mt-2.5 space-y-1.5 text-stone-600">
            <div className="flex items-center justify-between">
              <dt>Diet:</dt>
              <dd className="rounded bg-emerald-100 px-2 py-0.5 font-semibold uppercase text-emerald-800">
                {user.diet}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" /> City:
              </dt>
              <dd className="font-medium text-stone-900">{user.city}</dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="flex items-center gap-1">
                <Wallet className="h-3.5 w-3.5" /> Budget:
              </dt>
              <dd className="font-medium text-stone-900">
                {user.default_budget_inr ? `₹${user.default_budget_inr}` : "None"}
              </dd>
            </div>
            <div>
              <dt className="text-stone-500">Allergens excluded:</dt>
              <dd className="mt-1 flex flex-wrap gap-1">
                {user.allergens.length > 0 ? (
                  user.allergens.map((a) => (
                    <span
                      key={a}
                      className="rounded-full bg-red-100 px-2 py-0.5 text-[11px] font-medium text-red-700"
                    >
                      {a}
                    </span>
                  ))
                ) : (
                  <span className="text-stone-400">None set</span>
                )}
              </dd>
            </div>
          </dl>
        </div>
      </div>

      <p className="text-[11px] text-stone-400">
        Backed by Twiggy Commerce API &amp; Authenticated MCP Guardrails
      </p>
    </aside>
  );
}
