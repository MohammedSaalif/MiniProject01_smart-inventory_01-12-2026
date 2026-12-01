import { useEffect, useState } from "react";
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, Tooltip, Legend,
} from "recharts";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading } from "../ui";

const COLORS = ["#2563eb", "#16a34a", "#d97706", "#7c3aed", "#dc2626", "#0891b2"];

export default function Dashboard({ branchId, onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    api.getDashboard(branchId)
      .then((d) => { if (active) { setData(d); setError(""); } })
      .catch((e) => { if (active) setError(e.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [branchId]);

  if (loading) return <Loading />;
  if (error) return <ErrorBanner error={error} />;
  if (!data) return <EmptyState />;

  const salesChart = data.sales_30_days.map((d) => ({
    period: d.period.slice(5),
    total_sales: Number(d.total_sales),
    orders: d.order_count,
  }));

  const topChart = data.top_products.map((p) => ({
    name: p.name.length > 16 ? p.name.slice(0, 15) + "…" : p.name,
    revenue: Number(p.revenue),
    units: p.units_sold,
  }));

  return (
    <div>
      <div className="grid">
        <div className="card ai-card">
          <div className="muted">Today&apos;s Sales</div>
          <div className="kpi-val">₹{data.today_sales}</div>
          <div className="muted">{data.today_orders} orders today</div>
        </div>
        <div className="card ai-card">
          <div className="muted">30-Day Profit &amp; Margin</div>
          <div className="kpi-val">₹{data.gross_profit_30d}</div>
          <Badge tone="green">Margin {data.margin_30d_pct}% · Rev ₹{data.revenue_30d}</Badge>
        </div>
        <div className="card ai-card">
          <div className="muted">Low-Stock Alerts</div>
          <div className="kpi-val">{data.low_stock_count}</div>
          <Badge tone={data.low_stock_count > 0 ? "red" : "green"}>
            {data.low_stock_count > 0 ? "Needs restock" : "All healthy"}
          </Badge>
        </div>
        <div className="card ai-card">
          <div className="muted">Pending Dues</div>
          <div className="kpi-val">₹{data.pending_dues_amount}</div>
          <div className="muted">{data.pending_dues_count} unpaid orders</div>
        </div>
      </div>

      <div className="split">
        <div className="card ai-card">
          <h3 style={{ marginBottom: "0.75rem" }}>30-Day Revenue Trend</h3>
          {salesChart.length === 0 ? (
            <EmptyState text="No sales in the last 30 days." />
          ) : (
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <AreaChart data={salesChart}>
                  <defs>
                    <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563eb" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="total_sales" stroke="#2563eb" strokeWidth={2} fill="url(#revGrad)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card ai-card">
          <h3 style={{ marginBottom: "0.75rem" }}>Revenue by Category (30 Days)</h3>
          {data.category_sales.length === 0 ? (
            <EmptyState text="No category sales yet." />
          ) : (
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={data.category_sales} dataKey="revenue" nameKey="category" innerRadius={52} outerRadius={85} paddingAngle={3}>
                    {data.category_sales.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="split">
        <div className="card ai-card">
          <h3 style={{ marginBottom: "0.75rem" }}>Top 5 Products by Revenue</h3>
          {topChart.length === 0 ? <EmptyState /> : (
            <div style={{ width: "100%", height: 240 }}>
              <ResponsiveContainer>
                <BarChart data={topChart} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="name" width={115} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#16a34a" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card ai-card">
          <div className="between" style={{ marginBottom: "0.75rem" }}>
            <h3>Actionable Recommendations</h3>
            <button onClick={() => onNavigate("ai")}>Open AI Command Center</button>
          </div>
          {data.low_stock_items.length === 0 ? (
            <EmptyState text="No urgent low-stock recommendations right now." />
          ) : (
            <table>
              <thead><tr><th>Low-Stock Item</th><th>Branch</th><th>Qty / Reorder</th></tr></thead>
              <tbody>
                {data.low_stock_items.map((item, idx) => (
                  <tr key={idx}>
                    <td>{item.name}</td>
                    <td className="muted">{item.branch}</td>
                    <td><Badge tone="red">{item.quantity} / {item.reorder_level}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="row" style={{ marginTop: "0.75rem" }}>
            <button className="secondary" onClick={() => onNavigate("pos")}>New POS Sale</button>
            <button className="secondary" onClick={() => onNavigate("suppliers")}>Review Draft POs</button>
            <button className="secondary" onClick={() => onNavigate("orders")}>Collect Dues</button>
          </div>
        </div>
      </div>
    </div>
  );
}
