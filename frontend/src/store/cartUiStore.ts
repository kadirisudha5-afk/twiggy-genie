import { create } from "zustand";
import type { OrderPreview } from "../types/api";
import { getStoredCity, setStoredCity } from "../utils/locationStorage";

interface CartUiState {
  selectedCity: string;
  isDrawerOpen: boolean;
  activePreview: OrderPreview | null;
  isConfirmationOpen: boolean;
  toastMessage: { type: "success" | "error" | "info"; text: string } | null;
  setSelectedCity: (city: string) => void;
  openDrawer: () => void;
  closeDrawer: () => void;
  openConfirmation: (preview: OrderPreview) => void;
  closeConfirmation: () => void;
  showToast: (type: "success" | "error" | "info", text: string) => void;
  clearToast: () => void;
}

export const useCartUiStore = create<CartUiState>((set) => ({
  selectedCity: getStoredCity(),
  isDrawerOpen: false,
  activePreview: null,
  isConfirmationOpen: false,
  toastMessage: null,

  setSelectedCity: (city) => {
    setStoredCity(city);
    set({ selectedCity: city });
  },
  openDrawer: () => set({ isDrawerOpen: true }),
  closeDrawer: () => set({ isDrawerOpen: false }),
  openConfirmation: (preview) => set({ activePreview: preview, isConfirmationOpen: true }),
  closeConfirmation: () => set({ isConfirmationOpen: false, activePreview: null }),
  showToast: (type, text) => set({ toastMessage: { type, text } }),
  clearToast: () => set({ toastMessage: null }),
}));
