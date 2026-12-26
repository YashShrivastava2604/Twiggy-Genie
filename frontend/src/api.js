export const base = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
export async function api(
  path,
  token,
  body,
  method = body === undefined ? "GET" : "POST",
) {
  const r = await fetch(base + path, {
    method,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    const e = new Error(
      typeof data?.detail === "string"
        ? data.detail
        : JSON.stringify(data?.detail || `HTTP ${r.status}`),
    );
    e.status = r.status;
    throw e;
  }
  return data;
}
export async function streamChat(token, body, onEvent, signal) {
  const r = await fetch(base + "/api/chat", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
    signal,
  });
  if (!r.ok)
    throw new Error(
      (await r.json().catch(() => ({}))).detail || `HTTP ${r.status}`,
    );
  if (!r.body) throw new Error("Streaming unavailable");
  const reader = r.body.getReader(),
    decoder = new TextDecoder();
  let buffer = "",
    doneEvent = false;
  function parse(frame) {
    let event = "message",
      data = [];
    for (const line of frame.split(/\r?\n/)) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
    }
    if (data.length) {
      onEvent(event, JSON.parse(data.join("\n")));
      if (event === "done") doneEvent = true;
    }
  }
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let match;
      while ((match = /\r?\n\r?\n/.exec(buffer))) {
        parse(buffer.slice(0, match.index));
        buffer = buffer.slice(match.index + match[0].length);
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) parse(buffer);
    if (!doneEvent)
      throw new Error(
        "Stream interrupted. Check cart and orders before retrying.",
      );
  } finally {
    reader.releaseLock();
  }
}
