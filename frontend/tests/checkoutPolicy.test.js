import test from "node:test";
import assert from "node:assert/strict";
import { approvalAction } from "../src/features/commerce/checkoutPolicy.js";
const cart = { cart_id: "cart-1", version: 3 };
const now = Date.parse("2026-12-27T10:00:00Z");
const preview = { ...cart, expires_at: "2026-12-27T10:05:00Z", requires_extra_confirmation: false };
test("normal review can be approved", () => assert.equal(approvalAction(preview, cart, false, now), "place"));
test("expensive review requires two clicks", () => {
  const expensive = { ...preview, requires_extra_confirmation: true };
  assert.equal(approvalAction(expensive, cart, false, now), "ask_again");
  assert.equal(approvalAction(expensive, cart, true, now), "place");
});
test("old version rejected even after extra approval", () => assert.equal(approvalAction(preview, {...cart, version: 4}, true, now), "refresh"));
test("different cart rejected", () => assert.equal(approvalAction(preview, {...cart, cart_id: "other"}, true, now), "refresh"));
test("expired review rejected", () => assert.equal(approvalAction(preview, cart, true, Date.parse(preview.expires_at)), "refresh"));
