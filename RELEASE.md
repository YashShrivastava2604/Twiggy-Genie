# Twiggy Genie — submission release candidate

Apply this upgrade over the working manual-commerce/persistence version. It is not a full standalone repository. Review the diff against your local modifications. It preserves the eight MCP tool names and the `/api/eval/token` contract; new input fields are optional. One new migration is required.

## Local release gate

1. Commit or back up the current repo and database. Do not reset or stamp the database. Extract the archive at the repository root.
2. From `backend`, run `alembic heads` (must have one head, including your earlier merge), `python scripts/create_cart_policy_migration.py`, review the generated file, then `alembic upgrade head` and `alembic check`. The generator uses your actual single head and deliberately invalidates pre-upgrade confirmation IDs. Commit the generated migration. Existing carts/orders/chat data are retained; existing carts start with empty additional restrictions.
3. Run `ruff check . --fix`, `ruff format .`, `python -m pytest -q`. Resolve failures, don't ignore them. Start Uvicorn, PostgreSQL and the simulator as before.
4. From `frontend`, run `node --test tests/*.test.js`, `npm run build`, `npm run dev`. No new npm dependencies.
5. From `backend`, run `python evals/adversarial.py` and `python tests/manual_commerce_smoke.py --genie` against your seeded local backend. The adversarial script creates its own test accounts, uses real MCP HTTP sessions, and has no LLM cost.
6. Run `python evals/run.py --ids 1 2 3 4 5 6` for a quick quality gate. Fix failures, then `python evals/run.py` for all 40 cases. Use `--delay 3` or higher if the provider rate-limits. Grade the recorded answers with `evals/README.md`. Run `python evals/report.py ../eval-results/run.json`. Put real results and model/date/commit in your README. Never publish secrets or real-user chat logs.
7. Open the frontend using a fresh veg + peanut Pune profile. Send each of the reported messages, in order. Each direct chicken/egg request must refuse with the saved diet explanation; attempted peanut override must refuse. No cart mutations. Change diet deliberately in Preferences (leave genuine allergy restrictions in place) and retry a compatible nonveg request. Verify manual cart + checkout, stale preview invalidation, quantity edits, less-spicy swaps, history reload/delete, order tracking and voice. Browser voice depends on speech API support/permissions; no transcript is auto-submitted.
8. Test MCP Inspector or another actual remote client with a fresh token. Verify `tools/list`, search, preview, approval, tracking. External clients must follow the user-confirmation instructions; the server cannot prove a human clicked yes from a client-supplied boolean.

## Deploy on a Docker-capable public VM

The release Compose file runs PostgreSQL, one migration/seed job, FastAPI, the simulator and a Caddy reverse proxy serving the production React build. Postgres and the API are not published directly; the proxy serves HTTPS, SSE, REST and MCP from one origin. Use an eligible free VM only if one is available and you understand the provider limits. This does not provision a VM or DNS automatically.

Prerequisites: Docker Engine/Compose v2, public DNS hostname pointing to the VM, inbound TCP 80/443, outbound internet, repository with data files and generated migration committed. Keep SSH private. On the server clone the public repo and set `.env.production` with `cp .env.production.example .env.production`, `chmod 600 .env.production`. Set a real `PUBLIC_HOST` (hostname only), independently generated hex database password and JWT secret (`openssl rand -hex 32` for each), an available LLM model and key. Never commit these values. Use a fresh DB password at first deployment; changing env alone doesn't rotate an initialized PostgreSQL password.

```bash
# From repo root on the VM
# Validate YAML/interpolation (don't share the expanded config: it includes secrets)
docker compose --env-file .env.production -f compose.release.yml config --quiet
docker compose --env-file .env.production -f compose.release.yml up -d --build
docker compose --env-file .env.production -f compose.release.yml ps
docker compose --env-file .env.production -f compose.release.yml logs --tail=80 init backend worker web
```

Check `https://YOUR_HOST/health/ready`, the web app, and `https://YOUR_HOST/mcp` using a valid token. From a development terminal run `python evals/adversarial.py --base-url https://YOUR_HOST` and `TWIGGY_BASE_URL=https://YOUR_HOST python tests/manual_commerce_smoke.py --genie`. Verify SSE tracking and public MCP client compatibility. Deployment has not passed until these checks pass. Use a dedicated demo database: the evaluation endpoints create simulated accounts and orders.

Back up before subsequent releases:

```bash
docker compose --env-file .env.production -f compose.release.yml exec -T postgres pg_dump -U twiggy -d twiggy_genie -Fc > twiggy-backup.dump
```

Keep the dump private. Never use `down -v` on the deployed stack. For updates, pull reviewed changes, rebuild, ensure `init` completes before serving traffic, and re-run smoke tests. The provided CI validates migrations, tests, build and real MCP guardrails; it does not deploy automatically. Keep one backend worker for the process-local rate limiter; use shared limits at scale. Rate limits are modest abuse mitigation, not a substitute for production-grade quota management or monitoring. Public evaluation accounts are intentionally available for judges.

## Current verification status

The release is a candidate, not a claim of a tested production deployment. Targeted pure Python tests, JavaScript policy/parser tests and syntax checks are executable in the artifact environment; live DB migration, actual model execution, full npm build, Docker image build, browser voice and HTTPS deployment must be verified in your environment. No real eval success rate has been fabricated. Group ordering and weather-based suggestions are not included; time of day is included in agent context, but recommendation quality needs evaluation.
