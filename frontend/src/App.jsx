import { useEffect, useState } from "react";
import { api, getToken, setToken, setUnauthorizedHandler } from "./api";
import { Toast } from "./ui";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Products from "./pages/Products";
import POS from "./pages/POS";
import Orders from "./pages/Orders";
import Customers from "./pages/Customers";
import Suppliers from "./pages/Suppliers";
import Reports from "./pages/Reports";
import AIInsights from "./pages/AIInsights";

const NAV = [
  { id: "dashboard", label: "Dashboard" },
  { id: "pos", label: "POS" },
  { id: "products", label: "Products" },
  { id: "orders", label: "Orders" },
  { id: "customers", label: "Customers" },
  { id: "suppliers", label: "Suppliers & POs" },
  { id: "reports", label: "Reports" },
  { id: "ai", label: "AI Insights" },
];

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [tab, setTab] = useState("dashboard");
  const [branches, setBranches] = useState([]);
  const [branchId, setBranchId] = useState("");
  const [aiEnabled, setAiEnabled] = useState(true);
  const [toast, setToast] = useState(null);

  function notify(message, type = "") {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  }

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    api.health().then((h) => setAiEnabled(Boolean(h.ai_enabled))).catch(() => {});
    if (getToken()) {
      api.me().then((r) => setUser(r.user)).catch(() => setToken("")).finally(() => setChecking(false));
    } else {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    api.getBranches()
      .then((b) => { setBranches(b); if (b[0] && !branchId) setBranchId(String(b[0].branch_id)); })
      .catch(() => {});
  }, [user]);

  if (checking) return <div className="login-wrap">Loading...</div>;
  if (!user) return <Login onLogin={setUser} />;

  return (
    <div className="layout">
      <aside className="sidebar">
        <h2>Smart Inventory</h2>
        {NAV.map((n) => (
          <button key={n.id} className={`nav-btn ${tab === n.id ? "active" : ""}`} onClick={() => setTab(n.id)}>
            {n.label}
          </button>
        ))}
      </aside>

      <div className="main">
        <header className="topbar">
          <div className="row">
            <strong>Branch:</strong>
            <select value={branchId} onChange={(e) => setBranchId(e.target.value)}>
              <option value="">All Branches</option>
              {branches.map((b) => <option key={b.branch_id} value={b.branch_id}>{b.name} ({b.city})</option>)}
            </select>
          </div>
          <div className="row">
            <span className="muted">{user.email}</span>
            <button className="secondary" onClick={() => { setToken(""); setUser(null); }}>Logout</button>
          </div>
        </header>

        <main className="content">
          {tab === "dashboard" && <Dashboard branchId={branchId} onNavigate={setTab} />}
          {tab === "pos" && <POS branchId={branchId} aiEnabled={aiEnabled} notify={notify} />}
          {tab === "products" && <Products branchId={branchId} notify={notify} />}
          {tab === "orders" && <Orders branchId={branchId} notify={notify} />}
          {tab === "customers" && <Customers notify={notify} />}
          {tab === "suppliers" && <Suppliers branchId={branchId} notify={notify} />}
          {tab === "reports" && <Reports branchId={branchId} notify={notify} />}
          {tab === "ai" && <AIInsights aiEnabled={aiEnabled} branchId={branchId} notify={notify} />}
        </main>
      </div>
      <Toast toast={toast} />
    </div>
  );
}
