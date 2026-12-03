import { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, Tooltip } from "recharts";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading } from "../ui";

const AGENTS = [
  { id: "founder", label: "5. Founder / CEO Agent" },
  { id: "inventory", label: "1. Inventory Intelligence" },
  { id: "pricing", label: "4. Pricing Strategy" },
  { id: "supplier", label: "2. Supplier Negotiation" },
  { id: "marketing", label: "3. Marketing Automation" },
];

export default function AIInsights({ aiEnabled, branchId, notify }) {
  const [survival, setSurvival] = useState(false);
  const [activeAgent, setActiveAgent] = useState("founder");
  const [cc, setCc] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asking, setAsking] = useState(false);

  async function load(mode = survival) {
    if (!aiEnabled) { setLoading(false); return; }
    setLoading(true);
    try {
      const agentsData = await api.getAIAgents(branchId, mode);
      setCc(agentsData);
      setAnomalies(agentsData.anomalies || []);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(survival); }, [aiEnabled, branchId, survival]);

  if (!aiEnabled) {
    return (
      <div className="card">
        <h3>AI Command Center (Extension)</h3>
        <p className="muted" style={{ marginTop: "0.5rem" }}>
          AI features are disabled (<code>ENABLE_AI=false</code>). All core inventory, POS, and reporting features work normally.
        </p>
      </div>
    );
  }

  function copyText(text, label) {
    navigator.clipboard.writeText(text);
    notify(`${label} copied to clipboard!`, "success");
  }

  async function createDraftPOs() {
    if (!branchId) return notify("Select a branch first.", "error");
    try {
      const res = await api.createReorderDrafts(Number(branchId));
      notify(`Created ${res.length} draft PO(s) in Suppliers & POs`, "success");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  async function applyOffer(prodId, pct, name) {
    const today = new Date().toISOString().slice(0, 10);
    const end = new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10);
    try {
      await api.createOffer({ prod_id: prodId, discount_percent: pct, start_date: today, end_date: end });
      notify(`Created ${pct}% offer for ${name}`, "success");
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

      <div className={`card ai-card ${survival ? "crisis-banner" : "normal-banner"}`}>
        <div className="between">
          <div>
            <h2 style={{ fontSize: "1.2rem" }}>
              {survival ? "🚨 SURVIVAL MODE ACTIVE — Crisis Cash-Recovery" : "✨ AI Command Center (5 Autonomous Agents)"}
            </h2>
            <p style={{ fontSize: "0.85rem", opacity: 0.9, marginTop: "0.2rem" }}>
              {survival
                ? "Freezing non-essential reorders, boosting liquidation discounts, and prioritizing pending dues."
                : "Explainable, human-in-the-loop intelligence across inventory, suppliers, pricing, marketing & CEO focus."}
            </p>
          </div>
          <div className="row">
            {cc && <Badge tone={cc.health_score >= 70 ? "green" : "amber"}>Health: {cc.health_score}/100</Badge>}
            <button className={`toggle-pill ${survival ? "on" : "off"}`} onClick={() => setSurvival((s) => !s)}>
              {survival ? "🔥 Crisis Mode: ON" : "🛡️ Survival Mode: OFF"}
            </button>
          </div>
        </div>
      </div>

      <div className="row" style={{ marginBottom: "1rem" }}>
        {AGENTS.map((ag) => (
          <button key={ag.id} className={activeAgent === ag.id ? "" : "secondary"} onClick={() => setActiveAgent(ag.id)}>
            {ag.label}
          </button>
        ))}
      </div>

      {loading || !cc ? <Loading /> : (
        <>
          {activeAgent === "founder" && (
            <div className="card ai-card">
              <div className="between" style={{ marginBottom: "0.75rem" }}>
                <h3>📊 {cc.founder_agent.headline}</h3>
                <div className="row">
                  <Badge tone="amber">Pending Dues: ₹{cc.founder_agent.pending_dues_amount}</Badge>
                  <Badge tone="blue">Trapped Cash: ₹{cc.founder_agent.trapped_cash}</Badge>
                </div>
              </div>
              <table>
                <thead><tr><th>Priority</th><th>What to Focus On Today</th><th>Recommended Action</th></tr></thead>
                <tbody>
                  {cc.founder_agent.focus_items.map((f, i) => (
                    <tr key={i}>
                      <td><Badge tone={f.priority === "CRITICAL" || f.priority === "HIGH" ? "red" : "amber"}>{f.priority}</Badge></td>
                      <td><strong>{f.title}</strong></td>
                      <td className="muted">{f.action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeAgent === "inventory" && (
            <div className="card ai-card">
              <div className="between" style={{ marginBottom: "0.75rem" }}>
                <h3>🧠 Inventory Intelligence Agent</h3>
                <button onClick={createDraftPOs}>Create Draft POs</button>
              </div>
              <p className="muted" style={{ marginBottom: "0.75rem" }}>
                <strong>Seasonal Pattern:</strong> {cc.inventory_agent.seasonality.summary} &nbsp;|&nbsp;
                Stockout Risks: <strong>{cc.inventory_agent.low_stock_risk_count}</strong> &nbsp;|&nbsp;
                Overstocked: <strong>{cc.inventory_agent.overstock_count}</strong>
              </p>
              {cc.inventory_agent.urgent_items.length === 0 ? <EmptyState text="No urgent stockouts." /> : (
                <table>
                  <thead><tr><th>Product</th><th>Stock</th><th>Cover</th><th>Suggested Qty</th><th>14d Trend</th></tr></thead>
                  <tbody>
                    {cc.inventory_agent.urgent_items.map((r) => (
                      <tr key={r.prod_id}>
                        <td>{r.name}</td>
                        <td>{r.current_stock}</td>
                        <td><Badge tone="red">{r.days_of_cover}d</Badge></td>
                        <td><strong>{r.suggested_qty}</strong></td>
                        <td style={{ width: 110, height: 36 }}>
                          <ResponsiveContainer width="100%" height={34}>
                            <LineChart data={r.forecast_14d.map((v, idx) => ({ d: idx + 1, v }))}>
                              <Tooltip />
                              <Line type="monotone" dataKey="v" stroke="#2563eb" dot={false} strokeWidth={2} />
                            </LineChart>
                          </ResponsiveContainer>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {activeAgent === "pricing" && (
            <div className="card ai-card">
              <h3 style={{ marginBottom: "0.75rem" }}>💰 Pricing Strategy Agent</h3>
              {cc.pricing_agent.recommendations.length === 0 ? <EmptyState text="No markdown candidates." /> : (
                <table>
                  <thead><tr><th>Product</th><th>Cover</th><th>Current → Suggested</th><th>Margin</th><th>Strategy</th><th></th></tr></thead>
                  <tbody>
                    {cc.pricing_agent.recommendations.map((p) => (
                      <tr key={p.prod_id}>
                        <td>{p.name}</td>
                        <td>{p.days_of_cover}d</td>
                        <td>₹{p.current_price} → <strong>₹{p.suggested_price}</strong> ({p.recommended_discount_pct}% off)</td>
                        <td>{p.current_margin_pct}% → <Badge tone="green">{p.new_margin_pct}%</Badge></td>
                        <td className="muted">{p.strategy}</td>
                        <td><button className="secondary" onClick={() => applyOffer(p.prod_id, p.recommended_discount_pct, p.name)}>Apply Offer</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {activeAgent === "supplier" && (
            <div className="card ai-card">
              <h3 style={{ marginBottom: "0.75rem" }}>📦 Supplier Negotiation Agent</h3>
              {cc.supplier_agent.negotiations.length === 0 ? <EmptyState text="No supplier negotiations needed right now." /> : (
                <div className="grid">
                  {cc.supplier_agent.negotiations.map((n) => (
                    <div key={n.supplier_id} className="card" style={{ background: "#f8fafc", marginBottom: 0 }}>
                      <div className="between">
                        <strong>{n.supplier_name}</strong>
                        <Badge tone="green">Target -{n.target_discount_pct}%</Badge>
                      </div>
                      <p className="muted" style={{ margin: "0.35rem 0" }}>
                        {n.item_count} item(s) · Est ₹{n.estimated_cost} → Target ₹{n.target_cost}
                      </p>
                      <pre style={{ fontSize: "0.76rem", whiteSpace: "pre-wrap", background: "#fff", padding: "0.5rem", borderRadius: 6, border: "1px solid var(--border)" }}>{n.email_body}</pre>
                      <div className="row" style={{ marginTop: "0.5rem" }}>
                        <a
                          className="btn"
                          style={{ textDecoration: "none" }}
                          href={`mailto:${encodeURIComponent(n.supplier_email || "")}?subject=${encodeURIComponent(n.email_subject || "")}&body=${encodeURIComponent(n.email_body || "")}`}
                        >
                          Send Email
                        </a>
                        <button className="secondary" onClick={() => copyText(n.email_body, "Supplier email")}>Copy Email</button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeAgent === "marketing" && (
            <div className="card ai-card">
              <h3 style={{ marginBottom: "0.75rem" }}>📣 Marketing Automation Agent</h3>
              {cc.marketing_agent.campaigns.length === 0 ? <EmptyState /> : (
                <div className="grid">
                  {cc.marketing_agent.campaigns.map((c) => (
                    <div key={c.prod_id} className="card" style={{ background: "#f8fafc", marginBottom: 0 }}>
                      <div className="between">
                        <strong>{c.product_name}</strong>
                        <Badge tone="amber">{c.discount_percent}% OFF</Badge>
                      </div>
                      <p style={{ fontSize: "0.82rem", marginTop: "0.4rem" }}><strong>Instagram:</strong> {c.instagram_post}</p>
                      <p style={{ fontSize: "0.82rem", marginTop: "0.35rem" }}><strong>WhatsApp:</strong> {c.whatsapp_msg}</p>
                      <div className="row" style={{ marginTop: "0.5rem" }}>
                        <button
                          className="secondary"
                          onClick={() => {
                            copyText(c.instagram_post, "Instagram caption");
                            window.open("https://www.instagram.com/", "_blank", "noopener,noreferrer");
                          }}
                        >
                          Post on Instagram
                        </button>
                        <a
                          className="btn secondary"
                          style={{ textDecoration: "none", background: "#dcfce7", color: "#166534" }}
                          href={`https://wa.me/?text=${encodeURIComponent(c.whatsapp_msg || "")}`}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          Post on WhatsApp
                        </a>
                        <button onClick={() => applyOffer(c.prod_id, c.discount_percent, c.product_name)}>Launch Offer</button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </>
      )}

      <div className="split">
        <div className="card ai-card">
          <h3 style={{ marginBottom: "0.75rem" }}>Anomaly Alerts</h3>
          {anomalies.length === 0 ? <EmptyState text="No anomalies detected." /> : (
            <table>
              <thead><tr><th>Date</th><th>Type</th><th>Details</th></tr></thead>
              <tbody>
                {anomalies.map((a, idx) => (
                  <tr key={idx}><td>{a.date}</td><td><Badge tone="red">{a.type}</Badge></td><td className="muted">{a.reason}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card ai-card">
          <h3 style={{ marginBottom: "0.75rem" }}>Ask Your Store</h3>
          <form onSubmit={handleAsk} className="row">
            <input style={{ flex: 1 }} placeholder="Ask about low stock, top products, dues..." value={question} onChange={(e) => setQuestion(e.target.value)} />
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
    </div>
  );
}
