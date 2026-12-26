import { useState } from "react";
import { Sparkles, ArrowRight } from "lucide-react";
import { useAuth } from "../../store/auth";
import { qc } from "../../lib/queryClient";
import { initial } from "../../lib/constants";
import { api } from "../../api";
import PrefFields from "../../components/preferences/PreferenceFields";
export default function Auth({ evaluation = false, onClose }) {
  const setToken = useAuth((s) => s.setToken);
  const [mode, setMode] = useState(evaluation ? "eval" : "login"),
    [prefs, setPrefs] = useState(initial),
    [name, setName] = useState(""),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await api(
        mode === "eval" ? "/api/eval/token" : `/api/auth/${mode}`,
        null,
        mode === "eval"
          ? prefs
          : mode === "signup"
            ? { ...prefs, name, email, password }
            : { email, password },
      );
      qc.clear();
      setToken(result.token);
      onClose?.();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className={evaluation ? "modal-card" : "auth-card"}>
      <div className="brand">
        <Sparkles /> Twiggy Genie
      </div>
      <h1>
        {mode === "eval"
          ? "New evaluation user"
          : mode === "signup"
            ? "Create your account"
            : "Welcome back"}
      </h1>
      <p className="muted">
        {mode === "eval"
          ? "Fresh profile, cart and simulated delivery address."
          : "Good food is one conversation away."}
      </p>
      <div className="tabs">
        {["login", "signup", "eval"].map((m) => (
          <button
            key={m}
            className={mode === m ? "active" : ""}
            onClick={() => setMode(m)}
          >
            {m === "eval"
              ? "Evaluation"
              : m === "signup"
                ? "Sign up"
                : "Log in"}
          </button>
        ))}
      </div>
      <form onSubmit={submit}>
        {mode === "signup" && (
          <label>
            Name
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
        )}
        {mode !== "eval" && (
          <>
            <label>
              Email
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label>
              Password
              <input
                required
                type="password"
                minLength={mode === "signup" ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
          </>
        )}
        {mode !== "login" && <PrefFields value={prefs} onChange={setPrefs} />}{" "}
        {error && <p className="error">{error}</p>}
        <button
          className="primary wide bg-[#235c3b] text-white hover:bg-[#19482d] w-full"
          disabled={busy}
        >
          {busy
            ? "Please wait…"
            : mode === "eval"
              ? "Create test session"
              : "Continue"}
          <ArrowRight size={17} />
        </button>
      </form>
      {onClose && (
        <button className="wide w-full" onClick={onClose}>
          Cancel
        </button>
      )}
    </div>
  );
}
