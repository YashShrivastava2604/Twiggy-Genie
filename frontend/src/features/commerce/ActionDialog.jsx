import Dialog from "../../components/layout/Dialog";
export default function ActionDialog({ title, description, actionLabel, manual, onClose, onConfirm }) {
  return <Dialog title={title} onClose={onClose} busy={manual.busy}>
    <p>{description}</p>
    {manual.error && <p className="error" role="alert">{manual.error}</p>}
    <div className="flex justify-end gap-2">
      <button disabled={manual.busy} onClick={onClose}>Go back</button>
      <button disabled={manual.busy} className="rounded-lg bg-red-700 text-white" onClick={onConfirm}>{manual.busy ? "Processing…" : actionLabel}</button>
    </div>
  </Dialog>;
}
