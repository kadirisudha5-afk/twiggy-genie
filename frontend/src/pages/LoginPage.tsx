import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Sparkles } from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { Navbar } from "../components/layout/Navbar";
import { Input } from "../components/common/Input";
import { Button } from "../components/common/Button";
import { ErrorMessage } from "../components/common/ErrorMessage";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { login, quickEvalLogin, isLoading } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || "/chat";
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setApiError(null);
    try {
      await login(values);
      navigate(from, { replace: true });
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Login failed");
    }
  };

  const handleEvalSession = async () => {
    setApiError(null);
    try {
      await quickEvalLogin({
        diet: "veg",
        allergens: ["peanuts"],
        city: "Bengaluru",
        budget: 500,
      });
      navigate(from, { replace: true });
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to start session");
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <Navbar />
      <main className="mx-auto flex w-full max-w-md flex-1 items-center px-4 py-12">
        <div className="w-full space-y-6 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          <div>
            <h1 className="text-2xl font-bold text-stone-900">Welcome back</h1>
            <p className="mt-1 text-sm text-stone-500">
              Sign in to access your Twiggy Genie profile, cart, and live orders.
            </p>
          </div>

          {apiError && <ErrorMessage title="Sign in failed" message={apiError} />}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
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
              placeholder="••••••••"
              error={errors.password?.message}
              {...register("password")}
            />
            <Button type="submit" className="w-full" size="lg" loading={isLoading}>
              Sign In
            </Button>
          </form>

          <div className="relative flex items-center py-1">
            <div className="flex-grow border-t border-stone-200" />
            <span className="mx-3 text-xs font-medium text-stone-400">or</span>
            <div className="flex-grow border-t border-stone-200" />
          </div>

          <Button
            variant="outline"
            className="w-full"
            loading={isLoading}
            onClick={() => void handleEvalSession()}
            icon={<Sparkles className="h-4 w-4 text-orange-600" />}
          >
            Start Fresh Eval Session (Veg, No Peanuts)
          </Button>

          <p className="text-center text-xs text-stone-500">
            New to Twiggy Genie?{" "}
            <Link to="/signup" className="font-semibold text-orange-600 hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
