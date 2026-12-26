import { cities, diets, allergens } from "../../lib/constants";
export default function PrefFields({ value, onChange }) {
  const change = (k, v) => onChange({ ...value, [k]: v });
  return (
    <>
      <label>
        City
        <select
          value={value.city}
          onChange={(e) => change("city", e.target.value)}
        >
          {cities.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </label>
      <label>
        Diet
        <select
          value={value.diet}
          onChange={(e) => change("diet", e.target.value)}
        >
          {diets.map((d) => (
            <option key={d}>{d}</option>
          ))}
        </select>
      </label>
      <label>
        Default budget (₹)
        <input
          type="number"
          min="1"
          max="1000000"
          required
          value={value.budget}
          onChange={(e) => change("budget", Number(e.target.value))}
        />
      </label>
      <label>Allergens to exclude</label>
      <div className="chips flex flex-wrap gap-1.5">
        {allergens.map((a) => (
          <button
            type="button"
            key={a}
            className={value.allergens.includes(a) ? "chip selected" : "chip"}
            onClick={() =>
              change(
                "allergens",
                value.allergens.includes(a)
                  ? value.allergens.filter((x) => x !== a)
                  : [...value.allergens, a],
              )
            }
          >
            {a.replace("_", " ")}
          </button>
        ))}
      </div>
    </>
  );
}
