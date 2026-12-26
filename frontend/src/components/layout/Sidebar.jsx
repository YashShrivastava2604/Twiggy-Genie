import {
  Sparkles,
  Plus,
  MessageSquare,
  FlaskConical,
  Settings,
  LogOut,
} from "lucide-react";
export default function Sidebar({
  side,
  busy,
  fresh,
  threads,
  active,
  setActive,
  setSide,
  setModal,
  profile,
  signOut,
}) {
  return (
    <aside className={"sidebar " + (side ? "open" : "")}>
      <div className="brand">
        <Sparkles /> Twiggy<span>Genie</span>
      </div>
      <div className="caption">YOUR AI FOOD COMPANION</div>
      <button
        className="primary wide bg-[#235c3b] text-white hover:bg-[#19482d] w-full"
        disabled={busy}
        onClick={fresh}
      >
        <Plus size={18} /> New chat
      </button>
      <div className="caption history-label">CONVERSATIONS</div>
      <div className="history flex-1 overflow-auto">
        {threads.map((t) => (
          <button
            key={t.key}
            disabled={busy}
            className={active === t.key ? "active" : ""}
            onClick={() => {
              setActive(t.key);
              setSide(false);
            }}
          >
            <MessageSquare size={16} />
            <span>{t.title}</span>
          </button>
        ))}
      </div>
      <div className="sidebar-bottom grid gap-1">
        <button disabled={busy} onClick={() => setModal("eval")}>
          <FlaskConical size={18} /> New evaluation user
        </button>
        <button disabled={busy} onClick={() => setModal("prefs")}>
          <Settings size={18} /> Preferences
        </button>
        <button
          disabled={busy}
          onClick={() => {
            signOut();
          }}
        >
          <LogOut size={18} /> Sign out
        </button>
        <div className="profile">
          <div className="avatar">{profile.name[0]}</div>
          <div>
            <b>{profile.name}</b>
            <small>
              {profile.diet} · {profile.city}
            </small>
          </div>
        </div>
      </div>
    </aside>
  );
}
