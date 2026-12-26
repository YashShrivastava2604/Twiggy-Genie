import { useState, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { streamChat } from "../../api";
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
  const thread = threads.find((t) => t.key === active);
  function fresh() {
    if (lock.current) return;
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
    if (!text || lock.current) return;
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
          }
          if (event === "message")
            update((m) => ({
              ...m,
              content: data.content,
              pending:
                data.pending_kind ??
                (data.awaiting_confirmation ? "confirmation" : null),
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
    }
  }

  return {
    threads,
    active,
    setActive,
    thread,
    input,
    setInput,
    busy,
    notice,
    setNotice,
    fresh,
    send,
    invalidateApproval: () =>
      patch(active, (t) => ({
        ...t,
        messages: t.messages.map((m) => ({ ...m, pending: null })),
      })),
  };
}
