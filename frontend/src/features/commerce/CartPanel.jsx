import { ShoppingBag, Utensils, Clock, MapPin } from "lucide-react";
import { money } from "../../lib/format";
import { steps } from "../../lib/constants";
export default function CartPanel({
  cart,
  order,
  address,
  profile,
  busy,
  send,
  setModal,
}) {
  return (
    <aside className="cart-panel flex flex-col gap-3.5 overflow-auto border-l border-stone-200 bg-white p-4 max-[600px]:overflow-visible">
      <div className="panel-heading flex items-center gap-2">
        <ShoppingBag size={21} />
        <h2>Your cart</h2>
        <span className="count">
          {cart.data?.items?.reduce((n, i) => n + i.quantity, 0) || 0}
        </span>
      </div>
      {cart.isError ? (
        <p className="error">{cart.error.message}</p>
      ) : !cart.data?.items?.length ? (
        <div className="empty">
          <ShoppingBag size={36} />
          <b>Your cart is empty</b>
          <p>Ask Genie to find something tasty.</p>
        </div>
      ) : (
        <>
          <div className="cart-items">
            {cart.data.items.map((i) => (
              <div className="cart-item" key={i.id}>
                <div className="food-icon grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#e5efe3] text-[#235c3b]">
                  <Utensils size={20} />
                </div>
                <div>
                  <b>{i.name}</b>
                  <small>
                    {money(i.price)} × {i.quantity}
                  </small>
                  <div className="item-actions flex items-center gap-2 mt-1.5">
                    <button
                      disabled={busy}
                      onClick={() =>
                        send(`Set quantity of ${i.name} to ${i.quantity - 1}`)
                      }
                    >
                      −
                    </button>
                    <span>{i.quantity}</span>
                    <button
                      disabled={busy}
                      onClick={() =>
                        send(`Set quantity of ${i.name} to ${i.quantity + 1}`)
                      }
                    >
                      +
                    </button>
                  </div>
                </div>
                <b>{money(i.subtotal_paise / 100)}</b>
              </div>
            ))}
          </div>
          <div className="total flex justify-between text-lg">
            <span>Total</span>
            <b>{money(cart.data.total)}</b>
          </div>
          <div className="meta flex items-center gap-2 text-stone-500">
            <Clock size={16} /> {cart.data.eta_minutes} min estimated delivery
          </div>
          <button
            className="primary wide bg-[#235c3b] text-white hover:bg-[#19482d] w-full"
            disabled={busy}
            onClick={() => send("Preview my current cart for confirmation")}
          >
            Review order
          </button>
        </>
      )}
      <div className="section grid gap-2 border-t border-stone-200 pt-4">
        <h3>
          <MapPin size={17} /> Delivery address
        </h3>
        <p>{address?.address || "No default address"}</p>
        <button disabled={busy} onClick={() => setModal("prefs")}>
          Manage address
        </button>
      </div>
      <div className="section grid gap-2 border-t border-stone-200 pt-4">
        <h3>
          <Clock size={17} /> Latest order
        </h3>
        {order.isError ? (
          <p className="error">{order.error.message}</p>
        ) : order.data ? (
          <>
            <div className="order-id">
              {order.data.order_id.slice(0, 8)} · {money(order.data.total)}
            </div>
            {order.data.status === "CANCELLED" ? (
              <p className="error">Cancelled</p>
            ) : (
              steps.map((s, i) => (
                <div
                  className={
                    "step " +
                    (i <= steps.indexOf(order.data.status) ? "complete" : "")
                  }
                  key={s}
                >
                  <span />
                  {s.replaceAll("_", " ").toLowerCase()}
                </div>
              ))
            )}
            {["PLACED", "ACCEPTED", "PREPARING"].includes(
              order.data.status,
            ) && (
              <button
                disabled={busy}
                onClick={() => send(`Cancel order ${order.data.order_id}`)}
              >
                Cancel order
              </button>
            )}
          </>
        ) : (
          <p>No orders yet.</p>
        )}
      </div>
      <div className="section grid gap-2 border-t border-stone-200 pt-4">
        <h3>Food preferences</h3>
        <div className="chips flex flex-wrap gap-1.5">
          <span className="chip selected">{profile.diet}</span>
          {profile.allergens.map((a) => (
            <span className="chip" key={a}>
              No {a}
            </span>
          ))}
        </div>
        <p>Default budget: {money(profile.budget)}</p>
      </div>
    </aside>
  );
}
