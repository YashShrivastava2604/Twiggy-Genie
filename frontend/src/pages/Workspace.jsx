import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../store/auth";
import { useChat } from "../features/chat/useChat";
import { useCommerce } from "../features/commerce/useCommerce";
import { useManualCommerce } from "../features/commerce/useManualCommerce";
import Sidebar from "../components/layout/Sidebar";
import ChatPanel from "../features/chat/ChatPanel";
import CartPanel from "../features/commerce/CartPanel";
import CheckoutDialog from "../features/commerce/CheckoutDialog";
import MenuDialog from "../features/commerce/MenuDialog";
import OrderHistoryDialog from "../features/commerce/OrderHistoryDialog";
import ActionDialog from "../features/commerce/ActionDialog";
import Auth from "../features/auth/Auth";
import Preferences from "../components/preferences/Preferences";

export default function Workspace({ token, profile }) {
  const chat = useChat(token);
  const commerce = useCommerce(token, profile);
  const manual = useManualCommerce(token, commerce.cart.data, chat.invalidateApproval);
  const [modal, setModal] = useState("");
  const [side, setSide] = useState(false);
  const [checkout, setCheckout] = useState(null);
  const [cancelId, setCancelId] = useState(null);
  const q = useQueryClient();
  const setToken = useAuth(s => s.setToken);
  const busy = chat.busy || manual.busy;
  const signOut = () => { q.clear(); setToken(""); };
  const close = () => setModal("");

  function openModal(kind) {
    if (busy) return;
    manual.resetFeedback();
    setModal(kind);
  }
  async function reviewOrder() {
    if (busy) return;
    const preview = await manual.preview();
    if (preview) { setCheckout(preview); setModal("checkout"); }
  }
  function requestCancel(id) {
    setCancelId(id);
    openModal("cancel");
  }
  async function clearCart() {
    if (await manual.mutate({ operation: "clear" })) close();
  }
  async function cancelOrder() {
    if (await manual.cancel(cancelId)) close();
  }

  return <div className="workspace grid h-[100dvh] grid-cols-[245px_minmax(0,1fr)_320px] max-[1050px]:grid-cols-[200px_minmax(0,1fr)_270px] max-[800px]:grid-cols-[minmax(0,1fr)_240px] max-[600px]:flex max-[600px]:h-auto max-[600px]:flex-col">
    <Sidebar {...chat} {...{ side, setSide, profile, signOut }} busy={busy} setModal={openModal} />
    <ChatPanel {...{ profile, side, setSide, reviewOrder }} setModal={openModal} chat={{ ...chat, busy }} {...commerce} />
    <CartPanel {...commerce} {...{ profile, manual, busy }} setModal={openModal} onReview={reviewOrder} onBrowse={() => openModal("menu")} onClear={() => openModal("clear")} onCancel={requestCancel} onHistory={() => openModal("history")} />
    {modal === "checkout" && checkout && <CheckoutDialog key={checkout.confirmation_id} preview={checkout} currentCart={commerce.cart.data} manual={manual} onClose={close} onRefresh={reviewOrder} />}
    {modal === "menu" && <MenuDialog {...{ token, profile, manual }} cart={commerce.cart.data} onClose={close} />}
    {modal === "history" && <OrderHistoryDialog token={token} cart={commerce.cart.data} manual={manual} onClose={close} onReorder={async id => { if (await manual.reorder(id)) close(); }} />}
    {modal === "clear" && <ActionDialog title="Clear your cart?" description="This removes all items and invalidates previous order previews. Your order history is not affected." actionLabel="Clear cart" manual={manual} onClose={close} onConfirm={clearCart} />}
    {modal === "cancel" && <ActionDialog title="Cancel this order?" description="Cancellation is only possible before dispatch. This cannot be undone." actionLabel="Cancel order" manual={manual} onClose={close} onConfirm={cancelOrder} />}
    {["eval", "prefs"].includes(modal) && <div className="overlay fixed inset-0 z-50 grid min-h-[100dvh] place-items-center overflow-auto bg-black/40 p-5" role="dialog" aria-modal="true" aria-label={modal === "eval" ? "Evaluation session" : "Preferences"}>
      {modal === "eval" ? <Auth evaluation onClose={close} /> : <Preferences {...{ profile, token }} close={() => { close(); chat.invalidateApproval(); chat.setNotice("Review a fresh preview before confirming."); }} />}
    </div>}
  </div>;
}
