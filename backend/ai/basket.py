"""Frequently bought together (association rules: support, confidence, lift)."""

from collections import Counter
from datetime import date, timedelta
import dao


def compute_basket_suggestions(
    baskets: list[set[int]], seed_ids: list[int], products_map: dict[int, dict], top_k: int = 5
) -> list[dict]:
    """Compute co-occurrence support, confidence, and lift for items not already in seed_ids."""
    n = len(baskets)
    if n == 0 or not seed_ids:
        return []
    seed_set = set(seed_ids)
    item_counts: Counter[int] = Counter()
    pair_counts: Counter[int] = Counter()
    seed_hits = 0

    for b in baskets:
        for pid in b:
            item_counts[pid] += 1
        if b & seed_set:
            seed_hits += 1
            for pid in b - seed_set:
                pair_counts[pid] += 1

    if seed_hits == 0:
        return []

    results = []
    for pid, co_count in pair_counts.items():
        support = co_count / n
        confidence = co_count / seed_hits
        prob_b = item_counts[pid] / n
        lift = confidence / prob_b if prob_b > 0 else 0.0
        if lift < 1.05:
            continue
        prod = products_map.get(pid, {})
        results.append({
            "prod_id": pid,
            "name": prod.get("name", f"Product {pid}"),
            "sku": prod.get("sku", ""),
            "price": prod.get("price", "0.00"),
            "support": round(support, 3),
            "confidence": round(confidence, 3),
            "lift": round(lift, 2),
            "reason": f"Bought together in {co_count}/{seed_hits} matching orders (lift {round(lift,2)}x)",
        })

    results.sort(key=lambda x: (x["lift"], x["confidence"]), reverse=True)
    return results[:top_k]


def suggest_for_cart(seed_ids: list[int]) -> list[dict]:
    """Fetch last 90 days of orders and suggest frequently bought together products."""
    if not seed_ids:
        return []
    today = date.today()
    start = (today - timedelta(days=89)).isoformat()
    orders = dao.list_orders_for_reports(start, today.isoformat())
    baskets = [
        {int(i["prod_id"]) for i in o.get("order_items", [])}
        for o in orders
        if len(o.get("order_items", [])) >= 2
    ]
    all_pids = {pid for b in baskets for pid in b}
    products_map = {int(p["prod_id"]): p for p in dao.get_products_by_ids(list(all_pids))}
    return compute_basket_suggestions(baskets, seed_ids, products_map)
