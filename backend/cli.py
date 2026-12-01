"""Command-line interface for Smart Inventory & Sales Management (stdlib only)."""

import argparse
import json
import sys
from config import AppError
from services import inventory_service as inv_svc
from services import order_service as ord_svc
from services import payment_service as pay_svc
from services import report_service as rep_svc


def _parse_items(raw: list[str]) -> list[dict]:
    """Parse 'prod_id:qty' arguments into item dicts."""
    items = []
    for token in raw:
        parts = token.split(":")
        if len(parts) != 2:
            raise AppError("VALIDATION_ERROR", f"Invalid item '{token}'. Use prod_id:qty.", 400)
        items.append({"prod_id": int(parts[0]), "quantity": int(parts[1])})
    return items


def _print_json(data) -> None:
    """Pretty-print data as JSON."""
    print(json.dumps(data, indent=2, default=str))


def _print_receipt(inv: dict) -> None:
    """Print a formatted text receipt for an order invoice."""
    cust = inv.get("customer") or {}
    branch = inv.get("branch") or {}
    pay = inv.get("payment") or {}
    print("=" * 48)
    print(f"INVOICE {inv['invoice_number']}   [{inv['status']} / {inv['payment_status']}]")
    print(f"Date: {inv['order_date']}  |  Branch: {branch.get('name', '-')}")
    print(f"Customer: {cust.get('name', '-')} ({cust.get('phone', '-')})")
    print("-" * 48)
    for it in inv.get("items", []):
        name = (it.get("products") or {}).get("name", f"Prod #{it['prod_id']}")
        print(f"{name:<26} x{it['quantity']:<4} @ {it['price']}")
    print("-" * 48)
    print(f"Subtotal : {inv['subtotal']:>10}")
    print(f"Discount : {inv['discount_total']:>10}")
    print(f"Tax      : {inv['tax_total']:>10}")
    print(f"TOTAL    : {inv['total_amount']:>10}")
    if pay:
        print(f"Payment  : {pay.get('method') or '-'} ({pay.get('status')})")
    print("=" * 48)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for all core operations."""
    p = argparse.ArgumentParser(prog="smart-inventory", description="Smart Inventory & Sales CLI")
    sub = p.add_subparsers(dest="group", required=True)

    # Branch
    br = sub.add_parser("branch", help="Manage branches").add_subparsers(dest="cmd", required=True)
    br.add_parser("list")
    br_add = br.add_parser("add")
    br_add.add_argument("--name", required=True)
    br_add.add_argument("--city", required=True)

    # Product
    pr = sub.add_parser("product", help="Manage products").add_subparsers(dest="cmd", required=True)
    pr_list = pr.add_parser("list")
    pr_list.add_argument("--q")
    pr_list.add_argument("--category")
    pr_add = pr.add_parser("add")
    pr_add.add_argument("--name", required=True)
    pr_add.add_argument("--sku", required=True)
    pr_add.add_argument("--price", required=True)
    pr_add.add_argument("--cost", default="0")
    pr_add.add_argument("--category", required=True)
    pr_add.add_argument("--reorder-level", type=int, default=10)
    pr_upd = pr.add_parser("update")
    pr_upd.add_argument("prod_id", type=int)
    pr_upd.add_argument("--name")
    pr_upd.add_argument("--price")
    pr_upd.add_argument("--reorder-level", type=int)
    pr_del = pr.add_parser("delete")
    pr_del.add_argument("prod_id", type=int)
    pr_low = pr.add_parser("low-stock")
    pr_low.add_argument("--branch-id", type=int)

    # Customer
    cu = sub.add_parser("customer", help="Manage customers").add_subparsers(dest="cmd", required=True)
    cu_list = cu.add_parser("list")
    cu_list.add_argument("--q")
    cu_add = cu.add_parser("add")
    cu_add.add_argument("--name", required=True)
    cu_add.add_argument("--email", default="")
    cu_add.add_argument("--phone", default="")
    cu_add.add_argument("--city", default="")

    # Supplier
    su = sub.add_parser("supplier", help="Manage suppliers").add_subparsers(dest="cmd", required=True)
    su.add_parser("list")
    su_add = su.add_parser("add")
    su_add.add_argument("--name", required=True)
    su_add.add_argument("--phone", default="")
    su_add.add_argument("--email", default="")
    su_add.add_argument("--city", default="")

    # Purchase orders
    po = sub.add_parser("po", help="Manage purchase orders").add_subparsers(dest="cmd", required=True)
    po_list = po.add_parser("list")
    po_list.add_argument("--branch-id", type=int)
    po_cr = po.add_parser("create")
    po_cr.add_argument("--supplier-id", type=int, required=True)
    po_cr.add_argument("--branch-id", type=int, required=True)
    po_cr.add_argument("--items", nargs="+", required=True, help="prod_id:qty")
    po_rc = po.add_parser("receive")
    po_rc.add_argument("po_id", type=int)

    # Orders
    od = sub.add_parser("order", help="Manage orders").add_subparsers(dest="cmd", required=True)
    od_pl = od.add_parser("place")
    od_pl.add_argument("--cust-id", type=int, required=True)
    od_pl.add_argument("--branch-id", type=int, required=True)
    od_pl.add_argument("--items", nargs="+", required=True, help="prod_id:qty")
    od_ca = od.add_parser("cancel")
    od_ca.add_argument("order_id", type=int)
    od_pa = od.add_parser("pay")
    od_pa.add_argument("order_id", type=int)
    od_pa.add_argument("--method", required=True, choices=["CASH", "CARD", "UPI"])
    od_in = od.add_parser("invoice")
    od_in.add_argument("order_id", type=int)

    # Returns
    rt = sub.add_parser("return", help="Process returns").add_subparsers(dest="cmd", required=True)
    rt_cr = rt.add_parser("create")
    rt_cr.add_argument("--kind", required=True, choices=["CUSTOMER", "SUPPLIER"])
    rt_cr.add_argument("--ref-id", type=int, required=True)
    rt_cr.add_argument("--branch-id", type=int, required=True)
    rt_cr.add_argument("--items", nargs="+", required=True, help="prod_id:qty")
    rt_cr.add_argument("--reason", default="")

    # Reports
    rp = sub.add_parser("report", help="Generate reports").add_subparsers(dest="cmd", required=True)
    rp_sa = rp.add_parser("sales")
    rp_sa.add_argument("--period", default="daily", choices=["daily", "monthly"])
    rp_sa.add_argument("--from", dest="date_from")
    rp_sa.add_argument("--to", dest="date_to")
    rp_sa.add_argument("--branch-id", type=int)
    rp_tp = rp.add_parser("top-products")
    rp_tp.add_argument("--limit", type=int, default=10)
    rp_pl = rp.add_parser("profit-loss")
    rp_pl.add_argument("--from", dest="date_from")
    rp_pl.add_argument("--to", dest="date_to")
    rp_pl.add_argument("--branch-id", type=int)

    return p


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    try:
        if args.group == "branch":
            _print_json(inv_svc.list_branches() if args.cmd == "list" else inv_svc.create_branch({"name": args.name, "city": args.city}))
        elif args.group == "product":
            if args.cmd == "list":
                _print_json(inv_svc.list_products(args.q, args.category))
            elif args.cmd == "add":
                _print_json(inv_svc.create_product({"name": args.name, "sku": args.sku, "price": args.price, "cost_price": args.cost, "category": args.category, "reorder_level": args.reorder_level}))
            elif args.cmd == "update":
                payload = {k: v for k, v in {"name": args.name, "price": args.price, "reorder_level": args.reorder_level}.items() if v is not None}
                _print_json(inv_svc.update_product(args.prod_id, payload))
            elif args.cmd == "delete":
                inv_svc.delete_product(args.prod_id)
                _print_json({"deleted": True})
            elif args.cmd == "low-stock":
                _print_json(inv_svc.get_low_stock(args.branch_id))
        elif args.group == "customer":
            if args.cmd == "list":
                _print_json(inv_svc.list_customers(args.q))
            else:
                _print_json(inv_svc.create_customer({"name": args.name, "email": args.email, "phone": args.phone, "city": args.city}))
        elif args.group == "supplier":
            if args.cmd == "list":
                _print_json(inv_svc.list_suppliers())
            else:
                _print_json(inv_svc.create_supplier({"name": args.name, "phone": args.phone, "email": args.email, "city": args.city}))
        elif args.group == "po":
            if args.cmd == "list":
                _print_json(ord_svc.list_purchase_orders(branch_id=args.branch_id))
            elif args.cmd == "create":
                _print_json(ord_svc.create_purchase_order({"supplier_id": args.supplier_id, "branch_id": args.branch_id, "items": _parse_items(args.items)}))
            elif args.cmd == "receive":
                _print_json(ord_svc.receive_purchase_order(args.po_id))
        elif args.group == "order":
            if args.cmd == "place":
                _print_json(ord_svc.place_order({"cust_id": args.cust_id, "branch_id": args.branch_id, "items": _parse_items(args.items)}))
            elif args.cmd == "cancel":
                _print_json(ord_svc.cancel_order(args.order_id))
            elif args.cmd == "pay":
                _print_json(pay_svc.pay_order(args.order_id, {"method": args.method}))
            elif args.cmd == "invoice":
                _print_receipt(ord_svc.get_invoice(args.order_id))
        elif args.group == "return":
            _print_json(ord_svc.process_return({"kind": args.kind, "ref_id": args.ref_id, "branch_id": args.branch_id, "items": _parse_items(args.items), "reason": args.reason}))
        elif args.group == "report":
            if args.cmd == "sales":
                _print_json(rep_svc.sales_report(args.period, args.date_from, args.date_to, args.branch_id))
            elif args.cmd == "top-products":
                _print_json(rep_svc.top_products_report(limit=args.limit))
            elif args.cmd == "profit-loss":
                _print_json(rep_svc.profit_loss_report(args.date_from, args.date_to, args.branch_id))
        return 0
    except AppError as e:
        print(f"Error [{e.code}]: {e.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
