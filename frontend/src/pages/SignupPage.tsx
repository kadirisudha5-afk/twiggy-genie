import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useAuthStore } from "../store/authStore";
import { Navbar } from "../components/layout/Navbar";
import { Input } from "../components/common/Input";
import { Button } from "../components/common/Button";
import { ErrorMessage } from "../components/common/ErrorMessage";
import type { DietType } from "../types/api";

const ALLERGENS = ["peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

const signupSchema = z.object({
  full_name: z.string().min(1, "Full name is required"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  phone: z.string().optional(),
  diet: z.enum(["veg", "jain", "eggetarian", "nonveg"]),
  city: z.string().min(2),
  delivery_address: z.string().min(3, "Delivery address is required"),
  default_budget_inr: z
    .string()
    .optional()
    .refine((val) => !val || !val.trim() || (!Number.isNaN(Number(val)) && Number(val) > 0), {
      message: "Budget must be a positive number",
    }),
});

type SignupFormValues = z.infer<typeof signupSchema>;

export function SignupPage() {
  const { signup, isLoading } = useAuthStore();
  const navigate = useNavigate();
  const [selectedAllergens, setSelectedAllergens] = useState<string[]>([]);
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<SignupFormValues>({
    resolver: zodResolver(signupSchema),
    defaultValues: {
      diet: "veg",
      city: "Bengaluru",
      delivery_address: "12 MG Road, Bengaluru",
    },
  });

  const toggleAllergen = (a: string) => {
    setSelectedAllergens((prev) =>
      prev.includes(a) ? prev.filter((item) => item !== a) : [...prev, a]
    );
  };

  const onSubmit = async (values: SignupFormValues) => {
    setApiError(null);
    const budget = values.default_budget_inr?.trim()
      ? Number(values.default_budget_inr)
      : null;
    try {
      await signup({
        full_name: values.full_name,
        email: values.email,
        password: values.password,
        phone: values.phone?.trim() || undefined,
        diet: values.diet as DietType,
        allergens: selectedAllergens,
        city: values.city,
        delivery_address: values.delivery_address,
        default_budget_inr: budget && !Number.isNaN(budget) ? budget : null,
      });
      navigate("/chat", { replace: true });
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Signup failed");
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <Navbar />
      <main className="mx-auto flex w-full max-w-xl flex-1 items-center px-4 py-10">
        <div className="w-full space-y-5 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          <div>
            <h1 className="text-2xl font-bold text-stone-900">Create your Twiggy Genie account</h1>
            <p className="mt-1 text-sm text-stone-500">
              Set your dietary profile and allergens so backend guardrails protect every order.
            </p>
          </div>

          {apiError && <ErrorMessage title="Registration failed" message={apiError} />}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Full Name"
                placeholder="Aarav Sharma"
                error={errors.full_name?.message}
                {...register("full_name")}
              />
              <Input
                label="Phone (optional)"
                placeholder="+91 9876543210"
                error={errors.phone?.message}
                {...register("phone")}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Email"
                type="email"
                placeholder="you@example.com"
                error={errors.email?.message}
                {...register("email")}
              />
              <Input
                label="Password"
                type="password"
                placeholder="Min 8 characters"
                error={errors.password?.message}
                {...register("password")}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1">
                <label htmlFor="dietSelect" className="block text-sm font-medium text-stone-700">
                  Diet Preference
                </label>
                <select
                  id="dietSelect"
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
                <label htmlFor="citySelect" className="block text-sm font-medium text-stone-700">
                  City
                </label>
                <select
                  id="citySelect"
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
                placeholder="500"
                error={errors.default_budget_inr?.message}
                {...register("default_budget_inr")}
              />
            </div>

            <Input
              label="Delivery Address"
              placeholder="12 MG Road, Bengaluru"
              error={errors.delivery_address?.message}
              {...register("delivery_address")}
            />

            <div className="space-y-1.5">
              <span className="block text-sm font-medium text-stone-700">
                Allergens to Exclude
              </span>
              <div className="flex flex-wrap gap-2">
                {ALLERGENS.map((a) => {
                  const active = selectedAllergens.includes(a);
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

            <Button type="submit" className="w-full" size="lg" loading={isLoading}>
              Create Account &amp; Start Ordering
            </Button>
          </form>

          <p className="text-center text-xs text-stone-500">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-orange-600 hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
