import { ShoppingBag, Clock, MapPin, Search } from "lucide-react";
import { money } from "../../lib/format";
import CartItems from "./CartItems";
import OrderTracker from "./OrderTracker";

export default function CartPanel({ cart, order, address, profile, busy, manual, liveTracking, onReview, onBrowse, onClear, onCancel, onHistory, setModal }) {
  const data = cart.data;
  return <aside className="cart-panel flex flex-col gap-3.5 overflow-auto border-l border-stone-200 bg-white p-4 max-[600px]:overflow-visible" aria-label="Cart and orders">
    <div className="flex items-center gap-2"><ShoppingBag size={21} /><h2>Your cart</h2><span className="count">{data?.items?.reduce((sum, item) => sum + item.quantity, 0) || 0}</span></div>
    <button className="w-full border border-stone-200 text-[#235c3b]" disabled={busy} onClick={onBrowse}><Search size={17} /> Browse food</button>
    {manual.error && <p className="error rounded-lg bg-red-50 p-2" role="alert">{manual.error}</p>}
    {manual.notice && <p className="success rounded-lg bg-green-50 p-2" role="status">{manual.notice}</p>}
    {cart.isPending ? <div className="grid gap-3 py-4" role="status" aria-label="Loading cart"><div className="h-12 animate-pulse rounded-lg bg-stone-100" /><div className="h-10 animate-pulse rounded-lg bg-stone-100" /></div> : cart.isError ? <><p className="error">{cart.error.message}</p><button onClick={() => cart.refetch()}>Retry cart</button></> : !data?.items?.length ? <div className="empty"><ShoppingBag size={36} /><b>Your cart is empty</b><p>Browse menus or ask Genie to find something tasty.</p></div> : <>
      <CartItems items={data.items} busy={busy} mutate={manual.mutate} />
      <div className="flex justify-between text-lg font-bold"><span>Total</span><span>{money(data.total)}</span></div>
      {data.budget_paise != null && <small>Cart budget: {money(data.budget_paise / 100)}</small>}
      <div className="flex items-center gap-2 text-stone-500"><Clock size={16} />{data.address ? `${data.eta_minutes} min estimated delivery` : "Set a delivery address for ETA"}</div>
      <button className="primary w-full bg-[#235c3b] text-white hover:bg-[#19482d]" disabled={busy} onClick={onReview}>Review order</button>
      <button className="text-stone-500" disabled={busy} onClick={onClear}>Clear cart</button>
    </>}
    <section className="section grid gap-2 border-t border-stone-200 pt-4"><h3><MapPin size={17} /> Delivery address</h3><p>{address?.address || "No default address"}</p><button disabled={busy} onClick={() => setModal("prefs")}>Manage address</button></section>
    <OrderTracker {...{order, busy, onCancel, onHistory, liveTracking}} />
    <section className="section grid gap-2 border-t border-stone-200 pt-4"><h3>Food preferences</h3><div className="flex flex-wrap gap-1"><span className="chip selected">{profile.diet}</span>{profile.allergens.map(a => <span className="chip" key={a}>No {a.replaceAll("_", " ")}</span>)}</div><p>Default budget: {money(profile.budget)}</p></section>
  </aside>;
}
