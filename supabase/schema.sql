-- Smart Inventory & Sales Management System
-- Phase 1: Schema, Indexes, Atomic RPC Functions, RLS & Revokes
-- Run this entire script once in the Supabase SQL Editor.

-- ============================================================================
-- 1. TABLES (Core Document Entities + Documented Feature Extensions)
-- ============================================================================

CREATE TABLE branches (
    branch_id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL
);

CREATE TABLE customers (
    cust_id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    city TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE products (
    prod_id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    sku TEXT NOT NULL UNIQUE,
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    cost_price NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (cost_price >= 0),
    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    category TEXT NOT NULL,
    reorder_level INTEGER NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE branch_stock (
    branch_id BIGINT NOT NULL REFERENCES branches(branch_id) ON DELETE CASCADE,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    PRIMARY KEY (branch_id, prod_id)
);

CREATE TABLE suppliers (
    supplier_id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    city TEXT
);

CREATE TABLE supplier_products (
    supplier_id BIGINT NOT NULL REFERENCES suppliers(supplier_id) ON DELETE CASCADE,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE CASCADE,
    unit_cost NUMERIC(12,2) NOT NULL CHECK (unit_cost >= 0),
    lead_time_days INTEGER NOT NULL DEFAULT 7 CHECK (lead_time_days >= 0),
    PRIMARY KEY (supplier_id, prod_id)
);

CREATE TABLE discounts (
    offer_id BIGSERIAL PRIMARY KEY,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE CASCADE,
    discount_percent NUMERIC(5,2) NOT NULL CHECK (discount_percent >= 0 AND discount_percent <= 100),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    CHECK (end_date >= start_date)
);

CREATE TABLE orders (
    order_id BIGSERIAL PRIMARY KEY,
    cust_id BIGINT NOT NULL REFERENCES customers(cust_id) ON DELETE RESTRICT,
    branch_id BIGINT NOT NULL REFERENCES branches(branch_id) ON DELETE RESTRICT,
    order_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL DEFAULT 'PLACED' CHECK (status IN ('PLACED', 'COMPLETED', 'CANCELLED')),
    subtotal NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    discount_total NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (discount_total >= 0),
    tax_total NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (tax_total >= 0),
    total_amount NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    payment_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (payment_status IN ('PENDING', 'PAID', 'REFUNDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE order_items (
    item_id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    unit_cost NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (unit_cost >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payments (
    payment_id BIGSERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    amount NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
    method TEXT CHECK (method IS NULL OR method IN ('CASH', 'CARD', 'UPI')),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PAID', 'REFUNDED')),
    payment_date TIMESTAMPTZ
);

CREATE TABLE inventory_logs (
    log_id BIGSERIAL PRIMARY KEY,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE CASCADE,
    branch_id BIGINT REFERENCES branches(branch_id) ON DELETE SET NULL,
    change_quantity INTEGER NOT NULL,
    action_type TEXT NOT NULL CHECK (action_type IN ('SALE', 'RESTOCK', 'ADJUSTMENT')),
    note TEXT,
    action_date TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE purchase_orders (
    po_id BIGSERIAL PRIMARY KEY,
    supplier_id BIGINT NOT NULL REFERENCES suppliers(supplier_id) ON DELETE RESTRICT,
    branch_id BIGINT NOT NULL REFERENCES branches(branch_id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'ORDERED', 'RECEIVED', 'CANCELLED')),
    total_cost NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    received_at TIMESTAMPTZ
);

CREATE TABLE purchase_order_items (
    po_item_id BIGSERIAL PRIMARY KEY,
    po_id BIGINT NOT NULL REFERENCES purchase_orders(po_id) ON DELETE CASCADE,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_cost NUMERIC(12,2) NOT NULL CHECK (unit_cost >= 0)
);

CREATE TABLE returns (
    return_id BIGSERIAL PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('CUSTOMER', 'SUPPLIER')),
    order_id BIGINT REFERENCES orders(order_id) ON DELETE RESTRICT,
    po_id BIGINT REFERENCES purchase_orders(po_id) ON DELETE RESTRICT,
    branch_id BIGINT NOT NULL REFERENCES branches(branch_id) ON DELETE RESTRICT,
    reason TEXT,
    refund_amount NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (refund_amount >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE return_items (
    return_id BIGINT NOT NULL REFERENCES returns(return_id) ON DELETE CASCADE,
    prod_id BIGINT NOT NULL REFERENCES products(prod_id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_amount NUMERIC(12,2) NOT NULL CHECK (unit_amount >= 0),
    PRIMARY KEY (return_id, prod_id)
);

-- ============================================================================
-- 2. INDEXES
-- ============================================================================

CREATE INDEX idx_branch_stock_prod ON branch_stock(prod_id);
CREATE INDEX idx_supplier_products_prod ON supplier_products(prod_id);
CREATE INDEX idx_discounts_prod ON discounts(prod_id);
CREATE INDEX idx_orders_cust ON orders(cust_id);
CREATE INDEX idx_orders_branch ON orders(branch_id);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_prod ON order_items(prod_id);
CREATE INDEX idx_inventory_logs_prod_date ON inventory_logs(prod_id, action_date);
CREATE INDEX idx_inventory_logs_branch ON inventory_logs(branch_id);
CREATE INDEX idx_po_supplier ON purchase_orders(supplier_id);
CREATE INDEX idx_po_branch ON purchase_orders(branch_id);
CREATE INDEX idx_po_items_po ON purchase_order_items(po_id);
CREATE INDEX idx_po_items_prod ON purchase_order_items(prod_id);
CREATE INDEX idx_returns_order ON returns(order_id);
CREATE INDEX idx_returns_po ON returns(po_id);
CREATE INDEX idx_returns_branch ON returns(branch_id);

-- ============================================================================
-- 3. ATOMIC RPC FUNCTIONS (SECURITY DEFINER, row locks in ascending prod_id)
-- ============================================================================

CREATE OR REPLACE FUNCTION place_order(
    p_cust_id BIGINT,
    p_branch_id BIGINT,
    p_items JSONB,
    p_subtotal NUMERIC(12,2),
    p_discount_total NUMERIC(12,2),
    p_tax_total NUMERIC(12,2),
    p_total NUMERIC(12,2)
)
RETURNS BIGINT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_order_id BIGINT;
    v_item RECORD;
    v_current_qty INTEGER;
BEGIN
    IF p_items IS NULL OR jsonb_array_length(p_items) = 0 THEN
        RAISE EXCEPTION 'EMPTY_ORDER_ITEMS';
    END IF;

    -- Lock branch_stock rows in ascending prod_id order to prevent deadlocks
    FOR v_item IN
        SELECT
            (elem->>'prod_id')::BIGINT AS prod_id,
            SUM((elem->>'quantity')::INTEGER)::INTEGER AS quantity
        FROM jsonb_array_elements(p_items) AS elem
        GROUP BY (elem->>'prod_id')::BIGINT
        ORDER BY (elem->>'prod_id')::BIGINT ASC
    LOOP
        IF v_item.quantity <= 0 THEN
            RAISE EXCEPTION 'INVALID_QUANTITY:%', v_item.prod_id;
        END IF;

        SELECT quantity INTO v_current_qty
        FROM branch_stock
        WHERE branch_id = p_branch_id AND prod_id = v_item.prod_id
        FOR UPDATE;

        IF v_current_qty IS NULL OR v_current_qty < v_item.quantity THEN
            RAISE EXCEPTION 'INSUFFICIENT_STOCK:%', v_item.prod_id;
        END IF;
    END LOOP;

    -- Insert order
    INSERT INTO orders (
        cust_id, branch_id, status, subtotal, discount_total, tax_total, total_amount, payment_status
    ) VALUES (
        p_cust_id, p_branch_id, 'PLACED', p_subtotal, p_discount_total, p_tax_total, p_total, 'PENDING'
    )
    RETURNING order_id INTO v_order_id;

    -- Insert pending payment row
    INSERT INTO payments (order_id, amount, method, status)
    VALUES (v_order_id, p_total, NULL, 'PENDING');

    -- Insert items, logs, and decrement stock
    FOR v_item IN
        SELECT
            (elem->>'prod_id')::BIGINT AS prod_id,
            (elem->>'quantity')::INTEGER AS quantity,
            (elem->>'price')::NUMERIC(12,2) AS price,
            COALESCE((elem->>'unit_cost')::NUMERIC(12,2), 0) AS unit_cost
        FROM jsonb_array_elements(p_items) AS elem
        ORDER BY (elem->>'prod_id')::BIGINT ASC
    LOOP
        INSERT INTO order_items (order_id, prod_id, quantity, price, unit_cost)
        VALUES (v_order_id, v_item.prod_id, v_item.quantity, v_item.price, v_item.unit_cost);

        UPDATE branch_stock
        SET quantity = quantity - v_item.quantity
        WHERE branch_id = p_branch_id AND prod_id = v_item.prod_id;

        UPDATE products
        SET stock_quantity = stock_quantity - v_item.quantity,
            updated_at = now()
        WHERE prod_id = v_item.prod_id;

        INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
        VALUES (v_item.prod_id, p_branch_id, -v_item.quantity, 'SALE', 'Order #' || v_order_id);
    END LOOP;

    RETURN v_order_id;
END;
$$;


CREATE OR REPLACE FUNCTION pay_order(
    p_order_id BIGINT,
    p_method TEXT
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_order RECORD;
BEGIN
    IF p_method NOT IN ('CASH', 'CARD', 'UPI') THEN
        RAISE EXCEPTION 'INVALID_PAYMENT_METHOD';
    END IF;

    SELECT * INTO v_order
    FROM orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'ORDER_NOT_FOUND:%', p_order_id;
    END IF;

    IF v_order.status = 'CANCELLED' THEN
        RAISE EXCEPTION 'ORDER_CANCELLED:%', p_order_id;
    END IF;

    IF v_order.payment_status = 'PAID' THEN
        RAISE EXCEPTION 'ORDER_ALREADY_PAID:%', p_order_id;
    END IF;

    UPDATE payments
    SET status = 'PAID',
        method = p_method,
        payment_date = now()
    WHERE order_id = p_order_id;

    UPDATE orders
    SET status = 'COMPLETED',
        payment_status = 'PAID',
        updated_at = now()
    WHERE order_id = p_order_id;
END;
$$;


CREATE OR REPLACE FUNCTION cancel_order(
    p_order_id BIGINT
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_order RECORD;
    v_item RECORD;
    v_new_payment_status TEXT;
BEGIN
    SELECT * INTO v_order
    FROM orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'ORDER_NOT_FOUND:%', p_order_id;
    END IF;

    IF v_order.status = 'CANCELLED' THEN
        RAISE EXCEPTION 'ORDER_ALREADY_CANCELLED:%', p_order_id;
    END IF;

    -- Restock in ascending prod_id order
    FOR v_item IN
        SELECT prod_id, SUM(quantity)::INTEGER AS quantity
        FROM order_items
        WHERE order_id = p_order_id
        GROUP BY prod_id
        ORDER BY prod_id ASC
    LOOP
        INSERT INTO branch_stock (branch_id, prod_id, quantity)
        VALUES (v_order.branch_id, v_item.prod_id, v_item.quantity)
        ON CONFLICT (branch_id, prod_id)
        DO UPDATE SET quantity = branch_stock.quantity + EXCLUDED.quantity;

        UPDATE products
        SET stock_quantity = stock_quantity + v_item.quantity,
            updated_at = now()
        WHERE prod_id = v_item.prod_id;

        INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
        VALUES (v_item.prod_id, v_order.branch_id, v_item.quantity, 'RESTOCK', 'Cancelled Order #' || p_order_id);
    END LOOP;

    IF v_order.payment_status = 'PAID' THEN
        v_new_payment_status := 'REFUNDED';
        UPDATE payments SET status = 'REFUNDED' WHERE order_id = p_order_id;
    ELSE
        v_new_payment_status := v_order.payment_status;
    END IF;

    UPDATE orders
    SET status = 'CANCELLED',
        payment_status = v_new_payment_status,
        updated_at = now()
    WHERE order_id = p_order_id;
END;
$$;


CREATE OR REPLACE FUNCTION receive_purchase_order(
    p_po_id BIGINT
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_po RECORD;
    v_item RECORD;
BEGIN
    SELECT * INTO v_po
    FROM purchase_orders
    WHERE po_id = p_po_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'PO_NOT_FOUND:%', p_po_id;
    END IF;

    IF v_po.status NOT IN ('DRAFT', 'ORDERED') THEN
        RAISE EXCEPTION 'PO_INVALID_STATUS:%', v_po.status;
    END IF;

    FOR v_item IN
        SELECT prod_id, SUM(quantity)::INTEGER AS quantity
        FROM purchase_order_items
        WHERE po_id = p_po_id
        GROUP BY prod_id
        ORDER BY prod_id ASC
    LOOP
        INSERT INTO branch_stock (branch_id, prod_id, quantity)
        VALUES (v_po.branch_id, v_item.prod_id, v_item.quantity)
        ON CONFLICT (branch_id, prod_id)
        DO UPDATE SET quantity = branch_stock.quantity + EXCLUDED.quantity;

        UPDATE products
        SET stock_quantity = stock_quantity + v_item.quantity,
            updated_at = now()
        WHERE prod_id = v_item.prod_id;

        INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
        VALUES (v_item.prod_id, v_po.branch_id, v_item.quantity, 'RESTOCK', 'Received PO #' || p_po_id);
    END LOOP;

    UPDATE purchase_orders
    SET status = 'RECEIVED',
        received_at = now()
    WHERE po_id = p_po_id;
END;
$$;


CREATE OR REPLACE FUNCTION process_return(
    p_kind TEXT,
    p_ref_id BIGINT,
    p_branch_id BIGINT,
    p_items JSONB,
    p_reason TEXT
)
RETURNS BIGINT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_return_id BIGINT;
    v_refund_amount NUMERIC(12,2) := 0;
    v_item RECORD;
    v_current_qty INTEGER;
BEGIN
    IF p_kind NOT IN ('CUSTOMER', 'SUPPLIER') THEN
        RAISE EXCEPTION 'INVALID_RETURN_KIND';
    END IF;

    IF p_items IS NULL OR jsonb_array_length(p_items) = 0 THEN
        RAISE EXCEPTION 'EMPTY_RETURN_ITEMS';
    END IF;

    SELECT COALESCE(SUM((elem->>'quantity')::INTEGER * (elem->>'unit_amount')::NUMERIC(12,2)), 0)
    INTO v_refund_amount
    FROM jsonb_array_elements(p_items) AS elem;

    INSERT INTO returns (
        kind,
        order_id,
        po_id,
        branch_id,
        reason,
        refund_amount
    ) VALUES (
        p_kind,
        CASE WHEN p_kind = 'CUSTOMER' THEN p_ref_id ELSE NULL END,
        CASE WHEN p_kind = 'SUPPLIER' THEN p_ref_id ELSE NULL END,
        p_branch_id,
        p_reason,
        v_refund_amount
    )
    RETURNING return_id INTO v_return_id;

    FOR v_item IN
        SELECT
            (elem->>'prod_id')::BIGINT AS prod_id,
            (elem->>'quantity')::INTEGER AS quantity,
            (elem->>'unit_amount')::NUMERIC(12,2) AS unit_amount
        FROM jsonb_array_elements(p_items) AS elem
        ORDER BY (elem->>'prod_id')::BIGINT ASC
    LOOP
        IF v_item.quantity <= 0 THEN
            RAISE EXCEPTION 'INVALID_QUANTITY:%', v_item.prod_id;
        END IF;

        INSERT INTO return_items (return_id, prod_id, quantity, unit_amount)
        VALUES (v_return_id, v_item.prod_id, v_item.quantity, v_item.unit_amount);

        IF p_kind = 'CUSTOMER' THEN
            INSERT INTO branch_stock (branch_id, prod_id, quantity)
            VALUES (p_branch_id, v_item.prod_id, v_item.quantity)
            ON CONFLICT (branch_id, prod_id)
            DO UPDATE SET quantity = branch_stock.quantity + EXCLUDED.quantity;

            UPDATE products
            SET stock_quantity = stock_quantity + v_item.quantity,
                updated_at = now()
            WHERE prod_id = v_item.prod_id;

            INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
            VALUES (v_item.prod_id, p_branch_id, v_item.quantity, 'RESTOCK', 'Customer Return #' || v_return_id);
        ELSE
            SELECT quantity INTO v_current_qty
            FROM branch_stock
            WHERE branch_id = p_branch_id AND prod_id = v_item.prod_id
            FOR UPDATE;

            IF v_current_qty IS NULL OR v_current_qty < v_item.quantity THEN
                RAISE EXCEPTION 'INSUFFICIENT_STOCK:%', v_item.prod_id;
            END IF;

            UPDATE branch_stock
            SET quantity = quantity - v_item.quantity
            WHERE branch_id = p_branch_id AND prod_id = v_item.prod_id;

            UPDATE products
            SET stock_quantity = stock_quantity - v_item.quantity,
                updated_at = now()
            WHERE prod_id = v_item.prod_id;

            INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
            VALUES (v_item.prod_id, p_branch_id, -v_item.quantity, 'ADJUSTMENT', 'Supplier Return #' || v_return_id);
        END IF;
    END LOOP;

    RETURN v_return_id;
END;
$$;


CREATE OR REPLACE FUNCTION adjust_stock(
    p_prod_id BIGINT,
    p_branch_id BIGINT,
    p_change INTEGER,
    p_note TEXT DEFAULT ''
)
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_current_qty INTEGER;
    v_new_qty INTEGER;
BEGIN
    SELECT quantity INTO v_current_qty
    FROM branch_stock
    WHERE branch_id = p_branch_id AND prod_id = p_prod_id
    FOR UPDATE;

    IF v_current_qty IS NULL THEN
        v_current_qty := 0;
    END IF;

    v_new_qty := v_current_qty + p_change;
    IF v_new_qty < 0 THEN
        RAISE EXCEPTION 'INSUFFICIENT_STOCK:%', p_prod_id;
    END IF;

    INSERT INTO branch_stock (branch_id, prod_id, quantity)
    VALUES (p_branch_id, p_prod_id, v_new_qty)
    ON CONFLICT (branch_id, prod_id)
    DO UPDATE SET quantity = v_new_qty;

    UPDATE products
    SET stock_quantity = stock_quantity + p_change,
        updated_at = now()
    WHERE prod_id = p_prod_id;

    INSERT INTO inventory_logs (prod_id, branch_id, change_quantity, action_type, note)
    VALUES (p_prod_id, p_branch_id, p_change, 'ADJUSTMENT', NULLIF(p_note, ''));

    RETURN v_new_qty;
END;
$$;

-- ============================================================================
-- 4. ROW LEVEL SECURITY (RLS) & FUNCTION ACCESS REVOCATION
-- ============================================================================
-- Only the Flask backend using service_role key can read/write data.

ALTER TABLE branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE branch_stock ENABLE ROW LEVEL SECURITY;
ALTER TABLE suppliers ENABLE ROW LEVEL SECURITY;
ALTER TABLE supplier_products ENABLE ROW LEVEL SECURITY;
ALTER TABLE discounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE purchase_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE purchase_order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE returns ENABLE ROW LEVEL SECURITY;
ALTER TABLE return_items ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON FUNCTION place_order(BIGINT, BIGINT, JSONB, NUMERIC, NUMERIC, NUMERIC, NUMERIC) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION pay_order(BIGINT, TEXT) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION cancel_order(BIGINT) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION receive_purchase_order(BIGINT) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION process_return(TEXT, BIGINT, BIGINT, JSONB, TEXT) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION adjust_stock(BIGINT, BIGINT, INTEGER, TEXT) FROM public, anon, authenticated;

GRANT EXECUTE ON FUNCTION place_order(BIGINT, BIGINT, JSONB, NUMERIC, NUMERIC, NUMERIC, NUMERIC) TO service_role;
GRANT EXECUTE ON FUNCTION pay_order(BIGINT, TEXT) TO service_role;
GRANT EXECUTE ON FUNCTION cancel_order(BIGINT) TO service_role;
GRANT EXECUTE ON FUNCTION receive_purchase_order(BIGINT) TO service_role;
GRANT EXECUTE ON FUNCTION process_return(TEXT, BIGINT, BIGINT, JSONB, TEXT) TO service_role;
GRANT EXECUTE ON FUNCTION adjust_stock(BIGINT, BIGINT, INTEGER, TEXT) TO service_role;

GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO service_role;
