# 01. Project Overview

## 1. Problem & Solution

| Aspect | Traditional / Manual Retail | Smart Inventory & Sales System |
|---|---|---|
| **Stock Tracking** | Spreadsheets per branch; frequent stockouts & dead stock | Real-time branch-wise stock with low-stock alerts (`qty <= reorder_level`) |
| **Order Concurrency** | Race conditions oversell last unit | PostgreSQL `FOR UPDATE` row locks prevent overselling & deadlocks |
| **Pricing & Discounts** | Manual calculation errors at counter | Server-side `Decimal` pricing, highest active offer, and flat 5% tax |
| **Analytics & Decisions** | End-of-month manual tallying | Live P&L, CSV reports, 5 AI Agents, and **Survival Mode** crisis triage |

## 2. System Actors

| Actor | Responsibilities | Interfaces Used |
|---|---|---|
| **StoreManager** | Manage products, stock, suppliers, purchase orders, offers, reports, and AI insights | React Web UI + Python CLI |
| **Customer** | Place orders, pay via `CASH` / `CARD` / `UPI`, cancel or return items, receive invoices | POS / Orders (via StoreManager or CLI) |

## 3. Scope & Extensions Disclosure

| Category | Included Components | Status |
|---|---|---|
| **Documented Core (Required)** | Products, Customers, Orders, Payments, Discounts, Inventory Logs, Reports, **CLI (`backend/cli.py`)** | 100% Complete (works with `ENABLE_AI=false`) |
| **Documented Feature Extensions** | Multi-branch stock (`branches`, `branch_stock`), Suppliers & POs, Customer/Supplier Returns | 100% Complete |
| **Optional UI & AI Extensions** | React + Vite Web Dashboard & POS (`frontend/`), 5-Agent AI Command Center (`backend/ai/`) | 100% Complete (clearly separated) |
| **Excluded (Out of Scope)** | Multi-organization tenancy, GST filing/accounting, HR/payroll, manufacturing, mobile app | Not built (per spec) |

## 4. Technology Stack

| Layer | Technology | Purpose | Why Chosen |
|---|---|---|---|
| **Frontend UI** | React 18 + Vite (JavaScript) | SPA with 9 pages, POS, print invoice | Fast builds, lightweight, no TypeScript/Redux bloat |
| **Charts & Visuals** | Recharts + Pure CSS Keyframes | AreaChart, Donut Chart, BarChart, Sparklines, Motions | Zero extra animation library overhead |
| **Backend API** | Python 3.12 + Flask + Flask-CORS | REST API (`/api/*`), JWT auth guard, error mapping | Clean 3-tier separation (`routes` → `services` → `dao`) |
| **CLI** | Python `argparse` (stdlib only) | Terminal operations sharing backend services | Zero extra dependencies; meets core CLI spec |
| **Database & Auth** | Supabase (PostgreSQL + Auth) | 15 tables, 6 atomic RPCs, RLS, email/password JWT | Free tier, ACID transactions via RPC, built-in Auth |
| **AI / Forecasting** | Pure Python (`math`, `collections`) | Exp. smoothing (`α=0.3`), z-score anomalies, basket lift | Explainable, fast, zero heavy ML packages (no pandas/torch) |
| **LLM Assistant** | NVIDIA NIM (`nvidia/nemotron-3.5-bolt-e4b`) / Anthropic | Read-only Ask-Your-Store tool-calling with PII masking | Free NVIDIA NIM tier + provider-swappable wrapper |
| **Testing** | `pytest` + `unittest.mock` | 12 automated unit & route-security tests | Verifies pricing, rollback, auth, validation, and AI |
| **Hosting** | Render (Backend) + Vercel (Frontend) | Production cloud deployment | Free tier auto-deploy from GitHub |
