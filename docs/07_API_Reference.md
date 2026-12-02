# 07. API Reference

All endpoints are prefixed with `/api`, return JSON (or CSV when `?format=csv`), and require `Authorization: Bearer <token>` except `/api/health` and `/api/auth/login`.

## 1. Auth & System

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Returns `{ status, supabase_configured, ai_enabled }` |
| `POST` | `/api/auth/login` | Public | Authenticates email+password via Supabase Auth; returns JWT |
| `GET` | `/api/auth/me` | Bearer | Returns currently authenticated user |

## 2. Branches, Products, Customers, Suppliers & Offers

| Method | Endpoint | Query / Body | Description |
|---|---|---|---|
| `GET \| POST` | `/api/branches` | `{ name, city }` | List or create store branches |
| `GET` | `/api/stock` | `?branch_id=` | List per-branch stock with product details |
| `GET \| POST` | `/api/products` | `?q=`, `?category=` | Search/list or create products |
| `GET \| PUT \| DELETE` | `/api/products/<id>` | Product JSON | Get, update, or delete a product |
| `GET` | `/api/products/low-stock` | `?branch_id=` | List items where `quantity <= reorder_level` |
| `POST` | `/api/products/<id>/adjust` | `{ branch_id, change, note }` | Atomic stock adjustment via `adjust_stock` RPC |
| `GET \| POST` | `/api/customers` | `?q=` | Search/list or create customers |
| `GET \| PUT \| DELETE` | `/api/customers/<id>` | Customer JSON | Get, update, or delete a customer |
| `GET` | `/api/customers/<id>/orders` | — | Customer's order history |
| `GET \| POST` | `/api/suppliers` | Supplier JSON | List or create suppliers |
| `PUT \| DELETE` | `/api/suppliers/<id>` | Supplier JSON | Update or delete a supplier |
| `GET \| POST` | `/api/suppliers/<id>/products` | `{ prod_id, unit_cost, lead_time_days }` | List or link supplier catalog pricing |
| `GET \| POST \| DELETE` | `/api/offers` (`/offers/<id>`) | `{ prod_id, discount_percent, start_date, end_date }` | Manage promotional discount offers |

## 3. Orders, Payments, Returns & Purchase Orders

| Method | Endpoint | Query / Body | Description |
|---|---|---|---|
| `POST` | `/api/orders/preview` | `{ items: [{ prod_id, quantity }] }` | Server-side subtotal, discount, tax, total preview |
| `POST` | `/api/orders` | `{ cust_id, branch_id, items }` | Atomic `place_order` RPC |
| `GET` | `/api/orders` | `?status=`, `?payment_status=`, `?branch_id=` | List orders with filters |
| `GET` | `/api/orders/<id>` | — | Full order with items, customer, payment |
| `POST` | `/api/orders/<id>/pay` | `{ method: CASH\|CARD\|UPI }` | Atomic `pay_order` RPC |
| `POST` | `/api/orders/<id>/cancel` | — | Atomic `cancel_order` RPC (restock + auto-refund) |
| `GET` | `/api/orders/<id>/invoice` | — | Structured invoice JSON |
| `GET` | `/api/dues` | `?branch_id=` | Unpaid `PLACED` orders (`payment_status=PENDING`) |
| `POST` | `/api/returns` | `{ kind, ref_id, branch_id, items, reason }` | Atomic `process_return` RPC |
| `GET \| POST` | `/api/purchase-orders` | `{ supplier_id, branch_id, items }` | List or create `DRAFT` POs |
| `POST` | `/api/purchase-orders/<id>/receive` | — | Atomic `receive_purchase_order` RPC |
| `POST` | `/api/purchase-orders/<id>/cancel` | — | Cancel a `DRAFT` or `ORDERED` PO |
| `POST` | `/api/purchase-orders/auto-draft` | `{ branch_id }` | Auto-draft POs from low stock by supplier |

## 4. Reports, Dashboard & AI Extension

| Method | Endpoint | Query / Body | Description |
|---|---|---|---|
| `GET` | `/api/dashboard` | `?branch_id=` | KPIs, 30-day trend, category breakdown, P&L, low stock |
| `GET` | `/api/reports/sales` | `?period=daily\|monthly&from=&to=&format=csv` | Daily or monthly sales aggregation |
| `GET` | `/api/reports/top-products` | `?from=&to=&limit=&format=csv` | Top-selling products by units & revenue |
| `GET` | `/api/reports/purchases` | `?from=&to=&format=csv` | Received POs grouped by supplier |
| `GET` | `/api/reports/profit-loss` | `?from=&to=&format=csv` | Gross sales, discounts, COGS, gross profit, margin % |
| `GET` | `/api/reports/stock-summary` | `?branch_id=&format=csv` | Current stock levels & stock valuation |
| `GET` | `/api/reports/top-customers` | `?from=&to=&limit=&format=csv` | Top customers ranked by spend |
| `GET` | `/api/ai/agents` | `?branch_id=&survival_mode=true\|false` | **5-Agent Command Center** + Survival Mode |
| `GET \| POST` | `/api/ai/reorder-plan` (`/create-drafts`) | `?branch_id=` / `{ branch_id }` | 14-day forecast + backtest / human-in-the-loop PO drafts |
| `GET` | `/api/ai/slow-movers` | `?branch_id=` | High days-of-cover items with suggested discounts |
| `GET` | `/api/ai/anomalies` | — | Sales z-score spikes/drops & large negative adjustments |
| `GET` | `/api/ai/basket` | `?prod_ids=1,2` | Frequently bought together recommendations |
| `POST` | `/api/ai/ask` | `{ question }` | Read-only Ask-Your-Store LLM assistant |
