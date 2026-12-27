import { Minus, Plus, Trash2, Utensils } from "lucide-react";
import { money } from "../../lib/format";

export default function CartItems({ items, busy, mutate }) {
  return <div className="grid">
    {items.map(item => <div className="cart-item" key={item.id}>
      <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#e5efe3] text-[#235c3b]"><Utensils size={20} /></div>
      <div>
        <b>{item.name}</b>
        <small>{money(item.price)} × {item.quantity}</small>
        <div className="item-actions mt-1.5 flex flex-wrap items-center gap-2">
          <button type="button" aria-label={`Decrease ${item.name}`} disabled={busy} onClick={() => mutate({ dish_id: item.id, operation: "set", quantity: item.quantity - 1 })}><Minus size={13} /></button>
          <span aria-label="Quantity" className="tabular-nums">{item.quantity}</span>
          <button type="button" aria-label={`Increase ${item.name}`} disabled={busy || item.quantity >= 100} onClick={() => mutate({ dish_id: item.id, operation: "add", quantity: 1 })}><Plus size={13} /></button>
          <button type="button" aria-label={`Remove ${item.name}`} title="Remove item" disabled={busy} onClick={() => mutate({ dish_id: item.id, operation: "remove" })}><Trash2 size={13} /></button>
        </div>
      </div>
      <b className="shrink-0">{money(item.subtotal_paise / 100)}</b>
    </div>)}
  </div>;
}
