import { Badge } from "../ui";

export default function AIInsights({ aiEnabled }) {
  if (!aiEnabled) {
    return (
      <div className="card">
        <h3>AI Insights (Extension)</h3>
        <p className="muted" style={{ marginTop: "0.5rem" }}>
          AI features are currently disabled (<code>ENABLE_AI=false</code>). All core inventory, POS, and reporting features continue to work normally.
        </p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="between">
        <h3>AI Insights <Badge tone="blue">Extension</Badge></h3>
      </div>
      <p className="muted" style={{ marginTop: "0.5rem" }}>
        Demand forecasting, smart reorder drafts, slow-mover offers, anomaly detection, and Ask-Your-Store assistant will be connected in Phase 8.
      </p>
    </div>
  );
}
