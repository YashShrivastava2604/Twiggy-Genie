import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../../api";

// All browser mutations use REST. Never send synthetic chat messages.
export function useManualCommerce(token, cart, onCartChange) {
  const queryClient = useQueryClient();
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refresh() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["cart", token] }),
      queryClient.invalidateQueries({ queryKey: ["order", token] }),
      queryClient.invalidateQueries({ queryKey: ["orders", token] }),
    ]);
  }

  async function run(action, { changesCart = false, success = "" } = {}) {
    if (lock.current) return null;
    lock.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await action();
      if (changesCart) onCartChange();
      if (success) setNotice(success);
      return result;
    } catch (err) {
      setError(err.message || "Request failed. Check your cart and orders before retrying.");
      return null;
    } finally {
      try { await refresh(); } finally {
        lock.current = false;
        setBusy(false);
      }
    }
  }

  function mutate(body) {
    if (!cart) return Promise.resolve(null);
    return run(async () => {
      const result = await api("/api/cart/items", token, { ...body, expected_version: cart.version });
      queryClient.setQueryData(["cart", token], result);
      return result;
    }, { changesCart: true, success: "Cart updated." });
  }

  function reorder(orderId) {
    if (!cart) return Promise.resolve(null);
    return run(async () => {
      const result = await api(`/api/orders/${orderId}/reorder`, token, { expected_version: cart.version });
      queryClient.setQueryData(["cart", token], result);
      return result;
    }, { changesCart: true, success: "Previous items added at current prices. Review your cart before ordering." });
  }

  function preview() {
    if (!cart) return Promise.resolve(null);
    return run(() => api(`/api/orders/preview?expected_version=${cart.version}`, token, undefined, "POST"));
  }

  function place(preview, extraApproved) {
    return run(() => api("/api/orders/place", token, {
      confirmation_id: preview.confirmation_id,
      confirmed: true,
      high_value_confirmed: extraApproved,
    }), { changesCart: true, success: "Order placed. Track delivery in your order panel." });
  }

  function cancel(orderId) {
    return run(() => api(`/api/orders/${orderId}/cancel`, token, undefined, "POST"), {
      success: "Order cancelled.",
    });
  }

  return { busy, error, notice, resetFeedback: () => { setError(""); setNotice(""); }, mutate, reorder, preview, place, cancel };
}
