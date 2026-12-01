export function Loading({ text = "Loading..." }) {
  return <p className="muted" style={{ padding: "1rem 0" }}>{text}</p>;
}

export function EmptyState({ text = "No records found." }) {
  return <p className="muted" style={{ padding: "1rem 0" }}>{text}</p>;
}

export function ErrorBanner({ error }) {
  if (!error) return null;
  return (
    <div className="card" style={{ borderColor: "#fecaca", background: "#fef2f2", color: "#991b1b" }}>
      {error}
    </div>
  );
}

export function Badge({ tone = "gray", children }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function Toast({ toast }) {
  if (!toast) return null;
  return <div className={`toast ${toast.type || ""}`}>{toast.message}</div>;
}

export function Modal({ title, onClose, children }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="between no-print" style={{ marginBottom: "1rem" }}>
          <h3>{title}</h3>
          <button className="secondary" onClick={onClose}>Close</button>
        </div>
        {children}
      </div>
    </div>
  );
}
