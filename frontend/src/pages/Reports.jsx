import { useEffect, useState } from "react";
import { api, downloadCsv } from "../api";
import { EmptyState, ErrorBanner, Loading } from "../ui";

const TABS = [
  { id: "sales", label: "Sales" },
  { id: "top-products", label: "Top Products" },
  { id: "purchases", label: "Purchases" },
  { id: "profit-loss", label: "Profit & Loss" },
  { id: "stock-summary", label: "Stock Summary" },
  { id: "top-customers", label: "Top Customers" },
];

export default function Reports({ branchId, notify }) {
  const [tab, setTab] = useState("sales");
  const [period, setPeriod] = useState("daily");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  function buildQs(extra = {}) {
    const qs = new URLSearchParams();
    if (branchId) qs.set("branch_id", branchId);
    if (dateFrom) qs.set("from", dateFrom);
    if (dateTo) qs.set("to", dateTo);
    if (tab === "sales") qs.set("period", period);
    for (const [k, v] of Object.entries(extra)) qs.set(k, v);
    return qs.toString();
  }

  useEffect(() => {
    setLoading(true);
    api.getReport(tab, buildQs())
      .then((d) => { setData(d); setError(""); })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [tab, period, dateFrom, dateTo, branchId]);

  async function handleCsv() {
    try {
      await downloadCsv(`/reports/${tab}?${buildQs({ format: "csv" })}`, `${tab}.csv`);
    } catch (e) {
      notify(e.message, "error");
    }
  }

  const rows = Array.isArray(data) ? data : data ? [data] : [];
  const cols = rows.length > 0 ? Object.keys(rows[0]) : [];

  return (
    <div className="card">
      <div className="between" style={{ marginBottom: "1rem" }}>
        <div className="row">
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "" : "secondary"} onClick={() => setTab(t.id)}>{t.label}</button>
          ))}
        </div>
        <button className="secondary" onClick={handleCsv}>Download CSV</button>
      </div>

      <div className="row" style={{ marginBottom: "1rem" }}>
        {tab === "sales" && (
          <select value={period} onChange={(e) => setPeriod(e.target.value)}>
            <option value="daily">Daily</option>
            <option value="monthly">Monthly</option>
          </select>
        )}
        <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
      </div>

      <ErrorBanner error={error} />
      {loading ? <Loading /> : rows.length === 0 ? <EmptyState /> : (
        <table>
          <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>
            {rows.map((r, idx) => (
              <tr key={idx}>{cols.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
