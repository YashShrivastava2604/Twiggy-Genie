# Twiggy Genie frontend

React 18, Vite, Tailwind CSS 3, Zustand and TanStack Query.

Run `npm install` and `npm run dev` with FastAPI listening on port 8000. Run `npm run build` to verify the production bundle.

- `main.jsx`: application bootstrap and query provider.
- `App.jsx`: authenticated session boundary.
- `pages/Workspace.jsx`: composition and modal state.
- `features/chat`: SSE orchestration, messages, composer and tool traces.
- `features/commerce`: cart and order queries and UI.
- `features/auth`: authentication and evaluation sessions.
- `components`: shared layout and preference forms.
- `store`: authentication state; `lib`: constants, formatting and query configuration.
- `api.js`: HTTP and SSE transport.

Tailwind utilities handle layout, spacing and responsive behavior; the component layer retains semantic styles for existing visual details. The backend should emit `pending_kind` to distinguish alternatives from order confirmation. Conversation history remains in memory. No backend changes are included.
