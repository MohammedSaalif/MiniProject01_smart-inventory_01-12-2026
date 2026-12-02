# 04. Core Features

## 1. Feature Matrix

| Module | Capabilities | Key Business Rules | Files |
|---|---|---|---|
| **Products & Stock** | CRUD, SKU search, branch-wise stock, manual adjustments, low-stock alerts | Unique SKU; stock cannot go negative; low-stock triggers when `qty <= reorder_level` | `inventory_service.py`, `Products.jsx` |
| **POS & Billing** | Customer select, product search, cart, live totals preview, pay now/later, print invoice | Never trusts client prices; picks **highest active offer**; flat 5% tax (`Decimal`) | `order_service.py`, `POS.jsx` |
| **Orders & Dues** | Filter by status/branch, pay pending dues, cancel order, print invoice | Cancelling restores exact stock & auto-refunds `PAID` orders; dues = `PLACED` + `PENDING` | `payment_service.py`, `Orders.jsx` |
| **Suppliers & POs** | Supplier CRUD, product-cost linking, PO create/receive/cancel, **Auto-Draft POs** | Auto-draft groups low-stock items by lowest-cost preferred supplier | `order_service.py`, `Suppliers.jsx` |
| **Returns** | Customer returns (restock + refund) & Supplier returns (stock deduction) | Resolves unit prices from original order/PO in DB | `order_service.py`, `schema.sql` |
| **Dashboard & Reports** | 4 KPI cards, 30-day AreaChart, Category Donut, Top 5 BarChart, 6 CSV reports | P&L uses frozen `order_items.unit_cost`; `?format=csv` on all 6 reports | `report_service.py`, `Dashboard.jsx`, `Reports.jsx` |
| **CLI (Core)** | Subcommands for branches, products, customers, suppliers, POs, orders, returns, reports, receipt | Stdlib `argparse` only; calls the exact same services as Flask routes | `backend/cli.py` |

## 2. Pricing & Tax Formula (Server-Side)

| Step | Formula | Example (`price=100`, `qty=2`, `offer=10%`, `tax=5%`) |
|---|---|---|
| **1. Line Subtotal** | `price × quantity` | `100.00 × 2 = 200.00` |
| **2. Active Offer** | `MAX(discount_percent)` where `today BETWEEN start_date AND end_date` | `10% → 20.00` discount |
| **3. Tax** | `(subtotal − discount_total) × TAX_RATE` | `(200.00 − 20.00) × 0.05 = 9.00` |
| **4. Final Total** | `subtotal − discount_total + tax_total` | `180.00 + 9.00 = ₹189.00` |
