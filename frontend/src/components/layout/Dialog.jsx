import { useEffect, useRef } from "react";
import { X } from "lucide-react";

export default function Dialog({ title, children, onClose, busy = false, wide = false }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => { if (dialog.open) dialog.close(); };
  }, []);
  return (
    <dialog ref={ref} aria-label={title}
      onCancel={(event) => { event.preventDefault(); if (!busy) onClose(); }}
      className={`m-auto max-h-[90dvh] w-[calc(100%_-_2rem)] ${wide ? "max-w-3xl" : "max-w-lg"} overflow-auto rounded-2xl border border-stone-200 bg-white p-0 shadow-2xl backdrop:bg-black/50`}>
      <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-stone-200 bg-white px-5 py-4">
        <h2>{title}</h2>
        <button type="button" aria-label="Close dialog" disabled={busy} onClick={onClose}><X size={20} /></button>
      </div>
      <div className="grid gap-4 p-5">{children}</div>
    </dialog>
  );
}
