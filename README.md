# Smart Inventory & Sales Management System

Centralized retail inventory, POS sales, supplier purchasing, returns, reporting, and AI demand-forecasting system.

> **Scope & Extensions Disclosure:** The approved project specification requires a complete CLI-based core (no GUI, no AI). All core features + [backend/cli.py](backend/cli.py) are 100% implemented and work independently with `ENABLE_AI=false`. The React web UI (`frontend/`), AI Insights (`backend/ai/`, `backend/routes/ai.py`), and multi-branch/supplier/returns tables are clearly separated **extensions** aligned with the document's *Future Enhancements*.

## Architecture

```mermaid
flowchart TD
    UI["React Web UI (Extension)"] -->|HTTPS JSON + Bearer JWT| API["Flask API (routes/)"]
    CLI["Python CLI (backend/cli.py)"] -->|Direct calls| SVC["Services (business logic)"]
    API --> SVC
    API --> AI["AI Module (Extension, ENABLE_AI)"]
    SVC --> DAO["DAO (backend/dao.py)"]
    AI --> DAO
    DAO -->|service_role key + RPC| DB["Supabase PostgreSQL (RLS + Atomic RPCs)"]
```

## Entity-Relationship Diagram

```mermaid
erDiagram
    BRANCHES ||--o{ BRANCH_STOCK : holds
    PRODUCTS ||--o{ BRANCH_STOCK : stocked_in
    CUSTOMERS ||--o{ ORDERS : places
    BRANCHES ||--o{ ORDERS : fulfills
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : sold_in
    ORDERS ||--|| PAYMENTS : paid_by
    PRODUCTS ||--o{ DISCOUNTS : has
    PRODUCTS ||--o{ INVENTORY_LOGS : tracks
    SUPPLIERS ||--o{ SUPPLIER_PRODUCTS : supplies
    PRODUCTS ||--o{ SUPPLIER_PRODUCTS : supplied_by
    SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
    PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : contains
    ORDERS ||--o{ RETURNS : customer_return
    PURCHASE_ORDERS ||--o{ RETURNS : supplier_return
    RETURNS ||--|{ RETURN_ITEMS : includes
```

## Traceability Table (Core Document → Implementation)

| Document Requirement | Implemented Feature | File(s) |
|---|---|---|
| Product & Stock Management | CRUD, SKU uniqueness, branch stock, low-stock alerts, atomic `adjust_stock` | `supabase/schema.sql`, `backend/services/inventory_service.py`, `backend/routes/inventory.py` |
| Customer Management | CRUD, search (`?q=`), order history | `backend/services/inventory_service.py`, `backend/routes/inventory.py` |
| Order Placement & Cancellation | Server-side totals, offers, flat tax, atomic `place_order` & `cancel_order` with stock rollback | `supabase/schema.sql`, `backend/services/order_service.py`, `backend/routes/sales.py` |
| Payments & Pending Dues | `pay_order` (CASH/CARD/UPI), automatic refund on cancel, `/api/dues` | `supabase/schema.sql`, `backend/services/payment_service.py` |
| Suppliers, POs & Returns | Supplier catalog, PO create/receive/auto-draft, customer & supplier returns | `backend/services/order_service.py`, `backend/routes/sales.py` |
| Reports & Invoices | Daily/monthly sales, top products, purchases, P&L, stock summary, top customers, CSV export, invoice | `backend/services/report_service.py`, `backend/routes/reports.py` |
| CLI Interface (Required Core) | Stdlib `argparse` CLI calling the exact same services as the API | `backend/cli.py` |
| Security & Concurrency | Supabase Auth JWT guard, RLS enabled on all 15 tables, `FOR UPDATE` row locks in ascending `prod_id` | `supabase/schema.sql`, `backend/app.py` |
| *Extension:* Web Dashboard & POS | React + Vite UI with global branch selector, POS, print invoice, Recharts | `frontend/src/` |
| *Extension:* AI Insights | Exponential smoothing forecast + backtest, slow movers, z-score anomalies, basket lift, masked LLM assistant | `backend/ai/`, `backend/routes/ai.py` |

## Local Setup & Running

1. **Backend:**
   ```bash
   source .venv/bin/activate
   python backend/seed.py        # optional: populate demo data
   python backend/app.py         # runs on http://localhost:5000
   ```
2. **Frontend (in a second terminal):**
   ```bash
   cd frontend
   npm run dev                   # runs on http://localhost:5173
   ```
3. **CLI:**
   ```bash
   .venv/bin/python backend/cli.py --help
   ```
4. **Tests:**
   ```bash
   .venv/bin/pytest backend/tests/test_core.py -v
   ```

## Deployment & Saving Disk Space

1. **GitHub:** `git push -u origin main` (`.env`, `.venv/`, `node_modules/`, `dist/` are already git-ignored).
2. **Backend (Render):** Deploy `backend/` as a Python Web Service with start command `gunicorn app:app` and env vars from `backend/.env.example`.
3. **Frontend (Vercel / Netlify):** Deploy `frontend/` with build command `npm run build`, output `dist`, and `VITE_API_URL=https://<your-render-url>/api`.
4. **Reclaim local storage after deployment:**
   ```bash
   rm -rf frontend/node_modules .venv
   ```
