import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Dialog from "../../components/layout/Dialog";
import { api } from "../../api";
import { money } from "../../lib/format";

export default function OrderHistoryDialog({ token, cart, manual, onClose, onReorder }) {
  const [page, setPage] = useState(0);
  const size = 20;
  const history = useQuery({ queryKey: ["orders", token, page], queryFn: () => api(`/api/orders?limit=${size}&offset=${page * size}`, token), refetchInterval: 5000 });
  return <Dialog title="Order history" wide onClose={onClose} busy={manual.busy}>
    {manual.error && <p className="error" role="alert">{manual.error}</p>}
    {cart?.items?.length > 0 && <p className="rounded-lg bg-amber-50 p-3 text-amber-900">Clear your existing cart before reordering. No items will be removed automatically.</p>}
    {history.isPending ? <p>Loading orders…</p> : history.isError ? <div><p className="error">{history.error.message}</p><button onClick={() => history.refetch()}>Retry</button></div> : <>
      {!history.data?.length && <p>No orders on this page.</p>}
      {history.data?.map(order => <article key={order.order_id} className="grid gap-2 rounded-xl border border-stone-200 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><b>{order.restaurant_name}</b><span className="rounded-full bg-stone-100 px-2 py-1 text-xs">{order.status.replaceAll("_", " ")}</span></div>
        <small>{new Date(order.created_at).toLocaleString("en-IN")} · #{order.order_id.slice(0, 8)}</small>
        {order.items.map(item => <div key={item.dish_id} className="flex justify-between gap-2 text-sm"><span>{item.quantity} × {item.name}</span><span>{money(item.unit_price_paise * item.quantity / 100)}</span></div>)}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-stone-100 pt-2"><b>{money(order.total)}</b><button className="border border-stone-200 text-[#235c3b]" disabled={manual.busy || !cart || cart.items.length > 0} onClick={() => onReorder(order.order_id)}>Add previous items</button></div>
      </article>)}
      <div className="flex items-center justify-between"><button disabled={page === 0} onClick={() => setPage(p => p - 1)}>Previous</button><small>Page {page + 1}</small><button disabled={history.data?.length < size} onClick={() => setPage(p => p + 1)}>Next</button></div>
    </>}
  </Dialog>;
}
