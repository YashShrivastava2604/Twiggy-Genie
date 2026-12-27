import { useEffect, useRef, useState } from "react";

// Browser speech support varies. Never auto-send a recognised transcript.
export function useVoice(onTranscript) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const ref = useRef(null);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("en-IN");
  useEffect(() => () => ref.current?.abort(), []);
  function toggle() {
    if (listening) { ref.current?.stop(); return; }
    if (!Recognition) return;
    setError("");
    const recognition = new Recognition();
    ref.current = recognition;
    recognition.lang = language;
    recognition.interimResults = false;
    recognition.onstart = () => setListening(true);
    recognition.onend = () => setListening(false);
    recognition.onerror = (event) => { setListening(false); setError(`Microphone: ${event.error}. You can still type.`); };
    recognition.onresult = (event) => {
      const text = Array.from(event.results).filter(r => r.isFinal).map(r => r[0].transcript).join(" ");
      if (text) onTranscript(text);
    };
    try { recognition.start(); } catch { setError("Could not start microphone."); }
  }
  return { supported: Boolean(Recognition), listening, error, toggle, language, setLanguage };
}
