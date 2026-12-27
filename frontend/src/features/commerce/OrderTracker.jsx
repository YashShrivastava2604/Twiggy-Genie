import { Clock, History } from "lucide-react";
import { money } from "../../lib/format";
import { steps } from "../../lib/constants";

export default function OrderTracker({ order, busy, onCancel, onHistory, liveTracking }) {
  const latest = order.data;
  return <section className="section grid gap-2 border-t border-stone-200 pt-4">
    <h3><Clock size={17} /> Latest order {liveTracking && <span className="ml-auto rounded-full bg-green-50 px-2 py-1 text-[10px] font-medium text-green-800">Live</span>}</h3>
    {order.isError ? <p className="error">{order.error.message}</p> : order.isPending ? <p>Loading order…</p> : latest ? <>
      <div className="order-id">{latest.order_id.slice(0, 8)} · {money(latest.total)}</div>
      {latest.status === "CANCELLED" ? <p className="error">Cancelled</p> : steps.map((step, i) => <div key={step} className={`step ${i <= steps.indexOf(latest.status) ? "complete" : ""}`}><span />{step.replaceAll("_", " ").toLowerCase()}</div>)}
      {["PLACED", "ACCEPTED", "PREPARING"].includes(latest.status) && <button disabled={busy} onClick={() => onCancel(latest.order_id)}>Cancel order</button>}
    </> : <p>No orders yet.</p>}
    <button disabled={busy} onClick={onHistory}><History size={15} /> Order history</button>
  </section>;
}
