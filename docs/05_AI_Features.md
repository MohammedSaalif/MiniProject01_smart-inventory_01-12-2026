# 05. AI Features (Extension — Behind `ENABLE_AI`)

All AI features are built in **pure Python** (zero heavy ML frameworks), are **explainable** (showing the exact numbers behind every recommendation), and follow **human-in-the-loop** principles (no AI agent writes to the database without an explicit manager click). Setting `ENABLE_AI=false` disables `/api/ai/*` cleanly while all core features continue working.

## 5 Autonomous Agents (`backend/ai/agents.py`)
1. **Inventory Intelligence Agent (`backend/ai/forecast.py`):**
   - 14-day demand forecast using exponential smoothing (`α = 0.3`), day-of-week seasonality index (when ≥ 8 weeks of data), and an 80% confidence band (`± 1.28 * residual_std`).
   - Computes `days_of_cover`, estimated stock-out date, reorder point, and suggested order quantity.
   - **Backtests** on the last 14 days vs. a naive average baseline and reports MAE improvement %.
   - One-click **Create Draft POs** generates `DRAFT` purchase orders grouped by preferred supplier.
2. **Supplier Negotiation Agent:**
   - Groups urgent reorders by preferred supplier, estimates order value, sets a 5%–8% bulk discount target, and drafts a copy-ready negotiation email.
3. **Marketing Automation Agent:**
   - Targets slow-moving/high-cover items and generates ready-to-copy **Instagram captions** and **WhatsApp campaign messages**, plus a one-click **Launch Offer** action.
4. **Pricing Strategy Agent:**
   - Recommends dynamic stock-age discounts (`10%–35%`) while enforcing `suggested_price >= cost_price`, displaying `current_margin_pct → new_margin_pct`.
5. **Founder / CEO Dashboard Agent:**
   - Calculates a **Store Health Score (0–100)**, trapped cash in overstock, and pending dues, answering *"What should I focus on today?"* with prioritized actions.

## Survival Mode (Crisis Toggle)
Toggling **Survival Mode ON** (`?survival_mode=true`) switches the Command Center into **Cash-Recovery Mode**:
- Freezes non-essential reorders (only `< 7` days of cover, halved quantities).
- Boosts clearance discounts on slow movers (up to 35% while protecting cost floor).
- Elevates pending dues collection and dead-stock liquidation to `CRITICAL` priority.

## Supporting AI Modules
- **Sales & Stock Anomaly Detection (`backend/ai/anomaly.py`):** Trailing 28-day z-score (`|z| >= 3`) for sales spikes/drops + flags large negative stock adjustments (`<= -10` units).
- **POS Basket Recommender (`backend/ai/basket.py`):** 90-day co-occurrence support, confidence, and lift (`lift >= 1.05`) shown live in the POS cart.
- **Ask-Your-Store Assistant (`backend/ai/assistant.py`):** NVIDIA NIM (`nvidia/nemotron-3.5-bolt-e4b`) / Anthropic LLM with read-only tool whitelist, rate limiting, masked customer PII, and a **Data used** transparency panel.
