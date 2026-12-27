import MessageActions from "./MessageActions";
import MessageText from "./MessageText";
import { Sparkles, ArrowRight, LoaderCircle } from "lucide-react";
import { prompts } from "../../lib/constants";
import Trace from "./ToolTrace";
export default function MessageList({thread,busy,send,bottom}) { return (
        <div className="messages flex-1 overflow-auto px-[clamp(15px,4vw,52px)] py-6">
          {!thread.messages.length && (
            <div className="welcome">
              <div className="hero-icon">
                <Sparkles size={34} />
              </div>
              <div className="caption">FOOD, YOUR WAY</div>
              <h1>
                What are you
                <br />
                craving today?
              </h1>
              <p>
                Tell me what you feel like eating. I'll find the right food,
                respect your preferences and handle the ordering.
              </p>
              <div className="suggestions mt-6 grid grid-cols-2 gap-2.5 max-[800px]:grid-cols-1 max-[600px]:grid-cols-2">
                {prompts.map((p) => (
                  <button key={p} onClick={() => send(p)} disabled={busy}>
                    {p}
                    <ArrowRight size={16} />
                  </button>
                ))}
              </div>
            </div>
          )}
          {thread.messages.map((m, i) => (
            <div key={m.id || i} className={"message " + m.role}>
              {m.role === "assistant" && (
                <div className="assistant-icon grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#e5efe3] text-[#235c3b]">
                  <Sparkles size={17} />
                </div>
              )}
              <div className="message-body">
                {m.role === "assistant" && <div className="speaker mb-2 text-xs font-bold">Genie</div>}
                {m.traces?.map((t, j) => (
                  <Trace key={j} trace={t} />
                ))}
                {m.content ? (
                  <div className={m.error ? "error bubble" : "bubble"}>
                    {m.role === "assistant" && !m.error ? <MessageText content={m.content} /> : m.content}
                    {m.role === "assistant" && !m.error && <MessageActions content={m.content} />}
                  </div>
                ) : (
                  <div className="thinking flex items-center gap-2 text-stone-500">
                    <LoaderCircle size={16} className="spin animate-spin" /> Working on your
                    request…
                  </div>
                )}
              </div>
            </div>
          ))}
          <div ref={bottom} />
        </div>
); }
