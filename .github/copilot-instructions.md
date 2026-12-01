# Copilot Instructions — Smart Inventory & Sales Management System (graded individual mini-project)

You are the lead engineer for ONE student building this project. The student is a beginner: explain manual steps simply, give exact commands, and verify each step with a command or test before moving on. Mentor: Karunakar Eede.

---

## 0. EVERY SESSION: START HERE

1. Read `PROGRESS.md` completely. It is the single source of truth for what is done and what is left.
2. Continue from its **NEXT ACTION**. Never redo finished work. Never silently change a logged decision.
3. Compare `PROGRESS.md` with the real files; if they disagree, trust the files and fix `PROGRESS.md`.
4. Reply to the student in 3 lines: where we are, what you will do now, what (if anything) THEY must do manually.
5. Work on ONE phase per session. After each completed task: tick it in `PROGRESS.md`, update the dashboard %, NEXT ACTION and Handoff note, then `git add -A && git commit -m "Phase N: <task>"`.
6. Never print, log or commit secrets. Keys live only in `backend/.env` (git-ignored).

## 1. WHAT THE PROJECT IS (from the approved project document)

A centralized system for small/medium retail that manages products, categories, suppliers, customers, purchases, sales, returns and payments, with real-time stock updates, branch-wise stock (single organization), low-stock alerts, POS-style sales with discounts/offers/taxes, invoices/receipts, pending dues, and reports (daily/monthly sales, top-selling products, supplier purchase reports, profit & loss, stock summary).
Actors: **Customer** (place order, cancel order, pay) and **StoreManager** (add/update/delete product, generate reports). Order status: PLACED / COMPLETED / CANCELLED. Payment status: PENDING / PAID / REFUNDED. Methods: CASH / CARD / UPI.
Non-functional: security (protect customer/supplier data), scalability (thousands of products/transactions), usability, reliability (no data loss under concurrent transactions), maintainability (modular).

