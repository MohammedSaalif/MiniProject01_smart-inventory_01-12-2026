import { useEffect, useState } from "react";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading, Modal } from "../ui";

export default function Orders({ branchId, notify }) {
  const [orders, setOrders] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [invoice, setInvoice] = useState(null);
  const [payTarget, setPayTarget] = useState(null);
  const [method, setMethod] = useState("UPI");

  async function load() {
    setLoading(true);
    const qs = new URLSearchParams();
    if (branchId) qs.set("branch_id", branchId);
    if (statusFilter) qs.set("status", statusFilter);
    try {
      setOrders(await api.getOrders(qs.toString()));
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [branchId, statusFilter]);

  async function handleCancel(id) {
    if (!confirm(`Cancel order #${id}? Stock will be restored.`)) return;
    try {
      await api.cancelOrder(id);
      notify("Order cancelled & stock restored", "success");
      load();
    } catch (e) {
      notify(e.message, "error");
    }
  }

  async function handlePay(e) {
    e.preventDefault();
    try {
      await api.payOrder(payTarget.order_id, method);
      notify("Payment recorded", "success");
      setPayTarget(null);
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function openInvoice(id) {
    try {
      setInvoice(await api.getInvoice(id));
    } catch (e) {
      notify(e.message, "error");
    }
  }

  return (
    <div className="card">
      <ErrorBanner error={error} />
      <div className="between" style={{ marginBottom: "0.75rem" }}>
        <h3>Orders</h3>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="PLACED">PLACED</option>
          <option value="COMPLETED">COMPLETED</option>
          <option value="CANCELLED">CANCELLED</option>
        </select>
      </div>

      {loading ? <Loading /> : orders.length === 0 ? <EmptyState /> : (
        <table>
          <thead><tr><th>ID</th><th>Customer</th><th>Total</th><th>Status</th><th>Payment</th><th>Actions</th></tr></thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.order_id}>
                <td>#{o.order_id}</td>
                <td>{o.customers?.name}</td>
                <td>₹{o.total_amount}</td>
                <td><Badge tone={o.status === "COMPLETED" ? "green" : o.status === "CANCELLED" ? "red" : "blue"}>{o.status}</Badge></td>
                <td><Badge tone={o.payment_status === "PAID" ? "green" : o.payment_status === "REFUNDED" ? "amber" : "red"}>{o.payment_status}</Badge></td>
                <td className="row">
                  <button className="secondary" onClick={() => openInvoice(o.order_id)}>Invoice</button>
                  {o.payment_status === "PENDING" && o.status === "PLACED" && (
                    <button className="success" onClick={() => setPayTarget(o)}>Pay</button>
                  )}
                  {o.status !== "CANCELLED" && (
                    <button className="danger" onClick={() => handleCancel(o.order_id)}>Cancel</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {payTarget && (
        <Modal title={`Pay Order #${payTarget.order_id}`} onClose={() => setPayTarget(null)}>
          <form onSubmit={handlePay} className="form-col">
            <p>Amount: <strong>₹{payTarget.total_amount}</strong></p>
            <select value={method} onChange={(e) => setMethod(e.target.value)}>
              <option value="CASH">CASH</option>
              <option value="CARD">CARD</option>
              <option value="UPI">UPI</option>
            </select>
            <button type="submit" className="success">Confirm Payment</button>
          </form>
        </Modal>
      )}

      {invoice && (
        <Modal title={`Invoice ${invoice.invoice_number}`} onClose={() => setInvoice(null)}>
          <p><strong>Customer:</strong> {invoice.customer?.name}</p>
          <p><strong>Date:</strong> {String(invoice.order_date).slice(0, 10)}</p>
          <table style={{ margin: "0.75rem 0" }}>
            <thead><tr><th>Item</th><th>Qty</th><th>Price</th></tr></thead>
            <tbody>
              {invoice.items.map((i) => (
                <tr key={i.item_id}><td>{i.products?.name}</td><td>{i.quantity}</td><td>₹{i.price}</td></tr>
              ))}
            </tbody>
          </table>
          <p>Subtotal: ₹{invoice.subtotal} | Discount: ₹{invoice.discount_total} | Tax: ₹{invoice.tax_total}</p>
          <h4>Total: ₹{invoice.total_amount}</h4>
          <button className="no-print" style={{ marginTop: "0.75rem" }} onClick={() => window.print()}>Print Invoice</button>
        </Modal>
      )}
    </div>
  );
}
