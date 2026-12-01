import { useEffect, useState } from "react";
import { api } from "../api";
import { EmptyState, ErrorBanner, Loading, Modal } from "../ui";

const EMPTY = { name: "", email: "", phone: "", city: "" };

export default function Customers({ notify }) {
  const [customers, setCustomers] = useState([]);
  const [query, setQuery] = useState("");
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState(null);
  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load(q = query) {
    setLoading(true);
    try {
      setCustomers(await api.getCustomers(q));
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function save(e) {
    e.preventDefault();
    try {
      if (editing) {
        await api.updateCustomer(editing, form);
        notify("Customer updated", "success");
      } else {
        await api.createCustomer(form);
        notify("Customer added", "success");
      }
      setForm(EMPTY);
      setEditing(null);
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function remove(id) {
    if (!confirm("Delete this customer?")) return;
    try {
      await api.deleteCustomer(id);
      notify("Customer deleted", "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function showHistory(c) {
    try {
      const orders = await api.getCustomerOrders(c.cust_id);
      setHistory({ customer: c, orders });
    } catch (err) {
      notify(err.message, "error");
    }
  }

  return (
    <div>
      <ErrorBanner error={error} />
      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>{editing ? "Edit Customer" : "Add Customer"}</h3>
        <form onSubmit={save} className="row">
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <input placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <input placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <input placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
          <button type="submit">{editing ? "Update" : "Add"}</button>
          {editing && <button type="button" className="secondary" onClick={() => { setEditing(null); setForm(EMPTY); }}>Cancel</button>}
        </form>
      </div>

      <div className="card">
        <div className="between" style={{ marginBottom: "0.75rem" }}>
          <h3>Customers</h3>
          <form onSubmit={(e) => { e.preventDefault(); load(query); }} className="row">
            <input placeholder="Search..." value={query} onChange={(e) => setQuery(e.target.value)} />
            <button type="submit" className="secondary">Search</button>
          </form>
        </div>

        {loading ? <Loading /> : customers.length === 0 ? <EmptyState /> : (
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>City</th><th>Actions</th></tr></thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.cust_id}>
                  <td>{c.name}</td>
                  <td>{c.email || "-"}</td>
                  <td>{c.phone || "-"}</td>
                  <td>{c.city || "-"}</td>
                  <td className="row">
                    <button className="secondary" onClick={() => showHistory(c)}>Orders</button>
                    <button className="secondary" onClick={() => { setEditing(c.cust_id); setForm({ name: c.name, email: c.email || "", phone: c.phone || "", city: c.city || "" }); }}>Edit</button>
                    <button className="danger" onClick={() => remove(c.cust_id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {history && (
        <Modal title={`Orders: ${history.customer.name}`} onClose={() => setHistory(null)}>
          {history.orders.length === 0 ? <EmptyState text="No orders yet." /> : (
            <table>
              <thead><tr><th>ID</th><th>Date</th><th>Total</th><th>Status</th></tr></thead>
              <tbody>
                {history.orders.map((o) => (
                  <tr key={o.order_id}>
                    <td>#{o.order_id}</td>
                    <td>{String(o.order_date).slice(0, 10)}</td>
                    <td>₹{o.total_amount}</td>
                    <td>{o.status} / {o.payment_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Modal>
      )}
    </div>
  );
}
