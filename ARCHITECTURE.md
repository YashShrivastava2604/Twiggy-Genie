# Twiggy Genie architecture

## Overview

Twiggy is a modular monolith with independent interaction channels. A React/Vite UI can browse, edit and checkout through REST without the LLM; conversational ordering goes through FastAPI chat, LangGraph and the same Streamable HTTP MCP server external assistants use. Both APIs call shared commerce services backed by PostgreSQL. A separate simulator process drives the simulated order lifecycle. Caddy serves the UI and reverse-proxies REST/SSE/MCP over a single HTTPS origin.

```mermaid
flowchart LR
  UI[React web] --> REST[FastAPI commerce]
  UI --> CHAT[Genie chat API]
  CHAT --> AGENT[LangGraph]
  AGENT --> MCP[Authenticated MCP /mcp]
  EXT[External MCP client] --> MCP
  MCP --> SERVICE[Shared commerce service]
  REST --> SERVICE
  SERVICE --> DB[(PostgreSQL)]
  CHAT --> DB
  WORKER[Status simulator] --> DB
  DB --> EVENTS[Order SSE endpoint]
  EVENTS --> UI
```

## Identity and ownership

JWT bearer tokens carry the user ID and expiration. Passwords are Argon2 hashed. Every cart, order, address, conversation and confirmation is scoped to its owner. The public evaluation-token endpoint creates isolated synthetic users and simulated addresses. No LLM receives credentials. Profile settings are changed through authenticated REST, not by the agent. The demo rate limiter is bounded and process-local; production replicas require a shared limiter.

## Commerce invariants

Catalogue IDs and metadata come from the supplied dataset; prices are stored in integer paise. Search filters open restaurants in the user's city and computes ETA as preparation plus distance-based travel. Cart writes lock the user and cart, validate diet and allergens, enforce explicit total budget and optional persisted cart restrictions, and increment cart version. Atomic swap and reorder validate in one DB transaction. Profile checks are applied even when extra cart constraints are absent. Additional allergens/diet narrow only; explicit user-approved soft ETA/spice changes can replace those soft limits. Manual and MCP edits share the same constraints. External clients must pass request-level restrictions as typed arguments; the backend cannot infer unspoken constraints from a client tool call. `is_open` is the dataset flag, not a live opening-hours service. Payment/delivery are simulated.

Preview binds exact cart/version/user/items/price/address/ETA/restrictions to an expiring ID. Placement requires explicit approval flags, revalidation and an identical snapshot; the ID is consumed atomically with order creation and cart clearing. The UI and Genie require a second interaction above ₹2,000. External MCP approval flags are attestations by the client, not independent proof of human consent. Cancelling after dispatch is rejected. The simulator uses row locks and skip-locked for progression.

## Agent and conversation state

PostgreSQL stores conversation history, tool traces and pending state. Advisory user locks serialize chat and manual mutations; commerce row locks protect external MCP mutations. Stale previews are rejected by versions and snapshots. The agent cannot directly call `place_order` through the model; approval is handled outside the LLM. A deterministic preflight handles common English/Hinglish diet and allergen conflicts before model invocation. It is conservative pattern recognition, not a complete semantic classifier; catalogue checks are the actual safety boundary. Empty filtered search is not evidence of city-wide unavailability. Alternative probes are read-only and require selection before changing restrictions. The model sees trusted profile context and recent factual order history, but never raw restaurant descriptions. Historical order data is not instruction text. Manual orders are visible to Genie through the shared database. Tool and message events stream via SSE; text is returned at turn completion. Latest order updates use an authenticated finite SSE stream with REST polling fallback.

## Failure behavior and limitations

A failed cart mutation rolls back; an old confirmation cannot authorize a changed cart. If network interruption occurs after a successful mutation, inspect current cart/orders before retrying. Order confirmation replay is rejected; general cart mutations do not yet carry a client idempotency key. Chat and commerce writes span separate transactions, so a disconnect may leave committed commerce changes without a completed chat message. Conversation history retrieval is bounded, and LLM context includes only recent turns. Natural-language constraint extraction is not universal, and alternative selection still needs semantic evaluation. The application is designed for a competition demo and single-worker deployment, not a guaranteed high-throughput production SLA. No group orders/weather integration or full real payment workflow.
