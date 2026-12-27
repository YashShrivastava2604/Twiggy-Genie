import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { centers } from "../../lib/constants";
import { api } from "../../api";
import PrefFields from "./PreferenceFields";
export default function Preferences({ profile, token, close }) {
  const [p, setP] = useState({
      city: profile.city,
      diet: profile.diet,
      allergens: profile.allergens,
      budget: profile.budget,
    }),
    [address, setAddress] = useState(""),
    [label, setLabel] = useState("Home"),
    [coords, setCoords] = useState(centers[profile.city]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const q = useQueryClient();
  async function save(e) {
    e.preventDefault();
    if (p.city !== profile.city && address.trim().length < 5) { setError("Enter a new delivery address when changing city."); return; }
    const removed = profile.allergens.filter(a => !p.allergens.includes(a));
    if (removed.length && !window.confirm(`Remove ${removed.join(", ")} from your saved allergy restrictions? Only do this if the saved information is incorrect.`)) return;
    setBusy(true);
    setError("");
    try {
      await api("/api/auth/preferences", token, p, "PUT");
      if (address.trim())
        await api("/api/addresses", token, {
          label,
          address,
          city: p.city,
          lat: Number(coords[0]),
          lng: Number(coords[1]),
          is_default: true,
        });
      await q.invalidateQueries();
      close();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="modal-card">
      <h2>Preferences & delivery</h2>
      <p className="mb-2 text-xs text-stone-500">Saved diet and allergy restrictions apply to every order, including external AI assistants. Genie cannot change them in chat.</p>
      <form onSubmit={save}>
        <PrefFields
          value={p}
          onChange={(v) => {
            if (v.city !== p.city) setCoords(centers[v.city]);
            setP(v);
          }}
        />
        <label>
          New default address (optional)
          <input
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            placeholder="Street, building, locality"
          />
        </label>
        {address && (
          <>
            <label>
              Label
              <input value={label} onChange={(e) => setLabel(e.target.value)} />
            </label>
            <div className="two grid grid-cols-2 gap-2">
              <label>
                Latitude
                <input
                  type="number"
                  step="any"
                  required
                  value={coords[0]}
                  onChange={(e) => setCoords([e.target.value, coords[1]])}
                />
              </label>
              <label>
                Longitude
                <input
                  type="number"
                  step="any"
                  required
                  value={coords[1]}
                  onChange={(e) => setCoords([coords[0], e.target.value])}
                />
              </label>
            </div>
            <small>
              City-center coordinates are simulated defaults. Adjust for
              accurate ETA.
            </small>
          </>
        )}
        {error && <p className="error">{error}</p>}
        <button disabled={busy} className="primary wide bg-[#235c3b] text-white hover:bg-[#19482d] w-full">
          Save preferences
        </button>
      </form>
      <button className="wide w-full" onClick={close}>
        Close
      </button>
    </div>
  );
}
