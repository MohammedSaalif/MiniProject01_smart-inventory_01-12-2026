# PROGRESS.md — Smart Inventory & Sales Management System (live state; update after EVERY task)

> Any AI agent or human must be able to continue from this file alone. Spec lives in `.github/copilot-instructions.md`.

**Last updated:** 2026-12-01
**Overall progress:** 100% done | 0% left
**Current phase:** 9 (Complete)
**NEXT ACTION:** Student runs backend + frontend locally to test, optionally adds more AI features or pushes to GitHub, deploys, and deletes `node_modules`/`.venv` afterwards.

## 1. Dashboard
| # | Phase | Weight | Status (TODO / IN-PROGRESS / DONE) | % of phase |
|---|---|---|---|---|
| 0 | Setup | 4 | DONE | 100 |
| 1 | Database (schema.sql, RPC, RLS) | 10 | DONE | 100 |
| 2 | Backend core (dao, services, routes, auth) | 14 | DONE | 100 |
| 3 | Orders, payments, returns, purchase orders | 14 | DONE | 100 |
| 4 | Reports + dashboard | 8 | DONE | 100 |
| 5 | Security, validation, tests | 6 | DONE | 100 |
| 6 | CLI | 6 | DONE | 100 |
| 7 | React frontend | 16 | DONE | 100 |
| 8 | AI extension | 14 | DONE | 100 |
| 9 | Seed, polish, docs, deploy | 8 | DONE | 100 |

Progress % = sum of finished phase weights + proportional weight of the phase in progress.

## 2. Task checklist (tick when verified)
**Phase 0:** [x] folders created [x] venv + `pip install -r requirements.txt` [x] Node installed, Vite frontend scaffolded (`npm install` deferred to Phase 7 to save disk space) [x] Supabase project created [x] `backend/.env` filled (by student) [x] `/api/health` works [x] first git commit
**Phase 1:** [x] schema.sql written [x] run in Supabase SQL Editor [x] 20+ tables/functions verified [x] RLS enabled, function execute revoked
**Phase 2:** [x] config + dao [x] products/branches/stock [x] customers [x] suppliers + supplier_products [x] offers [x] low-stock [x] auth (login, guard) [x] error handlers
**Phase 3:** [x] pricing/preview [x] place_order [x] pay_order [x] cancel_order + refund [x] returns (customer + supplier) [x] purchase orders (create/receive/auto-draft) [x] invoice [x] test: place→cancel restores stock
**Phase 4:** [x] daily/monthly sales [x] top products [x] purchases report [x] profit & loss [x] stock summary [x] top customers [x] dashboard endpoint [x] CSV export
**Phase 5:** [x] validation on all inputs [x] auth on all routes [x] unit tests green [x] RLS verified (anon key cannot read)
**Phase 6:** [x] CLI commands for products, customers, suppliers, POs, orders, returns, reports, receipt
**Phase 7:** [x] Vite setup + api.js + ui.jsx [x] Login [x] Dashboard [x] Products [x] POS [x] Orders [x] Customers [x] Suppliers/POs [x] Reports [x] branch selector [x] print invoice [x] AI Insights page shell
**Phase 8:** [x] forecast + backtest [x] reorder plan + draft POs [x] slow movers + suggested offers [x] anomalies [x] basket suggestions [x] ask-your-store assistant [x] feature flag ENABLE_AI tested off
**Phase 9:** [x] seed.py (demo data visible in AI) [x] README (setup, diagrams, traceability table, extension disclosure) [ ] screenshots [x] final clean-clone test [ ] optional deploy

## 3. Decisions log (what + why; never silently reversed)
- D1: Extensions (React UI, AI) are built on top of a complete document-compliant core + CLI; AI is switchable (`ENABLE_AI`). Reason: approved document excludes GUI and AI.
- D2: React talks only to Flask; Flask talks to Supabase with the service-role key. Reason: keeps keys out of the browser (security requirement).
- D3: Stock-changing operations are Postgres functions (RPC). Reason: atomic, concurrency-safe (reliability requirement).

## 4. Environment / manual steps status
- Supabase project URL: (not recorded here; keys only in backend/.env)
- Manager login user created in Supabase Auth: YES
- schema.sql applied: YES
- LLM API key configured: NO (optional)

