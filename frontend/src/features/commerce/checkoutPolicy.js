// Browser-side UX policy only; the service rechecks identity, snapshot and expiry.
export function previewIsCurrent(preview, cart, now = Date.now()) {
  return Boolean(preview && cart && preview.cart_id === cart.cart_id &&
    preview.version === cart.version && Date.parse(preview.expires_at) > now);
}

export function approvalAction(preview, cart, extraApproved, now = Date.now()) {
  if (!previewIsCurrent(preview, cart, now)) return "refresh";
  if (preview.requires_extra_confirmation && !extraApproved) return "ask_again";
  return "place";
}
