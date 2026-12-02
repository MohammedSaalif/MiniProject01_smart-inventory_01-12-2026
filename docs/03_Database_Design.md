# 03. Database Design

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

## Tables (15 Total)
- **Core Tables:** `customers`, `products`, `orders`, `order_items`, `payments`, `inventory_logs`, `discounts`.
- **Feature-Extension Tables:** `branches`, `branch_stock`, `suppliers`, `supplier_products`, `purchase_orders`, `purchase_order_items`, `returns`, `return_items`.
- **Precision & Integrity:** Money uses `NUMERIC(12,2)` in Postgres and `Decimal` in Python; `order_items.unit_cost` freezes cost at sale time for accurate Profit & Loss reporting; `CHECK` constraints enforce `stock >= 0`, `quantity > 0`, and `discount_percent` `0–100`.

## Atomic RPC Functions (6 Total)
1. `place_order(...)` — locks `branch_stock` rows in ascending `prod_id` order, validates stock (`INSUFFICIENT_STOCK:<prod_id>`), inserts order (`PLACED`), items, pending payment, `SALE` logs, and decrements stock.
2. `pay_order(p_order_id, p_method)` — marks payment `PAID` (`CASH`/`CARD`/`UPI`) and order `COMPLETED`.
3. `cancel_order(p_order_id)` — restocks `branch_stock` + `products`, writes `RESTOCK` logs, marks order `CANCELLED`, and auto-refunds if `PAID`.
4. `receive_purchase_order(p_po_id)` — marks PO `RECEIVED`, increments stock, writes `RESTOCK` logs.
5. `process_return(...)` — handles `CUSTOMER` (restock + refund) and `SUPPLIER` (stock deduction) returns atomically.
6. `adjust_stock(...)` — manual stock adjustment with `ADJUSTMENT` audit log (blocks negative stock).
