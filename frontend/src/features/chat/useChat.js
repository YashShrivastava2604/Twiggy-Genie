import { useState, useRef, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, streamChat } from "../../api";
export function useChat(token) {
 const q = useQueryClient();
  const [threads, setThreads] = useState([
      {
        key: crypto.randomUUID(),
        cid: null,
        title: "New conversation",
        messages: [],
      },
    ]),
    [active, setActive] = useState(threads[0].key),
    [input, setInput] = useState(""),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState("");
  const lock = useRef(false);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let alive = true;
    api('/api/chat/conversations', token).then(rows => {
      if (!alive || !rows.length) return;
      setThreads(rows); setActive(rows[0].key);
    }).catch(e => { if (alive) setNotice('Could not load history: ' + e.message); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [token]);
  async function removeThread(t) {
    if (lock.current || !window.confirm('Delete this conversation? Your cart and orders will not be deleted.')) return;
    lock.current = true; setBusy(true);
    try {
      if (t.cid) await api('/api/chat/conversations/' + t.cid, token, undefined, 'DELETE');
      const remaining = threads.filter(x => x.key !== t.key);
      if (!remaining.length) remaining.push({key: crypto.randomUUID(), cid:null, title:'New conversation', messages:[]});
      setThreads(remaining);
      if (active === t.key) setActive(remaining[0].key);
    } catch(e) { setNotice(e.message); } finally { lock.current=false; setBusy(false); }
  }
  async function renameThread(t) {
    if (lock.current) return;
    const title = window.prompt('Conversation name', t.title)?.trim().slice(0,120);
    if (!title) return;
    lock.current=true; setBusy(true);
    try {
      if(t.cid) await api('/api/chat/conversations/' + t.cid, token, {title}, 'PATCH');
      patch(t.key, x => ({...x,title}));
    } catch(e) {setNotice(e.message);} finally {lock.current=false;setBusy(false);}
  }
  const thread = threads.find((t) => t.key === active);
  function invalidateApproval() {
    setThreads(ts => ts.map(t => ({ ...t, messages: t.messages.map(m => ({ ...m, pending: null })) })));
  }
  async function dismissApproval() {
    if (lock.current || !thread?.cid) return;
    lock.current = true;
    setBusy(true);
    try {
      await api(`/api/chat/conversations/${thread.cid}/dismiss`, token, undefined, "POST");
      patch(active, t => ({ ...t, messages: t.messages.map(m => ({ ...m, pending: null })) }));
      setNotice("Order not placed. Your cart is unchanged.");
    } catch (err) { setNotice(err.message); }
    finally { lock.current = false; setBusy(false); }
  }
  function fresh() {
    if (lock.current || loading) return;
    const key = crypto.randomUUID();
    setThreads((t) => [
      { key, cid: null, title: "New conversation", messages: [] },
      ...t,
    ]);
    setActive(key);
    setInput("");

  }
  function patch(key, fn) {
    setThreads((ts) => ts.map((t) => (t.key === key ? fn(t) : t)));
  }
  async function send(text) {
    text = text.trim();
    if (!text || lock.current || loading) return;
    lock.current = true;
    setBusy(true);
    setInput("");
    setNotice("");
    const key = active,
      id = crypto.randomUUID();
    patch(key, (t) => ({
      ...t,
      title: t.messages.length ? t.title : text.slice(0, 42),
      messages: [
        ...t.messages,
        { role: "user", content: text },
        { id, role: "assistant", content: "", traces: [], pending: null },
      ],
    }));
    const update = (fn) =>
      patch(key, (t) => ({
        ...t,
        messages: t.messages.map((m) => (m.id === id ? fn(m) : m)),
      }));
    try {
      await streamChat(
        token,
        {
          message: text,
          ...(thread.cid ? { conversation_id: thread.cid } : {}),
        },
        (event, data) => {
          if (event === "conversation")
            patch(key, (t) => ({ ...t, cid: data.conversation_id }));
          if (event === "tool_start")
            update((m) => ({
              ...m,
              traces: [...m.traces, { name: data.name, args: data.arguments }],
            }));
          if (event === "tool_end") {
            update((m) => {
              const traces = [...m.traces];
              const i = traces.findIndex(
                (x) => x.name === data.name && x.result === undefined,
              );
              if (i >= 0)
                traces[i] = {
                  ...traces[i],
                  result: data.result,
                  error: data.error,
                };
              return { ...m, traces };
            });
            q.invalidateQueries({ queryKey: ["cart", token] });
            q.invalidateQueries({ queryKey: ["order", token] });
            q.invalidateQueries({ queryKey: ["orders", token] });
          }
          if (event === "message")
            update((m) => ({
              ...m,
              content: data.content,
              pending:
                data.pending_kind ?? (data.awaiting_confirmation ? "confirmation" : null),
              pending_cart_id: data.pending_cart_id,
              pending_cart_version: data.pending_cart_version,
              pending_expires_at: data.pending_expires_at,
            }));
          if (event === "error")
            update((m) => ({ ...m, content: data.message, error: true }));
        },
      );
    } catch (e) {
      update((m) => ({ ...m, content: e.message, error: true }));
    } finally {
      lock.current = false;
      setBusy(false);
      q.invalidateQueries({ queryKey: ["cart", token] });
      q.invalidateQueries({ queryKey: ["order", token] });
            q.invalidateQueries({ queryKey: ["orders", token] });
    }
  }

return {removeThread, renameThread, loading, threads, active, setActive, thread, input, setInput, busy: busy || loading, notice, setNotice, fresh, send, invalidateApproval, dismissApproval};
}
