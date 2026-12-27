import { Mic, MicOff } from "lucide-react";
import { useVoice } from "./useVoice";

export default function VoiceInput({ onTranscript, busy }) {
  const voice = useVoice(onTranscript);
  if (!voice.supported) return null;
  return <div className="flex flex-wrap items-center gap-2 text-xs text-stone-500">
    <button type="button" aria-label={voice.listening ? "Stop recording" : "Dictate message"} aria-pressed={voice.listening} disabled={busy} onClick={voice.toggle} className="!p-2 text-[#235c3b]">
      {voice.listening ? <MicOff size={17} /> : <Mic size={17} />} {voice.listening ? "Listening…" : "Voice input"}
    </button>
    <select aria-label="Speech language" className="!w-auto !p-1 text-xs" value={voice.language} onChange={e => voice.setLanguage(e.target.value)} disabled={busy || voice.listening}>
      <option value="en-IN">English (India)</option><option value="hi-IN">Hindi</option>
    </select>
    {voice.error && <span role="alert" className="text-red-700">{voice.error}</span>}
  </div>;
}
