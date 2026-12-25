import type { Restaurant } from "../types/api";

const RECENT_KEY = "twiggy_recent_restaurants_v1";
const CITY_KEY = "twiggy_selected_city_v1";

export const AVAILABLE_CITIES = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
] as const;

export function getStoredCity(): string {
  try {
    return localStorage.getItem(CITY_KEY) || "Bengaluru";
  } catch {
    return "Bengaluru";
  }
}

export function setStoredCity(city: string): void {
  try {
    localStorage.setItem(CITY_KEY, city);
  } catch {
    // ignore storage quota / SSR errors
  }
}

export function getRecentRestaurants(): Restaurant[] {
  try {
    const raw = localStorage.getItem(RECENT_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function addRecentRestaurant(restaurant: Restaurant): void {
  try {
    const existing = getRecentRestaurants().filter((r) => r.id !== restaurant.id);
    const updated = [restaurant, ...existing].slice(0, 6);
    localStorage.setItem(RECENT_KEY, JSON.stringify(updated));
  } catch {
    // ignore storage errors
  }
}