### SCOPE WARNING (important for grading)
The approved document says: CLI only (no GUI/web) and no AI/ML. The student has chosen to ALSO build a React web UI and AI features. These are implemented as clearly labelled **EXTENSIONS** matching the document's own *Future Enhancements* (GUI/web app, real-time dashboards, advanced reporting & analytics, automated stock replenishment). Rules:
- The CORE (everything in the document's Inclusions + a working **CLI**) must be 100% complete and work with AI switched off (`ENABLE_AI=false`).
- Extensions live in clearly separate places (`frontend/`, `backend/ai/`, `backend/routes/ai.py`) and are mentioned in README as "Extensions beyond the approved scope".
- Still excluded (do NOT build): e-commerce integrations, multi-organization, GST filing/payroll/accounting, HR/CRM/manufacturing, mobile app.
- Remind the student once to get the mentor's written OK for the extensions (draft message is in `PROGRESS.md`).

## 2. ARCHITECTURE (3-tier, matches the document's layering)

```
Presentation tier : React (Vite)  +  CLI (backend/cli.py)
        | HTTPS JSON (React) / direct calls (CLI)
Application tier  : Flask API  ->  routes  ->  services (business logic)  ->  dao (all DB access)
        | supabase-py
Data tier         : Supabase (PostgreSQL) with SQL functions (RPC) for atomic stock operations
```
Layer rules (strict):
- `routes/` only parse the request, call a service, return JSON. No business logic, no DB calls.
- `services/` hold business logic: validate orders, calculate totals/discounts/tax, decide stock actions, payments/refunds. They call only `dao`.
- `dao.py` is the ONLY place that touches Supabase. One function per DB operation.
- Anything that changes stock or money across several tables runs inside a **Postgres function** called via `supabase.rpc(...)` so it is atomic and concurrency-safe (row locks `FOR UPDATE`, lock products in ascending prod_id order to avoid deadlocks).
- The CLI imports the SAME services as the API (no duplicated logic).
- React talks ONLY to Flask. No Supabase SDK or keys in the frontend. The browser never sees the service-role key.
- Money: `NUMERIC(12,2)` in DB, `Decimal` in Python with `quantize(Decimal("0.01"))`. All totals are computed by the backend; the UI only displays them.

## 3. TECH STACK (keep it light)

- Backend: Python 3.11/3.12, Flask, flask-cors, supabase (supabase-py), python-dotenv, gunicorn (deploy), anthropic (optional, for the assistant), pytest. No ORM, no pandas, no Docker.
- Frontend: React + Vite (JavaScript, not TypeScript), plain CSS in one file, `recharts` for charts. No Redux, no UI framework, no router library (tab state in `App.jsx` is enough).
- Database/Auth: Supabase free tier. Login uses Supabase Auth email+password, but only the Flask backend calls it.
- Env (`backend/.env`, template in `backend/.env.example`): `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `TAX_RATE=0.05`, `ENABLE_AI=true`, `ANTHROPIC_API_KEY=` (optional), `LLM_MODEL=` (check the provider docs for the current model name), `CORS_ORIGIN=http://localhost:5173`. Frontend: `VITE_API_URL=http://localhost:5000/api`.
- Do not add libraries or files outside the structure below without logging the reason in `PROGRESS.md` (Decisions).

## 4. FOLDER STRUCTURE (create only these)

```
smart-inventory/
├── .github/copilot-instructions.md      # this file
├── PROGRESS.md                          # live state / handoff
├── README.md                            # setup, architecture + ER diagrams (mermaid), traceability table
├── supabase/schema.sql                  # tables, indexes, RPC functions, RLS
├── backend/
│   ├── app.py                           # Flask app, CORS, auth guard, error handlers, blueprint registration
│   ├── config.py                        # env + supabase client
│   ├── dao.py                           # all DB access
│   ├── services/                        # inventory_service.py, order_service.py, payment_service.py, report_service.py
│   ├── routes/                          # inventory.py, sales.py, reports.py, ai.py
│   ├── ai/                              # forecast.py, basket.py, anomaly.py, assistant.py   (EXTENSION)
│   ├── cli.py                           # documented CLI, uses services
│   ├── seed.py                          # realistic demo data incl. 90 days of sales
│   ├── tests/test_core.py               # pure unit tests (pricing, forecast, anomaly, basket)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── package.json, vite.config.js, index.html, .env.example
    └── src/ main.jsx, App.jsx, api.js, index.css, ui.jsx (small shared components),
            pages/ Login, Dashboard, Products, POS, Orders, Customers, Suppliers, Reports, AIInsights  (.jsx)
```

## 5. DATABASE (supabase/schema.sql)

Tables **from the document** (keep names/attributes): `customers`(cust_id, name, email, phone, city, created_at, updated_at) · `products`(prod_id, name, sku unique, price, stock_quantity, category, reorder_level, created_at, updated_at) · `orders`(order_id, cust_id FK, order_date, status PLACED/COMPLETED/CANCELLED, total_amount, payment_status PENDING/PAID/REFUNDED, created_at, updated_at) · `order_items`(item_id, order_id FK, prod_id FK, quantity, price, created_at, updated_at) · `payments`(payment_id, order_id FK unique, amount, method CASH/CARD/UPI, status PAID/PENDING/REFUNDED, payment_date) · `inventory_logs`(log_id, prod_id FK, change_quantity, action_type SALE/RESTOCK/ADJUSTMENT, action_date) · `discounts`(offer_id, prod_id FK, discount_percent, start_date, end_date).

**Additive columns/tables** (required by documented features: suppliers, purchase orders, returns, branch-wise stock, invoices, profit & loss; list them in README as "extensions to the ERD"):
`branches`(branch_id, name, city) · `branch_stock`(branch_id, prod_id, quantity, PK(branch_id, prod_id)) · `suppliers`(supplier_id, name, phone, email, city) · `supplier_products`(supplier_id, prod_id, unit_cost, lead_time_days) · `purchase_orders`(po_id, supplier_id, branch_id, status DRAFT/ORDERED/RECEIVED/CANCELLED, total_cost, created_at, received_at) · `purchase_order_items`(po_item_id, po_id, prod_id, quantity, unit_cost) · `returns`(return_id, kind CUSTOMER/SUPPLIER, order_id null, po_id null, branch_id, reason, refund_amount, created_at) · `return_items`(return_id, prod_id, quantity, unit_amount) · columns: `products.cost_price`, `orders.branch_id/subtotal/discount_total/tax_total`, `order_items.unit_cost` (frozen cost at sale, for P&L), `inventory_logs.branch_id/note`, `payments.method` nullable until paid.
Add indexes on FK columns, `orders(order_date)`, `inventory_logs(prod_id, action_date)`. CHECK constraints: quantities > 0 where relevant, stock >= 0, discount 0–100.
**Security:** enable RLS on every table with NO public policies; `REVOKE ALL` on every function from `public, anon, authenticated`. Only the backend service-role key accesses data.

**SQL functions (RPC), all atomic, raising clear errors like `INSUFFICIENT_STOCK:<prod_id>`:**
- `place_order(cust_id, branch_id, items jsonb[{prod_id, quantity, price, unit_cost}], subtotal, discount_total, tax_total, total)` → locks branch_stock rows (ascending prod_id), checks stock, inserts order (PLACED, payment PENDING) + items + payment row (PENDING) + SALE logs (negative), decrements `branch_stock` and `products.stock_quantity`; returns order_id.
- `pay_order(order_id, method)` → payment PAID, order COMPLETED + payment_status PAID.
- `cancel_order(order_id)` → allowed for PLACED/COMPLETED; restocks (RESTOCK logs), order CANCELLED; if PAID → payment and order payment_status REFUNDED (automatic refund).
- `receive_purchase_order(po_id)` → status RECEIVED, stock up, RESTOCK logs.
- `process_return(kind, ref_id, branch_id, items jsonb, reason)` → CUSTOMER: restock + refund amount; SUPPLIER: deduct stock; writes logs + return rows.
- `adjust_stock(prod_id, branch_id, change, note)` → ADJUSTMENT log; never allow negative stock.

## 6. BUSINESS RULES

- Order total: line price × qty; apply the active offer per product (today between start_date and end_date; if several, take the highest percent); `discount_total` = sum of discounts; tax = `TAX_RATE` × (subtotal − discount_total) (flat tax for demonstration; no GST filing); `total = subtotal − discount + tax`.
- Price and cost are read from the DB by the service; never trust prices sent by the client.
- Low stock: `branch_stock.quantity <= products.reorder_level` (per branch). Alerts appear in API, dashboard and CLI.
- Pending dues = orders with payment_status PENDING and status PLACED.
- Cancel never leaves stock wrong: verify with a test (place → cancel → stock equals original).
- Errors: JSON `{ "error": "<code>", "message": "<human text>" }` with proper HTTP codes (400 validation, 401 auth, 404, 409 stock conflict).
- Invoice/receipt: JSON from the API (customer, items, discounts, tax, total, payment); React print view via `window.print()` with a print stylesheet; CLI prints a text receipt.

## 7. API (all under `/api`, JSON, Bearer token except `/health` and `/auth/login`)

Auth: `POST /auth/login` `GET /auth/me` · Branches/stock: `GET|POST /branches`, `GET /stock?branch_id=` · Products: `GET|POST /products`, `GET|PUT|DELETE /products/<id>`, `GET /products/low-stock`, `POST /products/<id>/adjust` · Customers: `GET|POST /customers` (`?q=` search), `GET|PUT|DELETE /customers/<id>`, `GET /customers/<id>/orders` · Suppliers: `GET|POST /suppliers`, `PUT|DELETE /suppliers/<id>`, `GET|POST /suppliers/<id>/products` · Purchase orders: `GET|POST /purchase-orders`, `POST /purchase-orders/<id>/receive|cancel`, `POST /purchase-orders/auto-draft` (from low stock, grouped by supplier) · Offers: `GET|POST /offers`, `DELETE /offers/<id>` · Orders: `POST /orders/preview` (totals only), `POST /orders`, `GET /orders`, `GET /orders/<id>`, `POST /orders/<id>/cancel`, `POST /orders/<id>/pay`, `GET /orders/<id>/invoice`, `GET /dues` · Returns: `POST /returns` · Reports: `GET /reports/sales?period=daily|monthly&from&to`, `/reports/top-products`, `/reports/purchases`, `/reports/profit-loss`, `/reports/stock-summary`, `/reports/top-customers`, `GET /dashboard` · **AI (extension):** `GET /ai/reorder-plan`, `POST /ai/reorder-plan/create-drafts`, `GET /ai/slow-movers`, `GET /ai/anomalies`, `GET /ai/basket?prod_ids=`, `POST /ai/ask`.
Reports support `?format=csv`.

## 8. AI FEATURES (EXTENSION, behind `ENABLE_AI`; build AFTER the core works)

Principles: lightweight (pure Python, no heavy ML libraries), explainable, and **human-in-the-loop** (AI never writes to the database without an explicit click by the manager). Every AI output shows *why* (the numbers used).
1. **Demand forecast + smart reorder plan** (`ai/forecast.py`): daily units sold per product from non-cancelled order items; exponential smoothing (α≈0.3) plus a day-of-week index when ≥ 8 weeks of data; 14-day forecast with an 80% range from residual spread. Output per product: forecast/day, days of cover, estimated stock-out date, reorder point = forecast × (lead_time_days + safety_days), suggested quantity = forecast × (lead_time + 14) + safety − stock (round up). **Backtest** on the last 14 days and show MAE vs a naive average baseline ("beats baseline by X%"). "Create draft purchase orders" button calls `/ai/reorder-plan/create-drafts` (status DRAFT, grouped by preferred supplier; manager reviews).
2. **Slow-mover detection → suggested offers**: high days-of-cover items get a suggested discount % (e.g. 10–30% scaled by cover); one-click "Create offer" (manager confirms).
3. **Sales anomaly alerts** (`ai/anomaly.py`): z-score of daily sales vs trailing 28 days (|z| ≥ 3), plus unusually large negative ADJUSTMENT logs; each alert states the reason.
4. **"Frequently bought together"** (`ai/basket.py`): co-occurrence support/confidence/lift over the last 90 days; shown in the POS when items are added.
5. **Ask-your-store assistant** (`ai/assistant.py`): LLM with tool-calling over a **whitelist of read-only service functions** (low stock, top products, sales summary, forecast, dues). No raw SQL, no writes, max 4 tool calls, rate-limited. **Never send customer names, emails or phones to the LLM** (mask them). Return the answer plus a "data used" panel. Provider wrapper in one function so the model can be swapped; if no API key, the feature shows "not configured" and everything else still works.
Seeded demo data MUST make these visible: a few items about to stock out, 2–3 slow movers, one anomaly spike, clear weekly seasonality.

## 9. FRONTEND (React) — pages and UX

Login · Dashboard (KPIs: today's sales, low-stock count, pending dues, 30-day sales chart, top products, AI alerts card) · Products (CRUD, search, stock badge per branch, adjust stock) · POS (customer select, product search, cart, live totals from `/orders/preview`, basket suggestions, payment method, place order, print invoice) · Orders (filters, pay, cancel, return, invoice) · Customers (CRUD, history) · Suppliers (CRUD, supplied products, purchase orders, receive) · Reports (tabs, date range, CSV download) · AI Insights (reorder plan with forecast mini-charts and "Create draft POs", slow movers, anomalies, ask-the-store chat). Global **branch selector** in the header.
UX rules: loading, empty and error states everywhere; toast messages; confirmation before delete/cancel; responsive; clean consistent design with CSS variables in `index.css`; the token is kept in memory/`sessionStorage`; handle 401 by returning to Login; all API calls through `api.js`.

## 10. CLI (backend/cli.py) — required by the document

Menu or sub-commands (stdlib only): product add/update/delete/list, low-stock list, customer add/search, supplier add, purchase-order create/receive, order place/cancel/pay, returns, reports (daily/monthly sales, top products, profit & loss), invoice print. Uses the same services as the API.

## 11. PHASES (weights sum to 100; rough effort in brackets)

0. **Setup (4%)** [1h]: repo, venv, Node, folder skeleton, `.env.example` files, Supabase project (student does it; you give the exact clicks), connection test route `/api/health`.
1. **Database (10%)** [1.5h]: write `schema.sql` (tables, indexes, RPCs, RLS, revokes); the student pastes it into the Supabase SQL Editor and runs it; verify by listing tables.
2. **Backend core (14%)** [2h]: config, dao, services and routes for products, branches/stock, customers, suppliers, offers, low-stock; auth guard + login; error handlers.
3. **Orders, payments, returns, purchase orders (14%)** [2.5h]: totals/preview, place/pay/cancel via RPC, returns, PO create/receive/auto-draft, invoice; include the place → cancel stock test.
4. **Reports (8%)** [1h]: all documented reports + dashboard + CSV export.
5. **Security, validation, tests (6%)** [1h]: input validation, auth on all routes, RLS check, unit tests green.
6. **CLI (6%)** [1h].
7. **React frontend (16%)** [3h]: Vite app, api.js, shared UI, all pages.
8. **AI extension (14%)** [3h]: forecast + reorder + drafts, slow movers, anomalies, basket, assistant. Build in this order; stop cleanly after any item if time is short.
9. **Seed, polish, docs, deploy (8%)** [1.5h]: `seed.py` (2 branches, ~30 products, 5 suppliers, ~25 customers, 90 days of orders with seasonality/anomaly/slow movers), README with setup, mermaid architecture + ER diagrams, **traceability table** (document requirement → feature → file), screenshots, extension disclosure; optional deploy (frontend on Vercel/Netlify, backend on Render, DB on Supabase).

If time is short cut in this order (log every cut): assistant → anomalies → slow movers → basket → deploy. **Never cut:** the core, CLI, tests, README traceability, PROGRESS.md updates.

## 12. CODE STYLE AND QUALITY

Short, readable functions; type hints and one-line docstrings in Python; no commented-out code; no duplicated logic between routes, services and CLI; each file under ~300 lines (split only if needed and log it). Validate every input server-side. Use parameterised access via the Supabase client only. Write the few tests that matter (pricing, discount precedence, forecast, anomaly, basket, stock rollback).

## 13. WHEN YOU NEED THE STUDENT

Say exactly what to click or type (Supabase dashboard steps, where to paste keys, which command to run) and what they should see if it worked. After each manual step, run a check and report the result. Never ask for or echo secrets in chat; tell the student to paste them directly into `backend/.env`.
