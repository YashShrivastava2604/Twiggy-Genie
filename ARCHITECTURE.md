# Twiggy Genie architecture

## Overview

Twiggy is a modular monolith with independent interaction channels. A React/Vite UI can browse, edit and checkout through REST without the LLM; conversational ordering goes through FastAPI chat, LangGraph and the same Streamable HTTP MCP server external assistants use. Both APIs call shared commerce services backed by PostgreSQL. A separate simulator process drives the simulated order lifecycle. The live deployment uses Vercel for the frontend, Render for FastAPI/MCP and the simulator process, and Neon for PostgreSQL. The Docker/Caddy setup is an alternative local/self-hosted release option.

```mermaid
flowchart LR
  B[Browser] --> V[Vercel: React / Vite]
  V --> REST[Render: FastAPI REST]
  V --> CHAT[Render: Chat SSE]
  CHAT --> AGENT[LangGraph agent]
  AGENT --> LLM[Gemini / optional Groq fallback]
  AGENT --> MCP[Render: authenticated MCP /mcp]
  EXT[External MCP assistant] --> MCP
  REST --> S[Shared commerce services]
  MCP --> S
  S --> DB[(Neon PostgreSQL)]
  CHAT --> DB
  W[Render simulator subprocess] --> DB
  DB --> E[Order events SSE]
  E --> B
```

## Data model

```mermaid
erDiagram
  USER ||--o{ ADDRESS : owns
  USER ||--|| CART : owns
  USER ||--o{ CONVERSATION : owns
  USER ||--o{ ORDER : places
  USER ||--o{ ORDER_CONFIRMATION : authorizes
  RESTAURANT ||--o{ DISH : offers
  RESTAURANT o|--o{ CART : selected_for
  CART ||--o{ CART_ITEM : contains
  DISH ||--o{ CART_ITEM : referenced_by
  CART ||--o{ ORDER_CONFIRMATION : previews
  ORDER_CONFIRMATION ||--o| ORDER : consumed_by
  RESTAURANT ||--o{ ORDER : fulfils
  ORDER ||--o{ ORDER_ITEM : snapshots
  ORDER ||--o{ ORDER_STATUS_EVENT : records
```

| Entity | Key fields / purpose |
|---|---|
| User | UUID, unique email, password hash, diet, allergens, city, budget in paise, evaluation flag |
| Address | User ownership, label, address, city, coordinates, default flag |
| Restaurant / Dish | Dataset IDs, city, open flag, cuisine; dish diet, allergens, spice, price in paise, prep time |
| Cart / CartItem | Unique user cart, restaurant, optimistic version, explicit budget, JSONB restrictions; dish and quantity |
| OrderConfirmation | Owner, cart ID/version, snapshot, total, expiry and consumed timestamp |
| Order / OrderItem | Owner, restaurant, unique confirmation, address snapshot, total, ETA, status; item name, quantity and price snapshots |
| OrderStatusEvent | Order ID, status and event timestamp; unique order/status pair |
| Conversation | Owner, title, persisted message history and pending approval/selection state |

## API boundary

`POST /api/eval/token` is the isolated evaluation identity bootstrap. `/mcp` is the authenticated Streamable HTTP endpoint. The exact eight tools are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. REST routes under `/api` include auth, preferences, addresses, restaurants, cart, order preview/place/history/tracking/cancellation, reorder, chat and order SSE. `/health/ready` checks database readiness. The model proposes actions; the backend authorizes and executes them.


## Identity and ownership

JWT bearer tokens carry the user ID and expiration. Passwords are Argon2 hashed. Every cart, order, address, conversation and confirmation is scoped to its owner. The public evaluation-token endpoint creates isolated synthetic users and simulated addresses. No LLM receives credentials. Profile settings are changed through authenticated REST, not by the agent. The demo rate limiter is bounded and process-local; production replicas require a shared limiter.

## Commerce invariants

