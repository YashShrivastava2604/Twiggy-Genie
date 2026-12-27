import { useEffect, useRef } from "react";
import { Menu, MapPin } from "lucide-react";
import MessageList from "./MessageList";
import Composer from "./Composer";
export default function ChatPanel({chat, profile, side, setSide, setModal, address, addresses, cart, reviewOrder, order, liveTracking}) {
const {thread, input, setInput, busy, notice} = chat;
const send = text => { if (!busy) return chat.send(text); };
const bottom = useRef(null);
const message = thread.messages.at(-1);
const current = message?.pending_cart_id === cart.data?.cart_id && message?.pending_cart_version === cart.data?.version && (!message?.pending_expires_at || Date.parse(message.pending_expires_at) > Date.now());
const last = current ? message : { ...message, pending: null };
const hasMessages = thread.messages.length > 0;
  useEffect(() => {
    if (hasMessages) bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [thread.messages, hasMessages]);

return (
      <main className="chat-panel flex min-h-0 min-w-0 flex-col max-[600px]:h-[85dvh]">
        <header>
          <button
            className="mobile"
            onClick={() => setSide(!side)}
            aria-label="Menu"
          >
            <Menu />
          </button>
          <div>
            <b>Genie assistant</b>
            <small>
              <span className="dot" /> MCP connected via backend
            </small>
          </div>
          <button
            disabled={busy}
            onClick={() => setModal("prefs")}
            className="location"
          >
            <MapPin size={17} />
            {profile.city}
          </button>
        </header>
        {order?.data && !["DELIVERED", "CANCELLED"].includes(order.data.status) && <div role="status" className="flex items-center justify-between gap-2 border-b border-green-100 bg-green-50 px-5 py-2 text-xs text-green-900"><span>Order {order.data.order_id.slice(0,8)} · {order.data.status.replaceAll("_", " ").toLowerCase()}</span><span>{liveTracking ? "Live tracking" : "Updating"}</span></div>}
        <MessageList {...{thread,busy,send,bottom}} />
        <Composer {...{address,addresses,busy,setModal,notice,last,send,input,setInput,reviewOrder}} dismissApproval={chat.dismissApproval} />
      </main>
);
}
