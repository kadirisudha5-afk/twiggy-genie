import { create } from "zustand";
import { getStoredToken, setStoredToken } from "../services/apiClient";
import { authService } from "../services/authService";
import type { EvalTokenPayload, LoginPayload, SignupPayload, UserProfile } from "../types/api";

interface AuthState {
  token: string | null;
  user: UserProfile | null;
  isLoading: boolean;
  isInitialized: boolean;
  error: string | null;
  initialize: () => Promise<void>;
  login: (payload: LoginPayload) => Promise<void>;
  signup: (payload: SignupPayload) => Promise<void>;
  quickEvalLogin: (payload: EvalTokenPayload) => Promise<void>;
  refreshProfile: () => Promise<void>;
  setUser: (user: UserProfile) => void;
  logout: () => void;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: getStoredToken(),
  user: null,
  isLoading: false,
  isInitialized: false,
  error: null,

  initialize: async () => {
    const token = getStoredToken();
    if (!token) {
      set({ token: null, user: null, isInitialized: true, isLoading: false });
      return;
    }
    set({ isLoading: true, error: null });
    try {
      const user = await authService.getMe();
      set({ token, user, isInitialized: true, isLoading: false });
    } catch {
      setStoredToken(null);
      set({ token: null, user: null, isInitialized: true, isLoading: false });
    }
  },

  login: async (payload) => {
    set({ isLoading: true, error: null });
    try {
      const tokenRes = await authService.login(payload);
      setStoredToken(tokenRes.access_token);
      const user = await authService.getMe();
      set({ token: tokenRes.access_token, user, isLoading: false, isInitialized: true });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Login failed";
      set({ isLoading: false, error: msg });
      throw err;
    }
  },

  signup: async (payload) => {
    set({ isLoading: true, error: null });
    try {
      await authService.signup(payload);
      await get().login({ email: payload.email, password: payload.password });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Signup failed";
      set({ isLoading: false, error: msg });
      throw err;
    }
  },

  quickEvalLogin: async (payload) => {
    set({ isLoading: true, error: null });
    try {
      const token = await authService.createEvalToken(payload);
      setStoredToken(token);
      const user = await authService.getMe();
      set({ token, user, isLoading: false, isInitialized: true });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Quick session creation failed";
      set({ isLoading: false, error: msg });
      throw err;
    }
  },

  refreshProfile: async () => {
    if (!get().token) return;
    const user = await authService.getMe();
    set({ user });
  },

  setUser: (user) => set({ user }),

  logout: () => {
    setStoredToken(null);
    set({ token: null, user: null, error: null, isInitialized: true });
  },

  clearError: () => set({ error: null }),
}));
