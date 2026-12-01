"""Seed realistic demo data (2 branches, 30 products, 5 suppliers, 25 customers, 90 days of orders)."""

import os
import random
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))
import dao

random.seed(42)


def seed():
    sb = dao._db()
    if sb.table("branches").select("branch_id").limit(1).execute().data:
        print("Database already seeded. Skipping.")
        return

    # 1. Branches
    branches = sb.table("branches").insert([
        {"name": "Main Store", "city": "Bengaluru"},
        {"name": "City Center", "city": "Mysuru"},
    ]).execute().data
    b1, b2 = branches[0]["branch_id"], branches[1]["branch_id"]

    # 2. Suppliers
    suppliers = sb.table("suppliers").insert([
        {"name": "Apex Tech Distributors", "phone": "9800011101", "email": "sales@apextech.in", "city": "Bengaluru"},
        {"name": "Metro Stationery Co", "phone": "9800011102", "email": "orders@metrostat.in", "city": "Chennai"},
        {"name": "FreshBrew Supplies", "phone": "9800011103", "email": "hello@freshbrew.in", "city": "Bengaluru"},
        {"name": "Prime Office Gear", "phone": "9800011104", "email": "info@primegear.in", "city": "Hyderabad"},
        {"name": "ValuePack Wholesale", "phone": "9800011105", "email": "supply@valuepack.in", "city": "Mysuru"},
    ]).execute().data

    # 3. 30 Products
    catalog = [
        ("Wireless Mouse", "EL-001", 799, 480, "Electronics", 12),
        ("Laptop Stand", "EL-002", 1299, 750, "Electronics", 10),
        ("USB-C Hub 6-in-1", "EL-003", 1499, 900, "Electronics", 10),
        ("HDMI 2.1 Cable", "EL-004", 499, 250, "Electronics", 15),
        ("Mechanical Keyboard", "EL-005", 2999, 1900, "Electronics", 8),
        ("Webcam 1080p", "EL-006", 2199, 1350, "Electronics", 8),
        ("Bluetooth Speaker", "EL-007", 1799, 1050, "Electronics", 10),
        ("Power Bank 10000mAh", "EL-008", 1199, 700, "Electronics", 12),
        ("Laptop Sleeve 15in", "AC-001", 699, 360, "Accessories", 10),
        ("Desk Mat XL", "AC-002", 599, 300, "Accessories", 10),
        ("Phone Tripod", "AC-003", 899, 450, "Accessories", 8),
        ("Cable Organizer", "AC-004", 249, 110, "Accessories", 15),
        ("Screen Cleaner Kit", "AC-005", 199, 85, "Accessories", 15),
        ("A4 Paper Ream 500", "ST-001", 320, 210, "Stationery", 20),
        ("Gel Pen Pack (10)", "ST-002", 150, 80, "Stationery", 25),
        ("Spiral Notebook A5", "ST-003", 120, 60, "Stationery", 20),
        ("Sticky Notes Cube", "ST-004", 95, 45, "Stationery", 20),
        ("Whiteboard Markers", "ST-005", 180, 95, "Stationery", 15),
        ("Desk Stapler Heavy", "ST-006", 350, 190, "Stationery", 10),
        ("File Folder Set", "ST-007", 240, 130, "Stationery", 15),
        ("Filter Coffee 250g", "BV-001", 280, 170, "Beverages", 15),
        ("Green Tea Box (25)", "BV-002", 210, 120, "Beverages", 15),
        ("Sparkling Water 6pk", "BV-003", 300, 180, "Beverages", 12),
        ("Cold Brew Can", "BV-004", 140, 80, "Beverages", 20),
        ("Roasted Almonds 200g", "SN-001", 360, 220, "Snacks", 12),
        ("Protein Bar", "SN-002", 110, 60, "Snacks", 20),
        ("Dark Chocolate 70%", "SN-003", 190, 105, "Snacks", 15),
        ("LED Desk Lamp", "HM-001", 1599, 950, "Home", 8),
        ("Thermal Flask 500ml", "HM-002", 799, 440, "Home", 10),
        ("Mini Desk Fan", "HM-003", 899, 500, "Home", 8),
    ]
    prod_rows = []
    for name, sku, price, cost, cat, rl in catalog:
        prod_rows.append({
            "name": name, "sku": sku,
            "price": f"{price:.2f}", "cost_price": f"{cost:.2f}",
            "stock_quantity": 0, "category": cat, "reorder_level": rl,
        })
    products = sb.table("products").insert(prod_rows).execute().data

    # 4. Branch stock (create a few low-stock items and 3 slow movers with high stock)
    stock_rows = []
    prod_totals = {}
    for idx, p in enumerate(products):
        pid = p["prod_id"]
        if idx in (0, 2, 4, 13):  # Low-stock / about to stock out
            q1, q2 = 4, 5
        elif idx in (10, 27, 29):  # Slow movers (high stock)
            q1, q2 = 140, 90
        else:
            q1, q2 = random.randint(25, 65), random.randint(20, 50)
        stock_rows.append({"branch_id": b1, "prod_id": pid, "quantity": q1})
        stock_rows.append({"branch_id": b2, "prod_id": pid, "quantity": q2})
        prod_totals[pid] = q1 + q2

    sb.table("branch_stock").insert(stock_rows).execute()
    for pid, tot in prod_totals.items():
        sb.table("products").update({"stock_quantity": tot}).eq("prod_id", pid).execute()

    # 5. Link supplier_products
    sp_rows = []
    for idx, p in enumerate(products):
        sup = suppliers[idx % len(suppliers)]
        sp_rows.append({
            "supplier_id": sup["supplier_id"],
            "prod_id": p["prod_id"],
            "unit_cost": p["cost_price"],
            "lead_time_days": random.choice([3, 5, 7, 10]),
        })
    sb.table("supplier_products").insert(sp_rows).execute()

    # 6. 25 Customers
    first_names = ["Aarav", "Diya", "Rohan", "Sneha", "Vikram", "Ananya", "Karan", "Meera", "Arjun", "Pooja",
                   "Nikhil", "Kavya", "Siddharth", "Neha", "Rahul", "Priya", "Aditya", "Riya", "Varun", "Isha",
                   "Tarun", "Nandini", "Manish", "Shreya", "Deepak"]
    cust_rows = [
        {"name": f"{fn} Sharma", "email": f"{fn.lower()}@example.com", "phone": f"98765{10000 + i}", "city": "Bengaluru" if i % 2 == 0 else "Mysuru"}
        for i, fn in enumerate(first_names)
    ]
    customers = sb.table("customers").insert(cust_rows).execute().data

    # 7. Active offers + 1 Received PO
    today = date.today()
    sb.table("discounts").insert([
        {"prod_id": products[0]["prod_id"], "discount_percent": "10.00", "start_date": (today - timedelta(days=5)).isoformat(), "end_date": (today + timedelta(days=15)).isoformat()},
        {"prod_id": products[20]["prod_id"], "discount_percent": "15.00", "start_date": (today - timedelta(days=2)).isoformat(), "end_date": (today + timedelta(days=10)).isoformat()},
    ]).execute()

    po = sb.table("purchase_orders").insert({
        "supplier_id": suppliers[0]["supplier_id"], "branch_id": b1, "status": "RECEIVED",
        "total_cost": "9600.00", "received_at": (datetime.now(timezone.utc) - timedelta(days=12)).isoformat(),
    }).execute().data[0]
    sb.table("purchase_order_items").insert([
        {"po_id": po["po_id"], "prod_id": products[0]["prod_id"], "quantity": 20, "unit_cost": "480.00"},
    ]).execute()

    # 8. 90 days of orders (seasonality + basket pairs + anomaly spike + 2 pending dues)
    orders_to_insert = []
    order_items_meta = []
    for day_offset in range(89, -1, -1):
        d = today - timedelta(days=day_offset)
        is_weekend = d.weekday() >= 5
        is_anomaly_day = (day_offset == 5)
        n_orders = 12 if is_anomaly_day else (random.randint(4, 6) if is_weekend else random.randint(1, 3))

        for _ in range(n_orders):
            cust = random.choice(customers)
            br = b1 if random.random() < 0.65 else b2
            # Exclude slow movers (10, 27, 29) from regular sales
            pool = [p for i, p in enumerate(products) if i not in (10, 27, 29)]
            chosen = random.sample(pool, k=random.randint(1, 3))
            # Force basket pairs often: Mouse (0) + Laptop Stand (1), USB-C Hub (2) + HDMI (3)
            if products[0] in chosen and products[1] not in chosen and random.random() < 0.75:
                chosen.append(products[1])
            if products[2] in chosen and products[3] not in chosen and random.random() < 0.75:
                chosen.append(products[3])

            sub = Decimal("0.00")
            items = []
            for p in chosen:
                qty = random.randint(4, 7) if is_anomaly_day else random.randint(1, 3)
                price = Decimal(str(p["price"]))
                sub += price * qty
                items.append({"prod_id": p["prod_id"], "quantity": qty, "price": p["price"], "unit_cost": p["cost_price"]})

            tax = (sub * Decimal("0.05")).quantize(Decimal("0.01"))
            tot = sub + tax
            ts = datetime(d.year, d.month, d.day, random.randint(10, 20), random.randint(0, 59), tzinfo=timezone.utc).isoformat()
            is_due = (day_offset <= 2 and len(orders_to_insert) % 5 == 0)
            orders_to_insert.append({
                "cust_id": cust["cust_id"], "branch_id": br, "order_date": ts,
                "status": "PLACED" if is_due else "COMPLETED",
                "subtotal": str(sub), "discount_total": "0.00", "tax_total": str(tax), "total_amount": str(tot),
                "payment_status": "PENDING" if is_due else "PAID",
            })
            order_items_meta.append((items, is_due, str(tot), ts))

    inserted_orders = sb.table("orders").insert(orders_to_insert).execute().data
    oi_rows, pay_rows = [], []
    for ord_row, (items, is_due, tot, ts) in zip(inserted_orders, order_items_meta):
        oid = ord_row["order_id"]
        for it in items:
            oi_rows.append({"order_id": oid, **it})
        pay_rows.append({
            "order_id": oid, "amount": tot,
            "method": None if is_due else random.choice(["CASH", "CARD", "UPI"]),
            "status": "PENDING" if is_due else "PAID",
            "payment_date": None if is_due else ts,
        })

    sb.table("order_items").insert(oi_rows).execute()
    sb.table("payments").insert(pay_rows).execute()

    # Large negative adjustment log for anomaly detection
    sb.table("inventory_logs").insert([
        {"prod_id": products[5]["prod_id"], "branch_id": b1, "change_quantity": -15, "action_type": "ADJUSTMENT", "note": "Damaged in transit"},
    ]).execute()

    print(f"Seeded: 2 branches, {len(products)} products, {len(suppliers)} suppliers, {len(customers)} customers, {len(inserted_orders)} orders.")


if __name__ == "__main__":
    seed()
