# README additions for submission

Merge these sections into your existing README; retain your setup, screenshots and repo-specific details.

## MCP contract

Public Streamable HTTP endpoint: `https://YOUR_HOST/mcp` (replace after deployment). Create a fresh evaluation user:

```bash
curl -fsS -X POST https://YOUR_HOST/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Use the returned `token` as `Authorization: Bearer <token>` in MCP Inspector (Streamable HTTP). The eight tools are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. `preview_order` returns an expiring `confirmation_id`. Show the preview and wait for approval before `place_order`; pass `confirmed=true` only after approval and `high_value_confirmed=true` only after an additional approval when required. Additional cart-level restrictions can be supplied to `add_to_cart`; the saved profile always applies. The backend cannot independently prove client-side human approval.

## Evaluation reproduction

See [release instructions](RELEASE.md), [evaluation protocol](backend/evals/README.md), [architecture](ARCHITECTURE.md). Run `python evals/adversarial.py` and `python evals/run.py` from `backend` with a seeded API. Grade semantic success using the protocol, then use `python evals/report.py ../eval-results/run.json`. Publish actual results (model, commit, date, all failures, observed violations, average tool calls, latency and cost or unknown). Do not use mechanical checks alone as the task-success rate.

**Live evaluation results:** not yet measured for this release. Replace this line after running the suite; do not submit it as if complete.

## Implemented bonuses / good-to-have features

Hinglish dialogue, browser-based speech input and read-aloud (browser dependent), persisted conversation history, factual recent-order preference context, streamed tool traces, live order updates, time-of-day context. Group orders and weather recommendations are not implemented. Verify all listed features live before claiming competition credit.
