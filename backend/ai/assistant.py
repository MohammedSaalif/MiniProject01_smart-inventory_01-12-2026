"""Ask-your-store read-only LLM assistant (NVIDIA NIM / Anthropic) with masked PII and tool whitelist."""

import json
import time
import httpx
from config import ANTHROPIC_API_KEY, AppError, LLM_MODEL, NVIDIA_API_KEY
from ai import forecast as fc_svc
from services import inventory_service as inv_svc
from services import payment_service as pay_svc
from services import report_service as rep_svc

_RATE_LOG: list[float] = []
SYSTEM_PROMPT = (
    "You are a concise retail store analyst. Use the read-only tools provided "
    "to answer the manager's question accurately using real numbers."
)


def _check_rate_limit(max_per_min: int = 15) -> None:
    """Simple sliding-window rate limit."""
    now = time.time()
    _RATE_LOG[:] = [t for t in _RATE_LOG if now - t < 60]
    if len(_RATE_LOG) >= max_per_min:
        raise AppError("RATE_LIMITED", "Too many assistant requests. Please wait a moment.", 429)
    _RATE_LOG.append(now)


def _tool_low_stock() -> list[dict]:
    return [
        {"name": (r.get("products") or {}).get("name"), "qty": r["quantity"], "reorder": (r.get("products") or {}).get("reorder_level")}
        for r in inv_svc.get_low_stock()[:15]
    ]


def _tool_top_products() -> list[dict]:
    return rep_svc.top_products_report(limit=10)


def _tool_sales_summary() -> dict:
    return rep_svc.profit_loss_report()


def _tool_forecast() -> list[dict]:
    return [
        {"name": i["name"], "stock": i["current_stock"], "forecast_per_day": i["forecast_per_day"], "days_of_cover": i["days_of_cover"], "suggested_qty": i["suggested_qty"]}
        for i in fc_svc.get_reorder_plan()["items"][:10]
    ]


def _tool_dues() -> list[dict]:
    # Mask customer PII (never send name, email, or phone to LLM)
    return [
        {"order_id": d["order_id"], "customer": "Customer#" + str(d["cust_id"]), "total_amount": d["total_amount"], "order_date": str(d["order_date"])[:10]}
        for d in pay_svc.list_dues()[:15]
    ]


TOOLS_MAP = {
    "get_low_stock": ("Get products at or below reorder level", _tool_low_stock),
    "get_top_products": ("Get top-selling products by units and revenue", _tool_top_products),
    "get_sales_summary": ("Get overall sales, discounts, COGS, and gross profit", _tool_sales_summary),
    "get_forecast": ("Get 14-day demand forecast and days of cover", _tool_forecast),
    "get_pending_dues": ("Get unpaid PLACED orders (customer PII masked)", _tool_dues),
}


def _ask_nvidia(question: str) -> dict:
    """Call NVIDIA NIM OpenAI-compatible chat/completions with tool calling (max 4 calls)."""
    model = LLM_MODEL or "qwen/qwen3.5-122b-a10b"
    tools = [
        {"type": "function", "function": {"name": n, "description": desc, "parameters": {"type": "object", "properties": {}}}}
        for n, (desc, _) in TOOLS_MAP.items()
    ]
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    data_used = []

    for _ in range(4):
        resp = httpx.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {NVIDIA_API_KEY}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "tools": tools, "temperature": 0.2, "max_tokens": 700},
            timeout=30.0,
        )
        if resp.status_code == 400 and not data_used:
            # Fallback if the selected NIM model does not support OpenAI tool calling
            snapshot = {name: fn() for name, (_, fn) in TOOLS_MAP.items()}
            data_used = [{"tool": k, "output": v} for k, v in snapshot.items()]
            fallback_msgs = [
                {"role": "system", "content": SYSTEM_PROMPT + "\nStore data:\n" + json.dumps(snapshot, default=str)},
                {"role": "user", "content": question},
            ]
            resp = httpx.post(
                "https://integrate.api.nvidia.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {NVIDIA_API_KEY}", "Content-Type": "application/json"},
                json={"model": model, "messages": fallback_msgs, "temperature": 0.2, "max_tokens": 700},
                timeout=30.0,
            )
        if resp.status_code >= 400:
            raise AppError("LLM_ERROR", f"NVIDIA API error ({resp.status_code}): {resp.text[:200]}", 502)

        msg = resp.json()["choices"][0]["message"]
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            return {"configured": True, "answer": msg.get("content") or "", "data_used": data_used}

        messages.append(msg)
        for tc in tool_calls:
            name = tc["function"]["name"]
            fn = TOOLS_MAP.get(name, (None, lambda: {"error": "Unknown tool"}))[1]
            res = fn()
            data_used.append({"tool": name, "output": res})
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(res, default=str)})

    return {"configured": True, "answer": "Reached tool call limit; see data used below.", "data_used": data_used}


def _ask_anthropic(question: str) -> dict:
    """Call Anthropic Messages API with tool calling (max 4 calls)."""
    import anthropic
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    model = LLM_MODEL or "claude-3-5-haiku-latest"
    tools = [{"name": n, "description": desc, "input_schema": {"type": "object", "properties": {}}} for n, (desc, _) in TOOLS_MAP.items()]
    messages = [{"role": "user", "content": question}]
    data_used = []

    for _ in range(4):
        resp = client.messages.create(model=model, max_tokens=600, system=SYSTEM_PROMPT, tools=tools, messages=messages)
        tool_uses = [b for b in resp.content if b.type == "tool_use"]
        if not tool_uses:
            text = "\n".join(b.text for b in resp.content if b.type == "text")
            return {"configured": True, "answer": text, "data_used": data_used}

        messages.append({"role": "assistant", "content": resp.content})
        tool_results = []
        for tu in tool_uses:
            fn = TOOLS_MAP.get(tu.name, (None, lambda: {"error": "Unknown tool"}))[1]
            res = fn()
            data_used.append({"tool": tu.name, "output": res})
            tool_results.append({"type": "tool_result", "tool_use_id": tu.id, "content": str(res)})
        messages.append({"role": "user", "content": tool_results})

    return {"configured": True, "answer": "Reached tool call limit; see data used below.", "data_used": data_used}


def ask_store(question: str) -> dict:
    """Answer a manager question using whitelisted read-only tools."""
    q = (question or "").strip()
    if not q:
        raise AppError("VALIDATION_ERROR", "'question' is required.", 400)
    if not NVIDIA_API_KEY and not ANTHROPIC_API_KEY:
        return {
            "configured": False,
            "answer": "Assistant not configured (set NVIDIA_API_KEY or ANTHROPIC_API_KEY in backend/.env).",
            "data_used": [],
        }
    _check_rate_limit()
    return _ask_nvidia(q) if NVIDIA_API_KEY else _ask_anthropic(q)
