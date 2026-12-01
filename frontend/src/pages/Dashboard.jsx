import { useEffect, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from "recharts";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading } from "../ui";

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

  return (
    <div>
      <div className="grid">
        <div className="card">
          <div className="muted">Today&apos;s Sales</div>
          <div className="kpi-val">₹{data.today_sales}</div>
          <div className="muted">{data.today_orders} orders today</div>
        </div>
        <div className="card">
          <div className="muted">Low-Stock Alerts</div>
          <div className="kpi-val">{data.low_stock_count}</div>
          <Badge tone={data.low_stock_count > 0 ? "red" : "green"}>
            {data.low_stock_count > 0 ? "Needs attention" : "All healthy"}
          </Badge>
        </div>
        <div className="card">
          <div className="muted">Pending Dues</div>
          <div className="kpi-val">₹{data.pending_dues_amount}</div>
          <div className="muted">{data.pending_dues_count} unpaid orders</div>
        </div>
        <div className="card">
          <div className="muted">AI Insights</div>
          <div style={{ marginTop: "0.5rem" }}>
            <button className="secondary" onClick={() => onNavigate("ai")}>Open AI Insights</button>
          </div>
        </div>
      </div>

      <div className="split">
        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>30-Day Sales Trend</h3>
          {data.sales_30_days.length === 0 ? (
            <EmptyState text="No sales in the last 30 days." />
          ) : (
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <BarChart data={data.sales_30_days}>
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="total_sales" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ marginBottom: "0.75rem" }}>Top Products (30 Days)</h3>
          {data.top_products.length === 0 ? (
            <EmptyState text="No product sales yet." />
          ) : (
            <table>
              <thead><tr><th>Product</th><th>Units</th><th>Revenue</th></tr></thead>
              <tbody>
                {data.top_products.map((p) => (
                  <tr key={p.prod_id}>
                    <td>{p.name}</td>
                    <td>{p.units_sold}</td>
                    <td>₹{p.revenue}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
