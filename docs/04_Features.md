# 04. Core Features

1. **Multi-Branch Inventory & Low-Stock Alerts:**
   - Product CRUD with unique SKU, selling price, cost price, category, and reorder level.
   - Branch-wise stock tracking (`Main Store`, `City Center`) with global branch selector in the UI.
   - Real-time low-stock alerts (`quantity <= reorder_level`) across Dashboard, Products, and CLI.
2. **POS Billing & Server-Side Pricing:**
   - Live `/api/orders/preview` calculates line totals, applies the highest active discount offer per product, and computes 5% flat tax (`TAX_RATE=0.05`) using `Decimal`.
   - Supports immediate payment (`CASH`, `CARD`, `UPI`) or pay-later (`PLACED` / `PENDING` dues).
   - Generates structured JSON invoices and print-ready receipts (`window.print()` in React, formatted text receipt in CLI).
3. **Order Lifecycle & Stock Rollback:**
   - Full filtering by branch and status (`PLACED`, `COMPLETED`, `CANCELLED`).
   - Atomic order cancellation restores exact stock and triggers automatic `REFUNDED` status on paid orders.
4. **Suppliers, Purchase Orders & Returns:**
   - Manage suppliers, linked `supplier_products` (unit cost + lead time), and purchase orders (`DRAFT` → `RECEIVED` / `CANCELLED`).
   - One-click **Auto-Draft POs** groups low-stock items by lowest-cost preferred supplier.
   - Customer and Supplier returns update stock and audit logs atomically.
5. **Executive Dashboard & Reports (with CSV Export):**
   - Dashboard KPIs: Today's Sales, 30-Day Gross Profit & Margin %, Low-Stock Alerts, Pending Dues, 30-Day Revenue AreaChart, Category Donut Chart, Top 5 Products BarChart.
   - 6 downloadable `?format=csv` reports: Daily/Monthly Sales, Top Products, Supplier Purchases, Profit & Loss, Stock Summary, and Top Customers.
6. **Command-Line Interface (`backend/cli.py`):**
   - Stdlib `argparse` CLI covering branches, products, low-stock, customers, suppliers, POs, orders, returns, reports, and text receipt printing.
