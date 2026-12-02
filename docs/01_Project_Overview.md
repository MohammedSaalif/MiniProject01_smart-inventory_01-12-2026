# 01. Project Overview

## Problem Statement
Small and medium retail stores often track products, stock levels, supplier purchases, customer orders, and pending dues across disconnected spreadsheets or manual ledgers. This leads to stockouts on fast-moving items, dead stock tying up working capital, pricing errors, and race conditions when multiple orders update stock concurrently.

## Solution
The **Smart Inventory & Sales Management System** centralizes products, multi-branch stock, suppliers, purchase orders, customers, POS billing, returns, payments, and business reporting into a single reliable platform.

## Actors
- **Customer:** Places orders, pays via Cash/Card/UPI, or cancels/returns orders.
- **StoreManager:** Manages products, branch stock, suppliers, purchase orders, offers, reports, and reviews AI recommendations.

## Scope & Extensions Disclosure
- **Documented Core (100% Complete):** All core entities, business rules, atomic stock/order/payment/return workflows, reports, and a full stdlib **CLI** (`backend/cli.py`). All core features work independently with `ENABLE_AI=false`.
- **Optional Extensions (Aligned with Future Enhancements):**
  - **React Web UI** (`frontend/`) with Executive Dashboard, POS, Print Invoices, and Branch Selector.
  - **5-Agent AI Command Center** (`backend/ai/`) with demand forecasting, dynamic pricing, supplier negotiation drafts, marketing copy, and Survival Mode.
- **Out of Scope (Excluded):** Multi-organization tenancy, GST tax filing, payroll/HR, manufacturing, and mobile apps.
