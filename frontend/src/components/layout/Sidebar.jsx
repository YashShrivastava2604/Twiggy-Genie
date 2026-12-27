import { useState } from "react";
import { Sparkles, Plus, MessageSquare, FlaskConical, Settings, LogOut, Trash2, Pencil } from "lucide-react";
export default function Sidebar({side, busy, fresh, threads, active, setActive, setSide, setModal, profile, signOut, removeThread, renameThread}) {
const [search,setSearch] = useState("");
const filtered = threads.filter(t => t.title.toLowerCase().includes(search.trim().toLowerCase()));

return (
      <aside className={"sidebar " + (side ? "open" : "")}>
        <div className="brand">
          <Sparkles /> Twiggy<span>Genie</span>
        </div>
        <div className="caption">YOUR AI FOOD COMPANION</div>
        <button className="primary wide bg-[#235c3b] text-white hover:bg-[#19482d] w-full" disabled={busy} onClick={fresh}>
          <Plus size={18} /> New chat
        </button>
        <div className="caption history-label">CONVERSATIONS</div>
        <input type="search" aria-label="Search conversations" placeholder="Search chats" value={search} onChange={e=>setSearch(e.target.value)} className="mb-2 !py-2 text-sm" />
        <div className="history flex-1 overflow-auto">
          {!filtered.length && <p className="p-2 text-xs text-stone-500">No matching conversations.</p>}
          {filtered.map((t) => (
            <div key={t.key} className="group flex items-center gap-0.5">
            <button
              disabled={busy}
              className={`min-w-0 flex-1 ${active === t.key ? "active" : ""}`}
              onClick={() => {
                setActive(t.key);
                setSide(false);
              }}
            >
              <MessageSquare size={16} />
              <span>{t.title}</span>
            </button>
            <button type="button" style={{width:'auto'}} className="!p-1.5 text-stone-500 hover:text-green-800" aria-label={`Rename ${t.title}`} title="Rename" disabled={busy} onClick={()=>renameThread(t)}><Pencil size={14}/></button>
            <button type="button" style={{width:'auto'}} className="!p-1.5 text-stone-500 hover:text-red-700" aria-label={`Delete ${t.title}`} title="Delete" disabled={busy} onClick={()=>removeThread(t)}><Trash2 size={14}/></button>
            </div>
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