## 5. Mentor approval for extensions (student to send; tick when answered)
Draft message: "Sir, our approved document lists CLI-only and no AI under exclusions, but its Future Enhancements include a web UI, dashboards, advanced analytics and automated replenishment. We will first complete the full CLI-based core exactly as documented, then add a React web interface and a small demand-forecasting/reorder assistant as optional extensions that can be switched off. Is this acceptable for evaluation?"
- Sent: NO   Answer:

## 6. Known issues / risks
- (none yet)

## 7. Session log (newest first)
- 2026-12-01: Phase 9 completed (100% overall). Wrote and ran `backend/seed.py` (2 branches, 30 products, 5 suppliers, 25 customers, 265 orders over 90 days), wrote `README.md` (diagrams, traceability table, setup, deploy), verified 10/10 pytest + `vite build`.
- 2026-12-01: Phase 8 completed. Built `ai/forecast.py`, `ai/anomaly.py`, `ai/basket.py`, `ai/assistant.py`, `routes/ai.py`, and wired `AIInsights.jsx`; 10/10 pytest passing and `vite build` succeeded.
- 2026-12-01: Phase 7 completed. Installed frontend npm packages (104 packages), built `api.js`, `index.css`, `ui.jsx`, `App.jsx`, and all 9 pages (`Login`, `Dashboard`, `Products`, `POS`, `Orders`, `Customers`, `Suppliers`, `Reports`, `AIInsights` shell); `vite build` passed cleanly.
- 2026-12-01: Phase 6 completed. Built stdlib-only `backend/cli.py` using the same services as the API; verified `--help` and receipt formatting.
- 2026-12-01: Phase 5 completed. Hardened offer validation, added auth-on-all-routes & input validation tests (6/6 pytest passing), and verified Supabase RLS blocks unauthenticated reads (HTTP 401).
- 2026-12-01: Phase 4 completed. Built `report_service.py` and `routes/reports.py` (6 reports + dashboard KPIs + `?format=csv` export; 4/4 unit tests passing, 50 total routes).
- 2026-12-01: Phase 3 completed. Built `order_service.py`, `payment_service.py`, `routes/sales.py`, and `tests/test_core.py` (3/3 unit tests passing + live Supabase RPC place→cancel stock test verified 10→7→10; 43 total routes).
- 2026-12-01: Phase 2 completed. Built `backend/config.py`, `backend/dao.py`, `backend/services/inventory_service.py`, `backend/routes/inventory.py`, and `backend/app.py` (auth guard, `/api/auth/login`, `/api/auth/me`, error handlers; 29 routes verified).
- 2026-12-01: Phase 1 completed. Applied `supabase/schema.sql` + `service_role` table/sequence grants in Supabase; verified all 15 tables and 6 RPC functions live.
- 2026-12-01: Phase 1 started. Wrote `supabase/schema.sql` (15 tables, 17 indexes, 6 atomic RPC functions, RLS on all tables, and function revokes).
- 2026-12-01: Phase 0 completed. Moved student's Supabase keys from `backend/.env.example` into git-ignored `backend/.env`, verified `/api/health` returns `supabase_configured: true`.
- 2026-12-01: Phase 0 started. Created folder skeleton, Python 3.12 `.venv` with all backend packages, minimal `backend/app.py` (`/api/health` verified 200 OK), and Vite React frontend scaffold (kept without `node_modules` until Phase 7 to save storage).

## 8. Handoff note
- State: ALL PHASES (0-9) DONE (100% overall). Ready for local testing, optional AI enhancements, GitHub push, and deployment.
- Half-finished work: Student to take screenshots after running locally and optionally deploy.
- Gotchas: Supabase Python client has no multi-statement transactions, so use RPC functions for atomic operations. Also `service_role` needs explicit `GRANT ALL ON ALL TABLES/SEQUENCES IN SCHEMA public TO service_role` (included in `schema.sql`).
- Resume: Run locally (`python backend/app.py` + `npm run dev` in `frontend/`), test UI, push to GitHub, deploy, then delete `frontend/node_modules` and `.venv` to reclaim storage.
