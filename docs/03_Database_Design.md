# 03. Database Design

## 1. Visual Entity-Relationship Map

```text
  [branches] ----1:N---- [branch_stock] ----N:1---- [products]
      |                                                 |
     1:N                                               1:N
      v                                                 v
   [orders] <---1:1---> [payments]               [discounts / inventory_logs]
      |
     1:N
      v
 [order_items] ----N:1---- [products] <---N:M---> [suppliers] (via supplier_products)
      |                                               |
      +---> [returns / return_items] <----------------+ (via purchase_orders)
```

<details>
<summary>Mermaid ER Diagram (renders automatically on GitHub)</summary>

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

</details>

## 2. Schema Reference (15 Tables)

| Table | Primary Key | Key Columns | Purpose & Constraints |
|---|---|---|---|
| `branches` | `branch_id` | `name` (unique), `city` | Store locations (`Main Store`, `City Center`) |
| `customers` | `cust_id` | `name`, `email` (unique), `phone`, `city` | Customer directory & order history |
| `products` | `prod_id` | `name`, `sku` (unique), `price`, `cost_price`, `stock_quantity`, `category`, `reorder_level` | Master catalog (`price >= 0`, `stock >= 0`) |
| `branch_stock` | `(branch_id, prod_id)` | `quantity` | Per-branch real-time stock (`quantity >= 0`) |
| `suppliers` | `supplier_id` | `name`, `phone`, `email`, `city` | Vendor directory |
| `supplier_products` | `(supplier_id, prod_id)` | `unit_cost`, `lead_time_days` | Vendor pricing & delivery lead time |
| `discounts` | `offer_id` | `prod_id`, `discount_percent`, `start_date`, `end_date` | Promotional offers (`0–100%`, `end >= start`) |
| `orders` | `order_id` | `cust_id`, `branch_id`, `status`, `subtotal`, `discount_total`, `tax_total`, `total_amount`, `payment_status` | `PLACED` / `COMPLETED` / `CANCELLED` |
| `order_items` | `item_id` | `order_id`, `prod_id`, `quantity`, `price`, `unit_cost` | Freezes `unit_cost` at sale for accurate P&L |
| `payments` | `payment_id` | `order_id` (unique), `amount`, `method`, `status` | `CASH` / `CARD` / `UPI`; `PENDING` / `PAID` / `REFUNDED` |
| `inventory_logs` | `log_id` | `prod_id`, `branch_id`, `change_quantity`, `action_type`, `note` | Audit trail (`SALE`, `RESTOCK`, `ADJUSTMENT`) |
| `purchase_orders` | `po_id` | `supplier_id`, `branch_id`, `status`, `total_cost` | `DRAFT` / `ORDERED` / `RECEIVED` / `CANCELLED` |
| `purchase_order_items` | `po_item_id` | `po_id`, `prod_id`, `quantity`, `unit_cost` | Line items for supplier restocking |
| `returns` | `return_id` | `kind`, `order_id`, `po_id`, `branch_id`, `reason`, `refund_amount` | `CUSTOMER` or `SUPPLIER` returns |
| `return_items` | `(return_id, prod_id)` | `quantity`, `unit_amount` | Returned item quantities & amounts |

## 3. Atomic PostgreSQL RPC Functions (6 Total)

| RPC Function | Concurrency & Locking | Atomic Actions Performed |
|---|---|---|
| `place_order` | `FOR UPDATE` on `branch_stock` (ascending `prod_id`) | Checks stock (`INSUFFICIENT_STOCK`), inserts order + items + pending payment + `SALE` logs, decrements stock |
| `pay_order` | `FOR UPDATE` on `orders` | Validates method (`CASH`/`CARD`/`UPI`), marks payment `PAID`, marks order `COMPLETED` |
| `cancel_order` | `FOR UPDATE` on `orders` + ascending restock | Restocks `branch_stock` & `products`, writes `RESTOCK` logs, marks `CANCELLED`, auto-refunds if `PAID` |
| `receive_purchase_order` | `FOR UPDATE` on `purchase_orders` | Upserts `branch_stock`, increments `products.stock_quantity`, writes `RESTOCK` logs, sets `RECEIVED` |
| `process_return` | `FOR UPDATE` on `branch_stock` (supplier returns) | Creates return rows; `CUSTOMER` restocks + refunds, `SUPPLIER` deducts stock + logs `ADJUSTMENT` |
| `adjust_stock` | `FOR UPDATE` on `branch_stock` | Applies delta (`new_qty >= 0` enforced), updates `products`, logs `ADJUSTMENT` |

## 4. Security Controls
- **RLS Enabled:** `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` on all 15 tables with **zero public policies**.
- **Privilege Revocation:** `REVOKE ALL ON FUNCTION ... FROM public, anon, authenticated` on all 6 RPCs; granted only to `service_role`.
