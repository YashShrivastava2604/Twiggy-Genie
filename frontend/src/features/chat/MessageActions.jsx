import { useEffect, useState } from "react";
import { Copy, Volume2, VolumeX, Check } from "lucide-react";

export default function MessageActions({ content }) {
  const [copied, setCopied] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => () => { if (speaking) window.speechSynthesis?.cancel(); }, [speaking]);
  async function copy() {
    try { await navigator.clipboard.writeText(content); setCopied(true); setError(""); }
    catch { setError("Copy unavailable; select the message text instead."); }
  }
  function speak() {
    if (speaking) { window.speechSynthesis.cancel(); setSpeaking(false); return; }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(content);
    utterance.lang = /[\u0900-\u097f]/.test(content) ? "hi-IN" : "en-IN";
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  }
  return <div className="mt-1 flex flex-wrap items-center gap-1 text-stone-500">
    {navigator.clipboard && <button type="button" title="Copy message" aria-label="Copy message" className="!p-1.5" onClick={copy}>{copied ? <Check size={15}/> : <Copy size={15}/>}</button>}
    {window.speechSynthesis && <button type="button" title={speaking ? "Stop reading" : "Read aloud"} aria-label={speaking ? "Stop reading" : "Read aloud"} className="!p-1.5" onClick={speak}>{speaking ? <VolumeX size={16}/> : <Volume2 size={16}/>}</button>}
    {error && <span role="alert" className="text-xs">{error}</span>}
  </div>;
}
