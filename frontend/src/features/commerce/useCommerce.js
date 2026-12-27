import { useQuery } from "@tanstack/react-query";
import { api } from "../../api";
import { useOrderEvents } from "./useOrderEvents";
export function useCommerce(token, profile) {
  const liveTracking = useOrderEvents(token);
  const cart = useQuery({
    queryKey: ["cart", token],
    queryFn: () => api("/api/cart", token),
    refetchInterval: 5000,
  });
  const order = useQuery({
    queryKey: ["order", token],
    queryFn: async () => {
      try {
        return await api("/api/orders/latest", token);
      } catch (e) {
        if (e.status === 404) return null;
        throw e;
      }
    },
    refetchInterval: liveTracking ? 30000 : 3000,
  });
  const addresses = useQuery({
    queryKey: ["addresses", token],
    queryFn: () => api("/api/addresses", token),
  });
  const address = addresses.data?.find(
    (a) => a.is_default && a.city === profile.city,
  );
return {cart, order, addresses, address, liveTracking};
}
