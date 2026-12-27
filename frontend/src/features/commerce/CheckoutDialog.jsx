import { useEffect, useState } from "react";
import { CheckCircle2, Clock, MapPin, ShieldCheck } from "lucide-react";
import Dialog from "../../components/layout/Dialog";
import { approvalAction } from "./checkoutPolicy";
import { money } from "../../lib/format";

export default function CheckoutDialog({ preview, currentCart, manual, onClose, onRefresh }) {
  const [extra, setExtra] = useState(false);
  const [placed, setPlaced] = useState(null);
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const seconds = Math.max(0, Math.ceil((Date.parse(preview.expires_at) - now) / 1000));
  const stale = !currentCart || currentCart.cart_id !== preview.cart_id || currentCart.version !== preview.version;
  const valid = !stale && seconds > 0;

  async function confirm() {
    if (manual.busy || placed) return;
    const action = approvalAction(preview, currentCart, extra, Date.now());
    if (action === "refresh") return;
    if (action === "ask_again") { setExtra(true); return; }
    const order = await manual.place(preview, extra);
    if (order) setPlaced(order);
  }

  return <Dialog title={placed ? "Order confirmed" : "Review your order"} busy={manual.busy} onClose={onClose}>
    {placed ? <div className="grid justify-items-center gap-3 py-5 text-center" role="status">
      <CheckCircle2 size={48} className="text-[#235c3b]" />
      <h2>You're all set!</h2>
      <p>Order {placed.order_id.slice(0, 8)} · {money(placed.total)}</p>
      <p className="text-stone-500">Track your simulated delivery in the order panel.</p>
      <button className="primary w-full bg-[#235c3b] text-white" onClick={onClose}>Done</button>
    </div> : <>
      <div className="grid gap-2">
        {preview.items.map(item => <div key={item.id} className="flex items-start justify-between gap-3 border-b border-stone-100 py-2">
          <div><b>{item.name}</b><small>{item.quantity} × {money(item.price)}</small></div>
          <b className="shrink-0">{money(item.subtotal_paise / 100)}</b>
        </div>)}
      </div>
      <div className="flex items-center justify-between text-lg font-bold"><span>Total</span><span>{money(preview.total)}</span></div>
      {preview.budget_paise != null && <small>Cart budget: {money(preview.budget_paise / 100)}</small>}
      <div className="grid gap-2 rounded-xl bg-stone-50 p-3 text-sm">
        <div className="flex gap-2"><MapPin size={17} className="shrink-0" />{preview.address?.address}</div>
        <div className="flex gap-2"><Clock size={17} />Estimated delivery: {preview.eta_minutes} min</div>
        <div className="flex gap-2"><ShieldCheck size={17} />Simulated payment and delivery</div>
      </div>
      {!valid && <p role="alert" className="rounded-lg bg-amber-50 p-3 text-amber-900">{stale ? "Your cart changed." : "This preview expired."} Review the current cart before placing an order.</p>}
      {valid && <small>Preview expires in {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</small>}
      {extra && valid && <div role="alert" className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">This is a high-value order totaling {money(preview.total)}. Please confirm again to authorize it.</div>}
      {manual.error && <p role="alert" className="error">{manual.error} Check latest orders before retrying if the connection was interrupted.</p>}
      {valid ? <button className="primary w-full bg-[#235c3b] text-white" disabled={manual.busy} onClick={confirm}>
        {manual.busy ? "Processing…" : extra ? `Confirm again · ${money(preview.total)}` : `Confirm order · ${money(preview.total)}`}
      </button> : <button className="primary w-full bg-[#235c3b] text-white" disabled={manual.busy || !currentCart?.items?.length} onClick={onRefresh}>Review updated cart</button>}
      <button disabled={manual.busy} onClick={onClose}>Back to cart</button>
    </>}
  </Dialog>;
}
