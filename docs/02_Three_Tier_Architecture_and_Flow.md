# 02. Three-Tier Architecture & Flow

## 1. Visual Architecture Diagram

```text
+-----------------------------------------------------------------------+
|                         PRESENTATION TIER                             |
|   +-------------------------------+   +---------------------------+   |
|   |   React Web UI (Vercel)       |   |  Python CLI (cli.py)      |   |
|   |   9 Pages + Branch Selector   |   |  Stdlib argparse commands |   |
|   +---------------+---------------+   +-------------+-------------+   |
+-------------------|---------------------------------|-----------------+
                    | HTTPS JSON + Bearer JWT         | Direct Python
                    v                                 | Calls
+-----------------------------------------------------|-----------------+
|                         APPLICATION TIER (Render)   v                 |
|   +-------------------------------+   +---------------------------+   |
|   |   Flask Routes (routes/)      |-->|  Services (services/)     |   |
|   |   Auth Guard + Error Mapping  |   |  Pricing, Stock, Reports  |   |
|   +-------------------------------+   +-------------+-------------+   |
|                                                     |                 |
|   +-------------------------------+                 |                 |
|   |   AI Extension (backend/ai/)  |<----------------+                 |
|   |   5 Agents + Survival Mode    |                 |                 |
|   +---------------+---------------+                 |                 |
|                   |                                 |                 |
|                   v                                 v                 |
|   +---------------------------------------------------------------+   |
|   |   Data Access Object (backend/dao.py)                         |   |
|   |   Isolated Auth Client + Service-Role DB Client               |   |
|   +-------------------------------+-------------------------------+   |
+-----------------------------------|-----------------------------------+
                                    | supabase-py (HTTPS + RPC)
                                    v
+-----------------------------------------------------------------------+
|                           DATA TIER (Supabase)                        |
|   +---------------------------------------------------------------+   |
|   |   PostgreSQL: 15 Tables + 17 Indexes + RLS Enabled            |   |
|   |   6 Atomic SECURITY DEFINER RPCs (FOR UPDATE row locks)       |   |
|   +---------------------------------------------------------------+   |
+-----------------------------------------------------------------------+
```

<details>
<summary>Mermaid Diagram (renders automatically on GitHub)</summary>

```mermaid
flowchart TD
    UI["React Web UI (frontend/)"] -->|HTTPS JSON + Bearer JWT| API["Flask API (backend/routes/)"]
    CLI["Python CLI (backend/cli.py)"] -->|Direct Python calls| SVC["Services Layer (backend/services/)"]
    API --> SVC
    API --> AI["AI Extension (backend/ai/)"]
    SVC --> DAO["Data Access Object (backend/dao.py)"]
    AI --> DAO
    DAO -->|supabase-py service_role + RPC| DB["Supabase PostgreSQL (RLS + Atomic RPCs)"]
```

</details>

## 2. Layer Rules & Responsibilities

| Layer | Files | Strict Rules |
|---|---|---|
| **Presentation** | `frontend/src/*`, `backend/cli.py` | React calls **only** Flask (`api.js`). Zero Supabase keys in browser. CLI reuses `services/`. |
| **Routes** | `backend/routes/*.py`, `app.py` | Parse JSON/query params, enforce Bearer JWT on `/api/*`, call service, return JSON/CSV. |
| **Services** | `backend/services/*.py` | All business logic: `Decimal` totals, active offer selection, validation, P&L, CSV. |
| **AI Extension** | `backend/ai/*.py` | Read-only analytics & recommendations; gated by `ENABLE_AI`; human-in-the-loop writes. |
| **DAO** | `backend/dao.py` | **Only** module touching Supabase. Uses separate `get_auth_client()` so DB `service_role` is never overwritten. |
| **Database** | `supabase/schema.sql` | RLS enabled on all 15 tables; atomic RPCs lock `branch_stock` in ascending `prod_id` order. |

## 3. End-to-End Request Flow (Example: Placing an Order)

| Step | Layer | Action |
|---|---|---|
| **1** | React POS | Sends `POST /api/orders` with `{ cust_id, branch_id, items: [{ prod_id, quantity }] }` + Bearer JWT |
| **2** | Flask Guard | Verifies JWT via `dao.auth_get_user(token)` (returns `401` if invalid) |
| **3** | `order_service` | Fetches real prices & active offers from DB (ignores client prices), computes subtotal, discount, 5% tax |
| **4** | `place_order` RPC | Locks `branch_stock` rows (`FOR UPDATE`, ascending `prod_id`), checks stock, inserts order + items + pending payment + `SALE` logs, decrements stock |
| **5** | Response | Returns `201 Created` with full order JSON; React opens printable Invoice modal |