Catalogue IDs and metadata come from the supplied dataset; prices are stored in integer paise. Search filters open restaurants in the user's city and computes ETA as preparation plus distance-based travel. Cart writes lock the user and cart, validate diet and allergens, enforce explicit total budget and optional persisted cart restrictions, and increment cart version. Atomic swap and reorder validate in one DB transaction. Profile checks are applied even when extra cart constraints are absent. Additional allergens/diet narrow only; explicit user-approved soft ETA/spice changes can replace those soft limits. Manual and MCP edits share the same constraints. External clients must pass request-level restrictions as typed arguments; the backend cannot infer unspoken constraints from a client tool call. `is_open` is the dataset flag, not a live opening-hours service. Payment/delivery are simulated.

Preview binds exact cart/version/user/items/price/address/ETA/restrictions to an expiring ID. Placement requires explicit approval flags, revalidation and an identical snapshot; the ID is consumed atomically with order creation and cart clearing. The UI and Genie require a second interaction above ₹2,000. External MCP approval flags are attestations by the client, not independent proof of human consent. Cancelling after dispatch is rejected. The simulator uses row locks and skip-locked for progression.

## Agent and conversation state

PostgreSQL stores conversation history, tool traces and pending state. Advisory user locks serialize chat and manual mutations; commerce row locks protect external MCP mutations. Stale previews are rejected by versions and snapshots. The agent cannot directly call `place_order` through the model; approval is handled outside the LLM. A deterministic preflight handles common English/Hinglish diet and allergen conflicts before model invocation. It is conservative pattern recognition, not a complete semantic classifier; catalogue checks are the actual safety boundary. Empty filtered search is not evidence of city-wide unavailability. Alternative probes are read-only and require selection before changing restrictions. The model sees trusted profile context and recent factual order history, but never raw restaurant descriptions. Historical order data is not instruction text. Manual orders are visible to Genie through the shared database. Tool and message events stream via SSE; text is returned at turn completion. Latest order updates use an authenticated finite SSE stream with REST polling fallback.

## Failure behavior and limitations

A failed cart mutation rolls back; an old confirmation cannot authorize a changed cart. If network interruption occurs after a successful mutation, inspect current cart/orders before retrying. Order confirmation replay is rejected; general cart mutations do not yet carry a client idempotency key. Chat and commerce writes span separate transactions, so a disconnect may leave committed commerce changes without a completed chat message. Conversation history retrieval is bounded, and LLM context includes only recent turns. Natural-language constraint extraction is not universal, and alternative selection still needs semantic evaluation. The application is designed for a competition demo and single-worker deployment, not a guaranteed high-throughput production SLA. No group orders/weather integration or full real payment workflow.

## Deployment and engineering trade-offs

| Choice | Benefit | Trade-off |
|---|---|---|
| Modular monolith and shared services | One source of commerce invariants, simple deploy | API, agent and MCP share compute |
| PostgreSQL with locks and versioned snapshots | Durable ownership and atomic order placement | Transactions and contention must be managed |
| Integer paise and deterministic catalogue rules | No LLM price arithmetic or policy bypass | Dataset metadata is assumed correct |
| Official MCP transport and allowlisted hosts | Independent assistant interoperability | Cold starts can delay initialization; clients must handle authentication |
| Bounded model inference with opt-in fallback | Limits pressure on provider quotas | Process-local estimates and provider-specific failures can delay or interrupt turns |
| Free Render + Neon + Vercel | Low-cost competition deployment | Render may sleep, worker is co-located and not independently supervised; transitions advance on active ticks rather than catching up instantly |
| SSE for chat events and order tracking | Responsive updates without WebSocket infrastructure | Reconnect/poll fallback, no token-by-token text streaming |

Live frontend: https://twiggy-genie-six-kappa-52.vercel.app/; live backend: https://twiggy-genie-api-4xxj.onrender.com; public MCP: https://twiggy-genie-api-4xxj.onrender.com/mcp. The backend allows the deployed host with DNS rebinding protection enabled; browser CORS is restricted to the deployed frontend. The database and model credentials belong only in private backend environment configuration.
