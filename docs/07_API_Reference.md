# 07. API Reference

All endpoints are under `/api` and return JSON. Every route except `/api/health` and `/api/auth/login` requires `Authorization: Bearer <token>`.

## Auth & System
- `GET /api/health` — API, Supabase, and `ENABLE_AI` status.
- `POST /api/auth/login` — Authenticate with `{ email, password }` via Supabase Auth.
- `GET /api/auth/me` — Return current authenticated user.

## Branches, Products, Customers, Suppliers & Offers
- `GET | POST /api/branches` · `GET /api/stock?branch_id=`
- `GET | POST /api/products` (`?q=`, `?category=`) · `GET | PUT | DELETE /api/products/<id>`
- `GET /api/products/low-stock?branch_id=` · `POST /api/products/<id>/adjust`
- `GET | POST /api/customers` (`?q=`) · `GET | PUT | DELETE /api/customers/<id>` · `GET /api/customers/<id>/orders`
- `GET | POST /api/suppliers` · `PUT | DELETE /api/suppliers/<id>` · `GET | POST /api/suppliers/<id>/products`
- `GET | POST /api/offers` · `DELETE /api/offers/<id>`

## Orders, Payments, Returns & Purchase Orders
- `POST /api/orders/preview` — Server-side subtotal, discount, tax, and total preview.
- `POST /api/orders` — Atomic `place_order` RPC.
- `GET /api/orders` (`?status=`, `?payment_status=`, `?branch_id=`) · `GET /api/orders/<id>`
- `POST /api/orders/<id>/pay` — Atomic `pay_order` RPC (`CASH` | `CARD` | `UPI`).
- `POST /api/orders/<id>/cancel` — Atomic `cancel_order` RPC (restock + auto-refund).
- `GET /api/orders/<id>/invoice` — Structured invoice JSON.
- `GET /api/dues?branch_id=` — Unpaid `PLACED` orders.
- `POST /api/returns` — Atomic `process_return` RPC (`CUSTOMER` | `SUPPLIER`).
- `GET | POST /api/purchase-orders` · `POST /api/purchase-orders/<id>/receive|cancel` · `POST /api/purchase-orders/auto-draft`

## Reports & Dashboard (All `/reports/*` support `?format=csv`)
- `GET /api/dashboard?branch_id=`
- `GET /api/reports/sales?period=daily|monthly&from=&to=&branch_id=`
- `GET /api/reports/top-products` · `/api/reports/purchases` · `/api/reports/profit-loss` · `/api/reports/stock-summary` · `/api/reports/top-customers`

## AI Extension (`/api/ai/*`, gated by `ENABLE_AI=true`)
- `GET /api/ai/agents?branch_id=&survival_mode=true|false` — 5-Agent Command Center.
- `GET /api/ai/reorder-plan` · `POST /api/ai/reorder-plan/create-drafts`
- `GET /api/ai/slow-movers` · `GET /api/ai/anomalies` · `GET /api/ai/basket?prod_ids=1,2`
- `POST /api/ai/ask` — Read-only store assistant (`{ "question": "..." }`).
