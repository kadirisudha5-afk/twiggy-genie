import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2 } from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { authService } from "../services/authService";
import { CART_QUERY_KEY } from "../hooks/useCart";
import { MainLayout } from "../components/layout/MainLayout";
import { Input } from "../components/common/Input";
import { Button } from "../components/common/Button";
import { ErrorMessage } from "../components/common/ErrorMessage";
import type { DietType } from "../types/api";

const ALLERGENS = ["peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

const profileSchema = z.object({
  full_name: z.string().min(1, "Name is required"),
  phone: z.string().optional(),
  diet: z.enum(["veg", "jain", "eggetarian", "nonveg"]),
  city: z.string().min(2),
  delivery_address: z.string().max(500),
  default_budget_inr: z.string().optional(),
});

type ProfileFormValues = z.infer<typeof profileSchema>;

export function ProfilePage() {
  const { user, setUser } = useAuthStore();
  const queryClient = useQueryClient();

  const [allergens, setAllergens] = useState<string[]>(user?.allergens || []);
  const [saving, setSaving] = useState(false);
  const [savedBanner, setSavedBanner] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name || "",
      phone: user?.phone || "",
      diet: user?.diet || "veg",
      city: user?.city || "Bengaluru",
      delivery_address: user?.delivery_address || "",
      default_budget_inr: user?.default_budget_inr ? String(user.default_budget_inr) : "",
    },
  });

  const toggleAllergen = (a: string) => {
    setAllergens((prev) =>
      prev.includes(a) ? prev.filter((item) => item !== a) : [...prev, a]
    );
  };

  const onSubmit = async (values: ProfileFormValues) => {
    setSaving(true);
    setSavedBanner(false);
    setErrorMsg(null);
    const budget = values.default_budget_inr?.trim()
      ? Number(values.default_budget_inr)
      : null;
    try {
      const updated = await authService.updateMe({
        full_name: values.full_name,
        phone: values.phone?.trim() || null,
        diet: values.diet as DietType,
        allergens,
        city: values.city,
        delivery_address: values.delivery_address,
        default_budget_inr: budget && !Number.isNaN(budget) ? budget : null,
      });
      setUser(updated);
      setSavedBanner(true);
      await queryClient.invalidateQueries({ queryKey: ["restaurants"] });
      await queryClient.invalidateQueries({ queryKey: ["menu"] });
      await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update profile");
    } finally {
      setSaving(false);
    }
  };

  return (
    <MainLayout>
      <div className="mx-auto max-w-2xl space-y-5">
        <div>
          <h1 className="text-2xl font-bold text-stone-900">Dietary Profile &amp; Preferences</h1>
          <p className="mt-1 text-sm text-stone-500">
            Changes immediately update backend dietary, allergen, city, and budget guardrails.
          </p>
        </div>

        {savedBanner && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            Profile saved and backend guardrails synchronized.
          </div>
        )}

        {errorMsg && <ErrorMessage title="Update failed" message={errorMsg} />}

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="space-y-4 rounded-2xl border border-stone-200 bg-white p-6 shadow-xs"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Full Name"
              error={errors.full_name?.message}
              {...register("full_name")}
            />
            <Input label="Phone" {...register("phone")} />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1">
              <label htmlFor="profileDiet" className="block text-sm font-medium text-stone-700">
                Diet
              </label>
              <select
                id="profileDiet"
                {...register("diet")}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              >
                <option value="veg">Veg</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-Veg</option>
              </select>
            </div>

            <div className="space-y-1">
              <label htmlFor="profileCity" className="block text-sm font-medium text-stone-700">
                City
              </label>
              <select
                id="profileCity"
                {...register("city")}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <Input
              label="Default Budget (₹)"
              type="number"
              placeholder="e.g. 500"
              {...register("default_budget_inr")}
            />
          </div>

          <Input
            label="Delivery Address"
            error={errors.delivery_address?.message}
            {...register("delivery_address")}
          />

          <div className="space-y-2">
            <span className="block text-sm font-medium text-stone-700">
              Restricted Allergens
            </span>
            <div className="flex flex-wrap gap-2">
              {ALLERGENS.map((a) => {
                const active = allergens.includes(a);
                return (
                  <button
                    key={a}
                    type="button"
                    onClick={() => toggleAllergen(a)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                      active
                        ? "border-red-500 bg-red-50 text-red-700"
                        : "border-stone-300 bg-white text-stone-600 hover:bg-stone-50"
                    }`}
                  >
                    {a}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex justify-end pt-2">
            <Button type="submit" loading={saving}>
              Save Profile Changes
            </Button>
          </div>
        </form>
      </div>
    </MainLayout>
  );
}
