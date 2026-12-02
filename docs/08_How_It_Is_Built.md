# 08. How It Is Built

## Tech Stack (Lightweight & Zero Bloat)
- **Backend:** Python 3.12, Flask, Flask-CORS, `supabase-py`, `python-dotenv`, `gunicorn`, `httpx`, `pytest`.
- **Frontend:** React 18 + Vite (JavaScript), single-file CSS (`frontend/src/index.css`), `recharts` for charts.
- **Database & Auth:** Supabase PostgreSQL (free tier) + Supabase Auth.
- **LLM Integration:** NVIDIA NIM API (`nvidia/nemotron-3.5-bolt-e4b`) with Anthropic fallback.

## Phased Build Process (Phases 0–9)
0. **Setup:** Folder skeleton, Python `.venv`, Vite React scaffold, Supabase connection (`/api/health`).
1. **Database:** `supabase/schema.sql` with 15 tables, 17 indexes, 6 atomic RPC functions, RLS on all tables, and `service_role` grants.
2. **Backend Core:** `config.py`, `dao.py`, `inventory_service.py`, `routes/inventory.py`, JWT auth guard, and structured error handlers.
3. **Transactions:** `order_service.py`, `payment_service.py`, `routes/sales.py`, plus live RPC verification (`place_order` → `cancel_order` stock rollback).
4. **Reports:** `report_service.py` and `routes/reports.py` with `?format=csv` export and local-timezone KPI handling.
5. **Security & Validation:** Server-side input validation, 401 auth checks across all protected routes, and verified Supabase RLS blocks unauthenticated reads.
6. **CLI:** Stdlib `argparse` CLI (`backend/cli.py`) reusing the same services.
7. **React Frontend:** `api.js`, `ui.jsx`, `App.jsx`, and 9 pages with global branch selector and print stylesheet.
8. **AI Extension:** Pure-Python forecasting + backtesting, z-score anomalies, basket lift, 5-Agent Command Center with Survival Mode, and NVIDIA NIM assistant.
9. **Seed, Docs & Deploy:** `backend/seed.py` (2 branches, 30 products, 5 suppliers, 25 customers, 265 orders over 90 days), `README.md`, `docs/`, deployed Backend on **Render** (`https://smart-inventory-ixx0.onrender.com`) and Frontend on **Vercel** (`https://smart-inventory-rouge.vercel.app`).

## Verification Summary
- **Unit & Integration Tests:** `pytest backend/tests/test_core.py -v` → **12/12 passing** (pricing, discount precedence, stock rollback, P&L/CSV, auth guard on all routes, validation, AI forecast/anomaly/basket/agents/Survival Mode, `ENABLE_AI=false`, NVIDIA tool-calling).
- **Production Frontend Build:** `npm --prefix frontend run build` → clean Vite bundle (`dist/`).
