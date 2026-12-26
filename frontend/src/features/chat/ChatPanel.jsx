import { useEffect, useRef } from "react";
import { Menu, MapPin } from "lucide-react";
import MessageList from "./MessageList";
import Composer from "./Composer";
export default function ChatPanel({
  chat,
  profile,
  side,
  setSide,
  setModal,
  address,
  addresses,
}) {
  const { thread, input, setInput, busy, notice, send } = chat;
  const bottom = useRef(null);
  const last = thread.messages.at(-1);
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [thread.messages]);

  return (
    <main className="chat-panel flex min-h-0 min-w-0 flex-col max-[600px]:h-[85dvh]">
      <header>
        <button
          className="mobile"
          onClick={() => setSide(!side)}
          aria-label="Menu"
        >
          <Menu />
        </button>
        <div>
          <b>Genie assistant</b>
          <small>
            <span className="dot" /> MCP connected via backend
          </small>
        </div>
        <button
          disabled={busy}
          onClick={() => setModal("prefs")}
          className="location"
        >
          <MapPin size={17} />
          {profile.city}
        </button>
      </header>
      <MessageList {...{ thread, busy, send, bottom }} />
      <Composer
        {...{
          address,
          addresses,
          busy,
          setModal,
          notice,
          last,
          send,
          input,
          setInput,
        }}
      />
    </main>
  );
}
