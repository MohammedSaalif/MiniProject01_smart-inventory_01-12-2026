import { useEffect, useState } from "react";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading } from "../ui";

export default function Suppliers({ branchId, notify }) {
  const [suppliers, setSuppliers] = useState([]);
  const [pos, setPos] = useState([]);
  const [form, setForm] = useState({ name: "", phone: "", email: "", city: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    try {
      const [s, p] = await Promise.all([api.getSuppliers(), api.getPurchaseOrders(branchId)]);
      setSuppliers(s);
      setPos(p);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [branchId]);

  async function addSupplier(e) {
    e.preventDefault();
    try {
      await api.createSupplier(form);
      setForm({ name: "", phone: "", email: "", city: "" });
      notify("Supplier added", "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function handleAutoDraft() {
    if (!branchId) return notify("Select a branch in the top bar first.", "error");
    try {
      const created = await api.autoDraftPOs(Number(branchId));
      notify(`Created ${created.length} draft PO(s) from low stock`, "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function receivePO(id) {
    try {
      await api.receivePurchaseOrder(id);
      notify(`PO #${id} received & stock updated`, "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function cancelPO(id) {
    if (!confirm(`Cancel PO #${id}?`)) return;
    try {
      await api.cancelPurchaseOrder(id);
      notify(`PO #${id} cancelled`, "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  return (
    <div>
      <ErrorBanner error={error} />
      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Add Supplier</h3>
        <form onSubmit={addSupplier} className="row">
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <input placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <input placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <input placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
          <button type="submit">Add</button>
        </form>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Suppliers</h3>
        {loading ? <Loading /> : suppliers.length === 0 ? <EmptyState /> : (
          <table>
            <thead><tr><th>Name</th><th>Phone</th><th>Email</th><th>City</th></tr></thead>
            <tbody>
              {suppliers.map((s) => (
                <tr key={s.supplier_id}>
                  <td>{s.name}</td><td>{s.phone || "-"}</td><td>{s.email || "-"}</td><td>{s.city || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <div className="between" style={{ marginBottom: "0.75rem" }}>
          <h3>Purchase Orders</h3>
          <button onClick={handleAutoDraft}>Auto-Draft from Low Stock</button>
        </div>
        {loading ? <Loading /> : pos.length === 0 ? <EmptyState /> : (
          <table>
            <thead><tr><th>PO #</th><th>Supplier</th><th>Branch</th><th>Total Cost</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              {pos.map((po) => (
                <tr key={po.po_id}>
                  <td>#{po.po_id}</td>
                  <td>{po.suppliers?.name}</td>
                  <td>{po.branches?.name}</td>
                  <td>₹{po.total_cost}</td>
                  <td><Badge tone={po.status === "RECEIVED" ? "green" : po.status === "CANCELLED" ? "red" : "amber"}>{po.status}</Badge></td>
                  <td className="row">
                    {(po.status === "DRAFT" || po.status === "ORDERED") && (
                      <>
                        <button className="success" onClick={() => receivePO(po.po_id)}>Receive</button>
                        <button className="danger" onClick={() => cancelPO(po.po_id)}>Cancel</button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
