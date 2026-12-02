# 02. Three-Tier Architecture & Flow

## Architecture Diagram

```mermaid
flowchart TD
    UI["React Web UI (frontend/)"] -->|HTTPS JSON + Bearer JWT| API["Flask API (backend/routes/)"]
    CLI["Python CLI (backend/cli.py)"] -->|Direct Python calls| SVC["Services Layer (backend/services/)"]
    API --> SVC
    API --> AI["AI Extension (backend/ai/)"]
    SVC --> DAO["Data Access Object (backend/dao.py)"]
    AI --> DAO
    DAO -->|supabase-py service_role + RPC| DB["Supabase PostgreSQL (RLS + Atomic RPCs)"]
```

## Strict Layer Responsibilities
1. **Presentation Tier (`frontend/` + `backend/cli.py`):**
   - React talks **only** to the Flask API (`frontend/src/api.js`). No Supabase keys or SDKs exist in the browser.
   - The CLI imports the **exact same service functions** as the Flask routes (zero duplicated business logic).
2. **Application Tier (`backend/routes/`, `backend/services/`, `backend/ai/`):**
   - `routes/` parse HTTP requests, call a service, and return JSON.
   - `services/` enforce all business rules (server-side totals, highest active offer, 5% flat tax, input validation, CSV export).
   - `dao.py` is the **only** module that communicates with Supabase. Auth calls use an isolated client (`get_auth_client()`) so the DB client's `service_role` header is never overwritten.
3. **Data Tier (`supabase/schema.sql`):**
   - Row Level Security (RLS) is enabled on all 15 tables with no public policies.
   - Multi-table stock/money mutations execute inside PostgreSQL `SECURITY DEFINER` RPC functions using `FOR UPDATE` row locks ordered by ascending `prod_id` to prevent deadlocks.
