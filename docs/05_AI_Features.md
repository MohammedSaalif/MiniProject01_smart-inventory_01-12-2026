# 05. AI Features (Extension — Behind `ENABLE_AI`)

All AI features are **pure Python** (zero heavy ML frameworks), **explainable** (every output shows the numbers behind it), and **human-in-the-loop** (AI never mutates the database without an explicit manager click). Setting `ENABLE_AI=false` disables `/api/ai/*` cleanly while all core features continue working.

## 1. 5 Autonomous AI Agents (`backend/ai/agents.py`)

| # | Agent | Goal | Inputs Used | Outputs & Human-in-the-Loop Action |
|---|---|---|---|---|
| **1** | **Inventory Intelligence** | Prevent stockouts & detect overstock | 90-day daily sales, `branch_stock`, supplier lead time | 14-day exp. smoothing forecast (`α=0.3`), weekend vs. weekday seasonality %, 14-day backtest MAE, **Create Draft POs** button |
| **2** | **Supplier Negotiation** | Reduce restock procurement cost | Urgent stockout list + `supplier_products` costs | Groups items by preferred supplier, sets 5%–8% bulk discount target, generates copy-ready **Negotiation Email** |
| **3** | **Marketing Automation** | Clear slow movers & boost revenue | High days-of-cover items (`>= 45d`) | Generates ready-to-copy **Instagram Caption** + **WhatsApp Campaign**, plus one-click **Launch Offer** |
| **4** | **Pricing Strategy** | Optimize profit & liquidate dead stock | Stock age/cover + `price` + `cost_price` | Recommends `10%–35%` markdown while protecting `suggested_price >= cost_price`; shows `current_margin → new_margin` |
| **5** | **Founder / CEO Agent** | Daily executive focus & risk triage | Pending dues, stockouts, anomalies, trapped cash | **Store Health Score (0–100)** + prioritized *"What should I focus on today?"* briefing |

## 2. Survival Mode (Crisis Toggle) Behavior

| Dimension | Normal Mode (`survival_mode=false`) | Survival Mode (`survival_mode=true`) |
|---|---|---|
| **Reorder Threshold** | Reorder items with `< 14` days of cover | Freezes non-essential POs; only `< 7` days of cover at **50% qty** |
| **Pricing Discounts** | Standard stock-age markdown (`10%–30%`) | Cash-Recovery Liquidation (up to **35%**, floor = `cost_price`) |
| **CEO Briefing Priority** | Balanced growth & restock focus | `CRITICAL`: collect pending dues + liquidate trapped cash |
| **UI Visuals** | Executive blue command banner | Pulsing red **Crisis Mode** banner (`pulseGlow` CSS animation) |

## 3. Supporting AI Modules

| Module | File | Method / Algorithm | Output |
|---|---|---|---|
| **Anomaly Detection** | `backend/ai/anomaly.py` | Trailing 28-day z-score (`\|z\| >= 3`) + negative `ADJUSTMENT <= -10` | `SALES_SPIKE`, `SALES_DROP`, `LARGE_NEGATIVE_ADJUSTMENT` alerts |
| **POS Basket Recommender** | `backend/ai/basket.py` | 90-day co-occurrence Support, Confidence, Lift (`lift >= 1.05`) | Live *"Frequently Bought Together"* add-on buttons in POS |
| **Ask-Your-Store Assistant** | `backend/ai/assistant.py` | NVIDIA NIM (`nvidia/nemotron-3.5-bolt-e4b`) / Anthropic over 5 read-only tools | Natural-language answer + **Data used** panel (customer PII masked) |
