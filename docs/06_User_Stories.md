# 06. User Stories

| ID | Actor | User Story | Acceptance Criteria |
|---|---|---|---|
| **US-01** | StoreManager | Add, update, and delete products with SKU and reorder levels | Unique SKU enforced; changes persist in `products` table |
| **US-02** | StoreManager | View branch-wise stock and receive low-stock alerts | Branch selector filters stock; items with `qty <= reorder_level` flagged red |
| **US-03** | StoreManager | Bill customers in POS with automatic offers & tax, and print receipt | `/orders/preview` computes totals server-side; printable invoice modal opens |
| **US-04** | StoreManager | Cancel an order and have stock restored atomically | `cancel_order` RPC restores exact `branch_stock` + `products` and auto-refunds if `PAID` |
| **US-05** | StoreManager | Auto-draft purchase orders from low stock and receive deliveries | `/purchase-orders/auto-draft` groups by supplier; `receive` increments stock |
| **US-06** | StoreManager | Process customer and supplier returns | `process_return` RPC restocks customer returns and deducts supplier returns |
| **US-07** | StoreManager | View sales, P&L, top products, and export reports to CSV | All 6 reports render in UI and download valid `.csv` via `?format=csv` |
| **US-08** | StoreManager | Use the 5-Agent AI Command Center & Survival Mode toggle | All 5 agents + Survival Mode load; `ENABLE_AI=false` disables `/api/ai/*` cleanly |
| **US-09** | StoreManager | Operate core inventory, orders, and reports from the terminal CLI | `backend/cli.py` executes subcommands using the same backend services |
| **US-10** | Customer | Pay via Cash, Card, or UPI (or pay dues later) with accurate totals | `pay_order` RPC updates payment to `PAID` and order to `COMPLETED` |
