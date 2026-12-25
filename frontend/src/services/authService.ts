import { apiClient, parseApiError } from "./apiClient";
import type {
  EvalTokenPayload,
  LoginPayload,
  SignupPayload,
  TokenResponse,
  UserProfile,
  UserProfileUpdatePayload,
} from "../types/api";

export const authService = {
  async signup(payload: SignupPayload): Promise<UserProfile> {
    try {
      const { data } = await apiClient.post<UserProfile>("/api/v1/auth/signup", payload);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    try {
      const { data } = await apiClient.post<TokenResponse>("/api/v1/auth/login", payload);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async getMe(): Promise<UserProfile> {
    try {
      const { data } = await apiClient.get<UserProfile>("/api/v1/users/me");
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async updateMe(payload: UserProfileUpdatePayload): Promise<UserProfile> {
    try {
      const { data } = await apiClient.put<UserProfile>("/api/v1/users/me", payload);
      return data;
    } catch (err) {
      throw parseApiError(err);
    }
  },

  async createEvalToken(payload: EvalTokenPayload): Promise<string> {
    try {
      const { data } = await apiClient.post<{ token: string }>("/api/eval/token", payload);
      return data.token;
    } catch (err) {
      throw parseApiError(err);
    }
  },
};
