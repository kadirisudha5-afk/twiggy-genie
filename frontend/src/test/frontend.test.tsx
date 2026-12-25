import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ConfirmationModal } from "../components/order/ConfirmationModal";
import { ToolCallTrace } from "../components/chat/ToolCallTrace";
import { OrderStatus } from "../components/order/OrderStatus";
import { RestaurantCard } from "../components/restaurant/RestaurantCard";
import { MenuList } from "../components/restaurant/MenuList";
import { FoodImage } from "../components/common/FoodImage";
import { LandingPage } from "../pages/LandingPage";
import { LoginPage } from "../pages/LoginPage";
import { SignupPage } from "../pages/SignupPage";
import { ProfilePage } from "../pages/ProfilePage";
import { RestaurantsPage } from "../pages/RestaurantsPage";
import { useAuthStore } from "../store/authStore";
import { useCartUiStore } from "../store/cartUiStore";
import { streamGenieChat } from "../services/chatService";
import { resolveApiBaseUrl } from "../services/apiClient";
import { authService } from "../services/authService";
import { commerceService } from "../services/commerceService";
import type { OrderPreview, UserProfile } from "../types/api";

describe("Twiggy Genie Frontend Components & Chat Orchestration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useCartUiStore.setState({
      isDrawerOpen: false,
      activePreview: null,
      isConfirmationOpen: false,
      toastMessage: null,
    });
  });

  it("renders ToolCallTrace and expands arguments on click", () => {
    render(
      <ToolCallTrace
        traces={[
          {
            id: "t1",
            toolName: "search_restaurants",
            status: "success",
            args: { city: "Bengaluru", max_price: 300 },
            durationMs: 42,
            summary: "Found 5 open restaurants",
            timestamp: "2026-12-24T00:00:00Z",
          },
        ]}
      />
    );
    const toggle = screen.getByRole("button", { name: /Tool Trace \(1 call\)/i });
    fireEvent.click(toggle);
    expect(screen.getByText(/search_restaurants/)).toBeInTheDocument();
    expect(screen.getByText(/Found 5 open restaurants/)).toBeInTheDocument();
  });

  it("enforces high-value (>2000) & budget override checkboxes in ConfirmationModal", async () => {
    const placeSpy = vi.spyOn(commerceService, "placeOrder").mockResolvedValue({
      id: "ord_1",
      order_number: "TWG-20261224-ABC123",
      user_id: "u1",
      restaurant_id: "R001",
      restaurant_name: "Chaat Hub 1",
      confirmation_id: "conf_test_123",
      status: "PLACED",
      delivery_address: "12 MG Road",
      delivery_city: "Bengaluru",
      subtotal_inr: 2400,
      delivery_fee_inr: 0,
      taxes_inr: 120,
      total_inr: 2520,
      estimated_prep_minutes: 15,
      estimated_travel_minutes: 10,
      estimated_eta_minutes: 25,
      high_value_confirmed: true,
      special_instructions: null,
      created_at: "2026-12-24T00:00:00Z",
      updated_at: "2026-12-24T00:00:00Z",
      items: [],
      events: [],
    });

    const preview: OrderPreview = {
      confirmation_id: "conf_test_123",
      confirmation_expires_at: "2026-12-24T01:00:00Z",
      restaurant_id: "R001",
      restaurant_name: "Chaat Hub 1",
      restaurant_is_open: true,
      delivery_address: "12 MG Road",
      delivery_city: "Bengaluru",
      items: [
        {
          dish_id: "D0001",
          dish_name: "Mysore Masala Dosa",
          quantity: 7,
          unit_price: 343,
          line_total: 2401,
          prep_minutes: 10,
        },
      ],
      subtotal_inr: 2401,
      delivery_fee_inr: 0,
      taxes_inr: 120.05,
      total_inr: 2521.05,
      estimated_prep_minutes: 10,
      estimated_travel_minutes: 10,
      estimated_eta_minutes: 20,
      user_budget_inr: 500,
      within_budget: false,
      requires_confirmation: true,
      requires_high_value_reconfirmation: true,
      high_value_threshold_inr: 2000,
      guardrail_warnings: ["Exceeds INR 2000"],
    };

    useCartUiStore.getState().openConfirmation(preview);
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ConfirmationModal />
        </MemoryRouter>
      </QueryClientProvider>
    );

    const placeBtn = screen.getByRole("button", { name: /Place Order/i });
    expect(placeBtn).toBeDisabled();

    // Fill all mandatory delivery address fields first
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Aarav Sharma" } });
    fireEvent.change(screen.getByLabelText(/Mobile Number/i), { target: { value: "+91 9876543210" } });
    fireEvent.change(screen.getByLabelText(/House \/ Flat/i), { target: { value: "Flat 402" } });
    fireEvent.change(screen.getByLabelText(/Street \/ Road Name/i), { target: { value: "12th Main Road" } });
    fireEvent.change(screen.getByLabelText(/Village \/ Area/i), { target: { value: "Indiranagar" } });
    fireEvent.change(screen.getByLabelText(/City \/ Town/i), { target: { value: "Bengaluru" } });
    fireEvent.change(screen.getByLabelText(/District/i), { target: { value: "Bengaluru Urban" } });
    fireEvent.change(screen.getByLabelText(/State \/ Union Territory/i), { target: { value: "Karnataka" } });
    fireEvent.change(screen.getByLabelText(/PIN Code/i), { target: { value: "560038" } });

    const checkboxes = screen.getAllByRole("checkbox");
    expect(checkboxes).toHaveLength(2);
    fireEvent.click(checkboxes[0]);
    expect(placeBtn).toBeDisabled();
    fireEvent.click(checkboxes[1]);
    expect(placeBtn).toBeEnabled();

    fireEvent.click(placeBtn);
    await waitFor(() => {
      expect(placeSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          confirmation_id: "conf_test_123",
          confirm_high_value: true,
          confirm_budget_override: true,
          delivery_address_details: expect.objectContaining({
            full_name: "Aarav Sharma",
            mobile_number: "+91 9876543210",
            house_number: "Flat 402",
            district: "Bengaluru Urban",
            state: "Karnataka",
            pin_code: "560038",
          }),
        })
      );
    });
  });

  it("renders OrderStatus lifecycle steps and cancelled state", () => {
    const { rerender } = render(<OrderStatus status="PREPARING" />);
    expect(screen.getByText("Preparing")).toBeInTheDocument();

    rerender(<OrderStatus status="CANCELLED" />);
    expect(screen.getByText("Order Cancelled")).toBeInTheDocument();
  });

  it("streams SSE tool_call, tool_result, and token events from /api/v1/chat/stream", async () => {
    const sseBody =
      'event: session\ndata: {"session_id":"sess-1"}\n\n' +
      'event: tool_call\ndata: {"toolName":"search_restaurants","args":{"city":"Bengaluru"}}\n\n' +
      'event: tool_result\ndata: {"id":"t1","toolName":"search_restaurants","status":"success","args":{"city":"Bengaluru"},"durationMs":25,"summary":"Found 3 restaurants","timestamp":"2026-12-24T00:00:00Z"}\n\n' +
      'event: token\ndata: {"text":"Here are safe matches."}\n\n' +
      'event: done\ndata: {"session_id":"sess-1","message_id":"m1","provider":"local"}\n\n';

    const encoder = new TextEncoder();
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(encoder.encode(sseBody));
        controller.close();
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        body: stream,
      })
    );

    const tokens: string[] = [];
    const traces: string[] = [];
    let resolvedSession = "";

    await streamGenieChat("spicy under 300", null, {
      onSession: (sid) => {
        resolvedSession = sid;
      },
      onToolResult: (t) => traces.push(t.toolName),
      onToken: (txt) => tokens.push(txt),
    });

    expect(resolvedSession).toBe("sess-1");
    expect(traces).toEqual(["search_restaurants"]);
    expect(tokens.join("")).toBe("Here are safe matches.");
  });

  it("renders LandingPage, LoginPage, SignupPage, ProfilePage, and RestaurantsPage cleanly", async () => {
    const sampleUser: UserProfile = {
      id: "u1",
      email: "user@example.com",
      full_name: "Audit User",
      phone: null,
      diet: "veg",
      allergens: ["peanut"],
      city: "Bengaluru",
      delivery_address: "12 MG Road, Bengaluru",
      lat: 12.97,
      lng: 77.59,
      default_budget_inr: 500,
      is_active: true,
      created_at: "2026-12-24T00:00:00Z",
      updated_at: "2026-12-24T00:00:00Z",
    };

    vi.spyOn(commerceService, "checkHealth").mockResolvedValue({
      status: "ok",
      service: "Twiggy Genie Backend",
      environment: "testing",
    });
    vi.spyOn(commerceService, "searchRestaurants").mockResolvedValue([]);
    vi.spyOn(commerceService, "searchDishes").mockResolvedValue([]);
    vi.spyOn(commerceService, "getCart").mockResolvedValue({
      cart_id: "c1",
      user_id: "u1",
      restaurant_id: null,
      restaurant_name: null,
      restaurant_is_open: null,
      items: [],
      item_count: 0,
      subtotal_inr: 0,
      estimated_delivery_fee_inr: 0,
      estimated_taxes_inr: 0,
      estimated_total_inr: 0,
      estimated_eta_minutes: null,
      validation_warnings: [],
      updated_at: null,
    });
    const updateSpy = vi.spyOn(authService, "updateMe").mockResolvedValue({
      ...sampleUser,
      city: "Mumbai",
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });

    // LandingPage
    useAuthStore.setState({ user: null, token: null, isInitialized: true });
    const { unmount: unmountLanding } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByRole("heading", { name: /Order smarter with Twiggy Genie/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/What are you craving\?/i)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText(/Backend API Online/i)).toBeInTheDocument());
    unmountLanding();

    // LoginPage validation
    const { unmount: unmountLogin } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /^Sign In$/i }));
    await waitFor(() => expect(screen.getByText(/Enter a valid email/i)).toBeInTheDocument());
    unmountLogin();

    // SignupPage supports all 4 diet options
    const { unmount: unmountSignup } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <SignupPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    const dietSelect = screen.getByLabelText(/Diet Preference/i);
    expect(dietSelect.innerHTML).toContain("eggetarian");
    expect(dietSelect.innerHTML).toContain("jain");

    // Verify SignupPage displays backend duplicate-email 409 error cleanly
    vi.spyOn(authService, "signup").mockRejectedValue(
      new Error("An account with this email already exists.")
    );
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Aarav" } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: "dup@example.com" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "Password123!" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Account/i }));
    await waitFor(() =>
      expect(screen.getByText(/An account with this email already exists\./i)).toBeInTheDocument()
    );
    unmountSignup();

    // ProfilePage & RestaurantsPage for authenticated user
    useAuthStore.setState({ user: sampleUser, token: "tok", isInitialized: true });
    const { unmount: unmountProfile } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ProfilePage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /Save Profile Changes/i }));
    await waitFor(() => expect(updateSpy).toHaveBeenCalled());
    unmountProfile();

    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <RestaurantsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    await waitFor(() =>
      expect(screen.getByText(/No restaurants match these filters/i)).toBeInTheDocument()
    );
  });

  it("renders redesigned RestaurantCard and category-grouped MenuList cleanly", () => {
    const { unmount } = render(
      <MemoryRouter>
        <RestaurantCard
          restaurant={{
            id: "R002",
            name: "Biryani Express",
            city: "Mumbai",
            cuisine: "Biryani",
            description: "Slow-cooked Hyderabadi & Lucknowi dum biryanis.",
            description_flagged_untrusted: false,
            lat: 19.076,
            lng: 72.8777,
            rating: 4.7,
            open_hours: "11:00-23:30",
            is_open: true,
            price_band: 2,
            image_url: "/images/restaurants/biryani.svg",
            serves_veg: true,
            serves_nonveg: true,
            estimated_travel_minutes: 12,
          }}
        />
      </MemoryRouter>
    );
    expect(screen.getByText("Biryani Express")).toBeInTheDocument();
    expect(screen.getByAltText("Biryani Express")).toHaveAttribute(
      "src",
      "/images/restaurants/biryani.svg"
    );
    expect(screen.getByTitle("Serves Vegetarian")).toBeInTheDocument();
    expect(screen.getByTitle("Serves Non-Vegetarian")).toBeInTheDocument();
    expect(screen.getByText("Open Now")).toBeInTheDocument();
    unmount();

    render(
      <MenuList
        dishes={[
          {
            id: "D0010",
            restaurant_id: "R002",
            name: "Hyderabadi Chicken Dum Biryani",
            description: "Basmati rice layered with spiced chicken and saffron.",
            category: "Biryani",
            cuisine: "Biryani",
            veg_type: "nonveg",
            jain_friendly: false,
            spice_level: 4,
            allergens: [],
            price: 320,
            prep_minutes: 18,
            rating: 4.8,
            is_available: true,
            image_url: "/images/food/biryani.svg",
            estimated_eta_minutes: 30,
          },
          {
            id: "D0011",
            restaurant_id: "R002",
            name: "Double Ka Meetha",
            description: "Rich bread pudding soaked in saffron cardamom syrup.",
            category: "Desserts",
            cuisine: "Biryani",
            veg_type: "veg",
            jain_friendly: false,
            spice_level: 0,
            allergens: ["dairy", "gluten"],
            price: 140,
            prep_minutes: 8,
            rating: 4.6,
            is_available: true,
            image_url: "/images/food/dessert.svg",
            estimated_eta_minutes: 20,
          },
        ]}
        onAdd={vi.fn()}
      />
    );

    expect(screen.getByRole("button", { name: /All \(2\)/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Biryani \(1\)/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Desserts \(1\)/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Desserts \(1\)/i }));
    expect(screen.getByText("Double Ka Meetha")).toBeInTheDocument();
    expect(screen.queryByText("Hyderabadi Chicken Dum Biryani")).not.toBeInTheDocument();
  });

  it("renders MenuList inline quantity stepper when item is in cart and handles FoodImage fallback", () => {
    const updateSpy = vi.fn();
    const { unmount } = render(
      <MenuList
        dishes={[
          {
            id: "D0001",
            restaurant_id: "R001",
            name: "Mysore Masala Dosa",
            description: "Crisp dosa with Mysore red chutney and potato masala.",
            category: "South Indian Tiffins",
            cuisine: "South Indian",
            veg_type: "veg",
            jain_friendly: false,
            spice_level: 4,
            allergens: [],
            price: 343,
            prep_minutes: 10,
            rating: 4.1,
            is_available: true,
            image_url: "/assets/dishes/mysore-masala-dosa.jpg",
            estimated_eta_minutes: 22,
          },
        ]}
        cartItemsByDishId={{
          D0001: {
            item_id: "ci_1",
            dish_id: "D0001",
            dish_name: "Mysore Masala Dosa",
            veg_type: "veg",
            jain_friendly: false,
            allergens: [],
            quantity: 2,
            unit_price: 343,
            line_total: 686,
            prep_minutes: 10,
            is_available: true,
            dish_image_url: "/assets/dishes/mysore-masala-dosa.jpg",
          },
        }}
        onAdd={vi.fn()}
        onUpdateQty={updateSpy}
      />
    );
    expect(screen.getByText("2")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText(/Increase quantity of Mysore Masala Dosa/i));
    expect(updateSpy).toHaveBeenCalledWith("ci_1", 3);
    unmount();

    render(
      <FoodImage
        src="/assets/dishes/nonexistent-photo.jpg"
        alt="Chicken Dum Biryani"
        category="Biryani"
        cuisine="Biryani"
      />
    );
    const img = screen.getByAltText("Chicken Dum Biryani");
    expect(img).toHaveAttribute("src", "/assets/dishes/nonexistent-photo.jpg");
    fireEvent.error(img);
    expect(img).toHaveAttribute("src", "/assets/fallbacks/biryani.svg");
  });

  it("validates mandatory delivery address fields, mobile, PIN, district, state, and keeps instructions optional", async () => {
    const placeSpy = vi.spyOn(commerceService, "placeOrder").mockResolvedValue({
      id: "ord_addr_1",
      order_number: "TWG-20261225-ADDR01",
      user_id: "u1",
      restaurant_id: "R001",
      restaurant_name: "Chaat Hub 1",
      confirmation_id: "conf_addr_123",
      status: "PLACED",
      delivery_address: "Flat 402, 12th Main Road, Indiranagar, Bengaluru, Bengaluru Urban, Karnataka - 560038 | Aarav Sharma (+91 9876543210)",
      delivery_city: "Bengaluru",
      subtotal_inr: 343,
      delivery_fee_inr: 29,
      taxes_inr: 17.15,
      total_inr: 389.15,
      estimated_prep_minutes: 10,
      estimated_travel_minutes: 10,
      estimated_eta_minutes: 20,
      high_value_confirmed: true,
      special_instructions: null,
      created_at: "2026-12-25T00:00:00Z",
      updated_at: "2026-12-25T00:00:00Z",
      items: [],
      events: [],
    });

    const preview: OrderPreview = {
      confirmation_id: "conf_addr_123",
      confirmation_expires_at: "2026-12-25T01:00:00Z",
      restaurant_id: "R001",
      restaurant_name: "Chaat Hub 1",
      restaurant_is_open: true,
      delivery_address: "Bengaluru",
      delivery_city: "Bengaluru",
      items: [
        {
          dish_id: "D0001",
          dish_name: "Mysore Masala Dosa",
          quantity: 1,
          unit_price: 343,
          line_total: 343,
          prep_minutes: 10,
        },
      ],
      subtotal_inr: 343,
      delivery_fee_inr: 29,
      taxes_inr: 17.15,
      total_inr: 389.15,
      estimated_prep_minutes: 10,
      estimated_travel_minutes: 10,
      estimated_eta_minutes: 20,
      user_budget_inr: 1000,
      within_budget: true,
      requires_confirmation: true,
      requires_high_value_reconfirmation: false,
      high_value_threshold_inr: 2000,
      guardrail_warnings: [],
    };

    useAuthStore.setState({ user: null, token: null });
    useCartUiStore.getState().openConfirmation(preview);
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ConfirmationModal />
        </MemoryRouter>
      </QueryClientProvider>
    );

    const placeBtn = screen.getByRole("button", { name: /Place Order/i });
    expect(placeBtn).toBeDisabled();

    // Enter only house number -> still disabled & blurring empty fields shows inline errors
    fireEvent.change(screen.getByLabelText(/House \/ Flat/i), { target: { value: "Flat 402" } });
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "" } });
    fireEvent.blur(screen.getByLabelText(/Full Name/i));
    expect(screen.getByText("Please enter your full name.")).toBeInTheDocument();
    expect(placeBtn).toBeDisabled();

    // Invalid mobile number & invalid PIN code
    fireEvent.change(screen.getByLabelText(/Mobile Number/i), { target: { value: "12345" } });
    fireEvent.blur(screen.getByLabelText(/Mobile Number/i));
    expect(screen.getByText("Please enter a valid mobile number.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/PIN Code/i), { target: { value: "1234" } });
    fireEvent.blur(screen.getByLabelText(/PIN Code/i));
    expect(screen.getByText("Please enter a valid 6-digit PIN code.")).toBeInTheDocument();

    // Whitespace-only district rejected
    fireEvent.change(screen.getByLabelText(/District/i), { target: { value: "   " } });
    fireEvent.blur(screen.getByLabelText(/District/i));
    expect(screen.getByText("Please enter your district.")).toBeInTheDocument();
    expect(placeBtn).toBeDisabled();

    // Complete all mandatory fields, leave Landmark and Special Instructions empty
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Aarav Sharma" } });
    fireEvent.change(screen.getByLabelText(/Mobile Number/i), { target: { value: "9876543210" } });
    fireEvent.change(screen.getByLabelText(/Street \/ Road Name/i), { target: { value: "12th Main Road" } });
    fireEvent.change(screen.getByLabelText(/Village \/ Area/i), { target: { value: "Indiranagar" } });
    fireEvent.change(screen.getByLabelText(/City \/ Town/i), { target: { value: "Bengaluru" } });
    fireEvent.change(screen.getByLabelText(/District/i), { target: { value: "Bengaluru Urban" } });
    fireEvent.change(screen.getByLabelText(/State \/ Union Territory/i), { target: { value: "Karnataka" } });
    fireEvent.change(screen.getByLabelText(/PIN Code/i), { target: { value: "560038" } });

    expect(placeBtn).toBeEnabled();
    fireEvent.click(placeBtn);

    await waitFor(() => {
      expect(placeSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          confirmation_id: "conf_addr_123",
          special_instructions: null,
          delivery_address_details: expect.objectContaining({
            full_name: "Aarav Sharma",
            mobile_number: "9876543210",
            house_number: "Flat 402",
            street_name: "12th Main Road",
            locality: "Indiranagar",
            landmark: null,
            city: "Bengaluru",
            district: "Bengaluru Urban",
            state: "Karnataka",
            pin_code: "560038",
          }),
        })
      );
    });
  });

  it("resolves dev proxy vs Render production API base URL without duplicate /api prefixes", () => {
    expect(resolveApiBaseUrl(true, "https://twiggy-genie-4wls.onrender.com")).toBe("");
    expect(resolveApiBaseUrl(false, "")).toBe("https://twiggy-genie-4wls.onrender.com");
    expect(resolveApiBaseUrl(false, "https://twiggy-genie-4wls.onrender.com/")).toBe(
      "https://twiggy-genie-4wls.onrender.com"
    );
    expect(resolveApiBaseUrl(false, "https://twiggy-genie-4wls.onrender.com/api/")).toBe(
      "https://twiggy-genie-4wls.onrender.com"
    );
  });
});
