import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { base } from "../../api";
import { readEvents } from "../../lib/sse";

export function useOrderEvents(token) {
  const q = useQueryClient();
  const [connected, setConnected] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function connect() {
      try {
        const response = await fetch(base + "/api/orders/events", {
          headers: { Authorization: `Bearer ${token}`, Accept: "text/event-stream" },
          signal: controller.signal,
        });
        if (!response.ok) throw new Error(`Order stream: ${response.status}`);
        setConnected(true);
        await readEvents(response, (event, data) => {
          if (event === "order") {
            const old = q.getQueryData(["order", token]);
            q.setQueryData(["order", token], data);
            if (old?.order_id !== data?.order_id || old?.status !== data?.status) {
              q.invalidateQueries({ queryKey: ["orders", token] });
            }
          }
        });
      } catch {
        // REST polling remains enabled while the stream reconnects.
      } finally {
        if (!controller.signal.aborted) {
          setConnected(false);
          timer = setTimeout(connect, 5000);
        }
      }
    }
    connect();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [token, q]);
  return connected;
}
