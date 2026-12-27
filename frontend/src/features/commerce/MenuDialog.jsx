import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, Plus, Clock } from "lucide-react";
import Dialog from "../../components/layout/Dialog";
import { api } from "../../api";
import { money } from "../../lib/format";

export default function MenuDialog({ token, profile, cart, manual, onClose }) {
  const [draft, setDraft] = useState("");
  const [query, setQuery] = useState("");
  const [price, setPrice] = useState("");
  const [filters, setFilters] = useState({ query: "", limit: 20 });
  const results = useQuery({
    queryKey: ["menu", token, profile.city, profile.diet, profile.allergens, filters],
    queryFn: () => api("/api/restaurants/search", token, filters),
  });
  function search(event) {
    event.preventDefault();
    setQuery(draft.trim());
    setFilters({ query: draft.trim(), limit: 20, ...(price ? { max_price: Number(price) } : {}) });
  }
  return <Dialog title={`Browse food · ${profile.city}`} wide busy={manual.busy} onClose={onClose}>
    <p className="text-sm text-stone-500">Only open restaurants and dishes compatible with your profile are shown. Add items directly without Genie.</p>
    <form onSubmit={search} className="!flex flex-wrap items-end gap-2">
      <label className="min-w-[12rem] flex-1">Dish, restaurant or cuisine<input value={draft} onChange={e => setDraft(e.target.value)} placeholder="e.g. dosa" maxLength={120} /></label>
      <label className="w-28">Max price (₹)<input type="number" min="1" max="1000000" value={price} onChange={e => setPrice(e.target.value)} placeholder="Any" /></label>
      <button className="primary bg-[#235c3b] text-white" disabled={results.isFetching || manual.busy}><Search size={16} /> Search</button>
    </form>
    {manual.error && <p className="error" role="alert">{manual.error}</p>}
    {manual.notice && <p className="success" role="status">{manual.notice}</p>}
    {cart?.restaurant_id && <div className="rounded-lg bg-stone-50 p-3 text-sm">Your cart belongs to one restaurant. Clear it explicitly in the cart panel before choosing another restaurant.</div>}
    {results.isPending ? <p role="status">Loading menus…</p> : results.isError ? <div className="grid gap-2"><p className="error">{results.error.message}</p><button onClick={() => results.refetch()}>Retry</button></div> : !results.data?.length ? <p>No matching dishes{query ? ` for “${query}”` : ""}. Try another search.</p> : results.data.map(restaurant => <section key={restaurant.id} className="grid gap-2 rounded-xl border border-stone-200 p-4">
      <div><h3>{restaurant.name}</h3><small>{restaurant.cuisine} · ★ {restaurant.rating}</small></div>
      {restaurant.dishes.map(dish => {
        const quantity = cart?.items?.find(i => i.id === dish.id)?.quantity || 0;
        const wrongRestaurant = cart?.restaurant_id && cart.restaurant_id !== restaurant.id;
        return <div key={dish.id} className="flex items-center gap-3 border-t border-stone-100 pt-3">
          <div className="min-w-0 flex-1"><b className="break-words">{dish.name}</b><small>{dish.veg_type} · spice {dish.spice_level}/5 · {money(dish.price)}</small><small className="flex items-center gap-1"><Clock size={12} /> {dish.eta_minutes} min · {dish.allergens.length ? `Contains ${dish.allergens.join(", ")}` : "No listed allergens"}</small></div>
          <button type="button" className="rounded-lg border border-stone-200 text-[#235c3b]" disabled={manual.busy || !cart || wrongRestaurant || quantity >= 100} onClick={() => manual.mutate({dish_id: dish.id, quantity: 1, operation: "add"})} aria-label={`Add ${dish.name}`}><Plus size={15} />{quantity ? `${quantity} in cart` : "Add"}</button>
        </div>;
      })}
    </section>)}
  </Dialog>;
}
