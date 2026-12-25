import { useEffect, type ReactNode } from "react";
import { X } from "lucide-react";
import { Navbar } from "./Navbar";
import { Sidebar } from "./Sidebar";
import { Footer } from "./Footer";
import { CartPanel } from "../cart/CartPanel";
import { ConfirmationModal } from "../order/ConfirmationModal";
import { useCartUiStore } from "../../store/cartUiStore";

export function MainLayout({
  children,
  showCartSidebar = true,
}: {
  children: ReactNode;
  showCartSidebar?: boolean;
}) {
  const { isDrawerOpen, closeDrawer, toastMessage, clearToast } = useCartUiStore();

  useEffect(() => {
    if (!toastMessage) return;
    const t = setTimeout(clearToast, 4000);
    return () => clearTimeout(t);
  }, [toastMessage, clearToast]);

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <Navbar />

      <div className="mx-auto flex w-full max-w-7xl flex-1">
        <Sidebar />
        <main className="min-w-0 flex-1 p-4 sm:p-6">{children}</main>
        {showCartSidebar && (
          <aside className="hidden w-88 shrink-0 border-l border-stone-200 bg-white p-4 xl:block">
            <div className="sticky top-20">
              <CartPanel />
            </div>
          </aside>
        )}
      </div>

      <Footer />

      {/* Mobile / Slide-over Cart Drawer */}
      {isDrawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-stone-950/50 backdrop-blur-xs">
          <div className="flex h-full w-full max-w-md flex-col bg-white p-4 shadow-2xl">
            <div className="mb-3 flex items-center justify-between border-b border-stone-200 pb-3">
              <h2 className="text-base font-semibold text-stone-900">Your Cart</h2>
              <button
                type="button"
                onClick={closeDrawer}
                aria-label="Close cart drawer"
                className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <CartPanel onAfterPreview={closeDrawer} />
            </div>
          </div>
        </div>
      )}

      {/* Explicit Two-Step Order Confirmation Modal */}
      <ConfirmationModal />

      {/* Toast Notifications */}
      {toastMessage && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 flex items-center gap-3 rounded-xl border px-4 py-3 text-sm font-medium shadow-lg ${
            toastMessage.type === "error"
              ? "border-red-200 bg-red-50 text-red-800"
              : toastMessage.type === "success"
                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                : "border-stone-200 bg-white text-stone-800"
          }`}
        >
          <span>{toastMessage.text}</span>
          <button
            type="button"
            onClick={clearToast}
            className="rounded p-0.5 hover:bg-black/5"
            aria-label="Dismiss notification"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
    </div>
  );
}
