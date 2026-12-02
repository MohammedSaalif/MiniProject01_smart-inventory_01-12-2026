# 08. How It Is Built

## 1. Phased Build Summary (Phases 0–9)

| Phase | Weight | Key Deliverables | Verification |
|---|---|---|---|
| **0. Setup** | 4% | Repo structure, Python 3.12 `.venv`, Vite scaffold, `/api/health` | `/api/health` → `200 OK` |
| **1. Database** | 10% | `supabase/schema.sql` (15 tables, 17 indexes, 6 RPCs, RLS, grants) | 15/15 tables & 6/6 RPCs verified live |
| **2. Backend Core** | 14% | `config.py`, `dao.py`, `inventory_service.py`, `routes/inventory.py`, JWT guard | 29 routes registered; 401 guard verified |
| **3. Transactions** | 14% | `order_service.py`, `payment_service.py`, `routes/sales.py`, invoices | Live RPC test: stock `10 → 7 → 10` on cancel |
| **4. Reports** | 8% | `report_service.py`, `routes/reports.py`, `?format=csv`, timezone-safe KPIs | 50 routes; P&L + CSV unit tests pass |
| **5. Security & Tests** | 6% | Input validation, auth-on-all-routes test, Supabase RLS check | Unauthenticated REST read → `401` |
| **6. CLI** | 6% | Stdlib `argparse` CLI (`backend/cli.py`) reusing backend services | `--help` & formatted text receipt verified |
| **7. React Frontend** | 16% | `api.js`, `ui.jsx`, `App.jsx`, 9 pages, Recharts Dashboard, Print Invoice | `vite build` production bundle clean |
| **8. AI Extension** | 14% | Forecast + backtest, Anomalies, Basket, 5-Agent Command Center, Survival Mode, NVIDIA NIM Assistant | `ENABLE_AI=false` tested; live NIM tool-calling verified |
| **9. Seed, Docs & Deploy** | 8% | `seed.py` (265 orders / 90 days), `README.md`, `docs/`, Render + Vercel deploy | Live on Vercel + Render; **12/12 pytest passing** |

## 2. Automated Test Suite (`pytest backend/tests/test_core.py -v`)

| Test Case | What It Verifies | Status |
|---|---|---|
| `test_pricing_and_tax` | Line subtotal + 5% flat tax `Decimal` calculation | PASSED |
| `test_highest_active_discount_precedence` | Picks highest active offer when multiple overlap | PASSED |
| `test_place_then_cancel_restores_stock` | Order placement decrements stock; cancellation restores exact quantity | PASSED |
| `test_profit_loss_and_csv` | Gross profit, COGS, and valid CSV export formatting | PASSED |
| `test_auth_required_on_all_protected_routes` | Every protected `/api/*` endpoint returns `401` without Bearer token | PASSED |
| `test_input_validation_errors` | Negative prices, invalid payment methods, bad return kinds return `400` | PASSED |
| `test_ai_forecast_and_backtest` | Exponential smoothing forecast & 14-day MAE backtest | PASSED |
| `test_ai_anomaly_detection` | Trailing 28-day z-score spike & large negative adjustment alerts | PASSED |
| `test_ai_basket_suggestions` | Co-occurrence support, confidence, and lift calculation | PASSED |
| `test_enable_ai_flag_off` | `ENABLE_AI=false` returns `503 AI_DISABLED` while `/api/health` stays `ok` | PASSED |
| `test_ai_command_center_and_survival_mode` | 5-Agent payload & deeper Survival Mode liquidation discounts | PASSED |
| `test_nvidia_assistant_tool_calling` | NVIDIA NIM OpenAI-compatible tool-calling loop with masked data | PASSED |

## 3. Production Deployment & Local Storage Cleanup

| Component | Platform | Configuration |
|---|---|---|
| **Database & Auth** | Supabase | Free tier PostgreSQL + Auth + RLS |
| **Backend API** | Render | Root: `backend/`, Start: `gunicorn app:app`, `CORS_ORIGIN` = Vercel URL |
| **Frontend SPA** | Vercel | Root: `frontend/`, Build: `npm run build`, `VITE_API_URL` = Render `/api` |
| **Local Storage Cleanup** | Local Mac | Run `rm -rf frontend/node_modules .venv frontend/dist` after deployment |
