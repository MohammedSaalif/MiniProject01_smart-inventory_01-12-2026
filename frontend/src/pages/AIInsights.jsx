import { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, Tooltip } from "recharts";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading } from "../ui";

export default function AIInsights({ aiEnabled, branchId, notify }) {
  const [plan, setPlan] = useState([]);
  const [slow, setSlow] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asking, setAsking] = useState(false);

  async function load() {
    if (!aiEnabled) { setLoading(false); return; }
    setLoading(true);
    try {
      const [p, s, a] = await Promise.all([
        api.getReorderPlan(branchId),
        api.getSlowMovers(branchId),
        api.getAnomalies(),
      ]);
      setPlan(p.items || []);
      setSlow(s || []);
      setAnomalies(a || []);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [aiEnabled, branchId]);

  if (!aiEnabled) {
    return (
      <div className="card">
        <h3>AI Insights (Extension)</h3>
        <p className="muted" style={{ marginTop: "0.5rem" }}>
          AI features are disabled (<code>ENABLE_AI=false</code>). All core inventory, POS, and reporting features work normally.
        </p>
      </div>
    );
  }

  async function createDraftPOs() {
    if (!branchId) return notify("Select a branch first.", "error");
    try {
      const res = await api.createReorderDrafts(Number(branchId));
      notify(`Created ${res.length} draft PO(s) for review in Suppliers & POs`, "success");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  async function createOffer(item) {
    const today = new Date().toISOString().slice(0, 10);
    const end = new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10);
    try {
      await api.createOffer({
        prod_id: item.prod_id,
        discount_percent: item.suggested_discount_percent,
        start_date: today,
        end_date: end,
      });
      notify(`Created ${item.suggested_discount_percent}% offer for ${item.name}`, "success");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  async function handleAsk(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      setAnswer(await api.askAssistant(question));
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setAsking(false);
    }
  }

  return (
    <div>
      <ErrorBanner error={error} />
      <div className="card">
        <div className="between" style={{ marginBottom: "0.75rem" }}>
          <h3>Demand Forecast &amp; Smart Reorder Plan <Badge tone="blue">AI Extension</Badge></h3>
          <button onClick={createDraftPOs}>Create Draft POs</button>
        </div>
        {loading ? <Loading /> : plan.length === 0 ? <EmptyState /> : (
          <table>
            <thead>
              <tr><th>Product</th><th>Stock</th><th>Forecast/day</th><th>Cover</th><th>Suggested Qty</th><th>14d Trend</th><th>Why</th></tr>
            </thead>
            <tbody>
              {plan.slice(0, 15).map((r) => (
                <tr key={r.prod_id}>
                  <td>{r.name}</td>
                  <td>{r.current_stock}</td>
                  <td>{r.forecast_per_day} ± {r.band_80}</td>
                  <td><Badge tone={r.days_of_cover < 7 ? "red" : r.days_of_cover < 14 ? "amber" : "green"}>{r.days_of_cover}d</Badge></td>
                  <td><strong>{r.suggested_qty}</strong></td>
                  <td style={{ width: 110, height: 40 }}>
                    <ResponsiveContainer width="100%" height={36}>
                      <LineChart data={r.forecast_14d.map((v, i) => ({ d: i + 1, v }))}>
                        <Tooltip />
                        <Line type="monotone" dataKey="v" stroke="#2563eb" dot={false} strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  </td>
                  <td className="muted">
                    {r.reason}
                    {r.backtest?.model_mae !== null && ` | Backtest: beats baseline by ${r.backtest.improvement_pct}%`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="split">
        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>Slow Movers &amp; Suggested Offers</h3>
          {loading ? <Loading /> : slow.length === 0 ? <EmptyState text="No slow movers detected." /> : (
            <table>
              <thead><tr><th>Product</th><th>Cover</th><th>Offer</th><th></th></tr></thead>
              <tbody>
                {slow.map((s) => (
                  <tr key={s.prod_id}>
                    <td>{s.name}<div className="muted">{s.reason}</div></td>
                    <td>{s.days_of_cover}d</td>
                    <td><Badge tone="amber">{s.suggested_discount_percent}% OFF</Badge></td>
                    <td><button className="secondary" onClick={() => createOffer(s)}>Create Offer</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>Anomaly Alerts</h3>
          {loading ? <Loading /> : anomalies.length === 0 ? <EmptyState text="No anomalies detected." /> : (
            <table>
              <thead><tr><th>Date</th><th>Type</th><th>Details</th></tr></thead>
              <tbody>
                {anomalies.map((a, idx) => (
                  <tr key={idx}>
                    <td>{a.date}</td>
                    <td><Badge tone="red">{a.type}</Badge></td>
                    <td className="muted">{a.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Ask Your Store</h3>
        <form onSubmit={handleAsk} className="row">
          <input style={{ flex: 1 }} placeholder="e.g. Which items are low on stock or what are my top products?" value={question} onChange={(e) => setQuestion(e.target.value)} />
          <button type="submit" disabled={asking}>{asking ? "Thinking..." : "Ask"}</button>
        </form>
        {answer && (
          <div style={{ marginTop: "0.75rem" }}>
            <p style={{ whiteSpace: "pre-wrap" }}>{answer.answer}</p>
            {answer.data_used?.length > 0 && (
              <details style={{ marginTop: "0.5rem" }}>
                <summary className="muted">Data used ({answer.data_used.length} tool calls)</summary>
                <pre style={{ fontSize: "0.75rem", overflowX: "auto", marginTop: "0.35rem" }}>{JSON.stringify(answer.data_used, null, 2)}</pre>
              </details>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
