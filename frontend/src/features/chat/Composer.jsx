import VoiceInput from "./VoiceInput";
import { CheckCircle2, LoaderCircle, Send } from "lucide-react";
export default function Composer({address,addresses,busy,setModal,notice,last,send,input,setInput,reviewOrder,dismissApproval}) { return (
        <div className="composer bg-[#f7f6f2] px-[clamp(15px,4vw,52px)] pb-4 pt-3">
          {!address && addresses.isSuccess && (
            <div className="warning">
              Add a default delivery address before ordering.{" "}
              <button disabled={busy} onClick={() => setModal("prefs")}>
                Add address
              </button>
            </div>
          )}
          {notice && <p className="error">{notice}</p>}
          {last?.pending === "confirmation" && !busy && (
            <div className="approval">
              <CheckCircle2 size={19} />
              <span>Review the preview before confirming.</span>
              <button className="primary bg-[#235c3b] text-white hover:bg-[#19482d]" onClick={reviewOrder}>
                Review & confirm
              </button>
              <button onClick={dismissApproval}>
                Not now
              </button>
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
          >
            <textarea
              aria-label="Message Genie"
              placeholder="Ask Genie anything about food…"
              maxLength={4000}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  send(input);
                }
              }}
            />
            <button
              className="primary send bg-[#235c3b] text-white hover:bg-[#19482d]"
              aria-label="Send message"
              disabled={busy || !input.trim()}
            >
              {busy ? <LoaderCircle className="spin animate-spin" /> : <Send size={20} />}
            </button>
          </form>
          <VoiceInput busy={busy} onTranscript={text => setInput(previous => previous ? `${previous} ${text}` : text)} />
          <small>
            Genie never places an order without your confirmation. · Simulated
            delivery
          </small>
        </div>
); }
