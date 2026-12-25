import { Link } from "react-router-dom";
import { ShieldCheck, Sparkles } from "lucide-react";

export function Footer() {
  return (
    <footer className="border-t border-stone-200 bg-stone-900 text-stone-300">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-10 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-white">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-orange-600">
              <Sparkles className="h-4 w-4" />
            </span>
            <span className="text-base font-bold">Twiggy Genie</span>
          </div>
          <p className="text-xs leading-relaxed text-stone-400">
            Your Food. Your Genie. One Conversation Away. Authenticated MCP commerce with backend
            dietary, allergen, and checkout confirmation guardrails.
          </p>
        </div>

        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Explore</h3>
          <ul className="mt-3 space-y-2 text-xs">
            <li>
              <Link to="/restaurants" className="hover:text-orange-400">
                Browse Restaurants
              </Link>
            </li>
            <li>
              <Link to="/restaurants?cuisine=Biryani" className="hover:text-orange-400">
                Biryani Specials
              </Link>
            </li>
            <li>
              <Link to="/restaurants?cuisine=South+Indian" className="hover:text-orange-400">
                South Indian Tiffins
              </Link>
            </li>
            <li>
              <Link to="/restaurants?veg_only=true" className="hover:text-orange-400">
                Pure Vegetarian
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Platform</h3>
          <ul className="mt-3 space-y-2 text-xs">
            <li>
              <Link to="/chat" className="hover:text-orange-400">
                Genie AI Assistant
              </Link>
            </li>
            <li>
              <Link to="/orders" className="hover:text-orange-400">
                Live Order Tracking
              </Link>
            </li>
            <li>
              <Link to="/profile" className="hover:text-orange-400">
                Dietary &amp; Allergen Profile
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
            Safety Guarantee
          </h3>
          <div className="mt-3 flex items-start gap-2 text-xs text-stone-400">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            <p>
              Server-enforced Veg, Jain, Eggetarian &amp; Allergen validation plus atomic two-step
              order confirmation on every order.
            </p>
          </div>
        </div>
      </div>

      <div className="border-t border-stone-800 px-4 py-4 text-center text-[11px] text-stone-500">
        Twiggy Genie — Food Commerce Platform &amp; Streamable HTTP MCP Server
      </div>
    </footer>
  );
}
