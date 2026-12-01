import { useEffect, useState } from "react";
import { api } from "../api";
import { Badge, EmptyState, ErrorBanner, Loading, Modal } from "../ui";

const EMPTY_FORM = { name: "", sku: "", price: "", cost_price: "", category: "", reorder_level: 10 };

export default function Products({ branchId, notify }) {
  const [products, setProducts] = useState([]);
  const [stockMap, setStockMap] = useState({});
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [editing, setEditing] = useState(null);
  const [adjustTarget, setAdjustTarget] = useState(null);
  const [adjustChange, setAdjustChange] = useState("");
  const [adjustNote, setAdjustNote] = useState("");

  async function load(q = search) {
    setLoading(true);
    try {
      const [prods, stock] = await Promise.all([api.getProducts(q), api.getStock(branchId)]);
      setProducts(prods);
      const map = {};
      for (const s of stock) map[s.prod_id] = (map[s.prod_id] || 0) + s.quantity;
      setStockMap(map);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [branchId]);

  async function saveProduct(e) {
    e.preventDefault();
    try {
      if (editing) {
        await api.updateProduct(editing, form);
        notify("Product updated", "success");
      } else {
        await api.createProduct(form);
        notify("Product created", "success");
      }
      setForm(EMPTY_FORM);
      setEditing(null);
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function handleDelete(id) {
    if (!confirm("Delete this product?")) return;
    try {
      await api.deleteProduct(id);
      notify("Product deleted", "success");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function handleAdjust(e) {
    e.preventDefault();
    if (!branchId) return notify("Select a specific branch first to adjust stock.", "error");
    try {
      await api.adjustStock(adjustTarget.prod_id, { branch_id: branchId, change: Number(adjustChange), note: adjustNote });
      notify("Stock adjusted", "success");
      setAdjustTarget(null);
      setAdjustChange("");
      setAdjustNote("");
      load();
    } catch (err) {
      notify(err.message, "error");
    }
  }

  return (
    <div>
      <ErrorBanner error={error} />
      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>{editing ? "Edit Product" : "Add Product"}</h3>
        <form onSubmit={saveProduct} className="row">
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <input placeholder="SKU" value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value })} required />
          <input type="number" step="0.01" placeholder="Price" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} required />
          <input type="number" step="0.01" placeholder="Cost" value={form.cost_price} onChange={(e) => setForm({ ...form, cost_price: e.target.value })} />
          <input placeholder="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} required />
          <input type="number" placeholder="Reorder Lvl" value={form.reorder_level} onChange={(e) => setForm({ ...form, reorder_level: e.target.value })} />
          <button type="submit">{editing ? "Update" : "Add"}</button>
          {editing && <button type="button" className="secondary" onClick={() => { setEditing(null); setForm(EMPTY_FORM); }}>Cancel</button>}
        </form>
      </div>

      <div className="card">
        <div className="between" style={{ marginBottom: "0.75rem" }}>
          <h3>Products</h3>
          <form onSubmit={(e) => { e.preventDefault(); load(search); }} className="row">
            <input placeholder="Search name or SKU..." value={search} onChange={(e) => setSearch(e.target.value)} />
            <button type="submit" className="secondary">Search</button>
          </form>
        </div>

        {loading ? <Loading /> : products.length === 0 ? <EmptyState /> : (
          <table>
            <thead>
              <tr><th>SKU</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {products.map((p) => {
                const qty = stockMap[p.prod_id] ?? 0;
                const low = qty <= p.reorder_level;
                return (
                  <tr key={p.prod_id}>
                    <td>{p.sku}</td>
                    <td>{p.name}</td>
                    <td>{p.category}</td>
                    <td>₹{p.price}</td>
                    <td><Badge tone={low ? "red" : "green"}>{qty} {low ? "(Low)" : ""}</Badge></td>
                    <td className="row">
                      <button className="secondary" onClick={() => { setEditing(p.prod_id); setForm({ name: p.name, sku: p.sku, price: p.price, cost_price: p.cost_price, category: p.category, reorder_level: p.reorder_level }); }}>Edit</button>
                      <button className="secondary" onClick={() => setAdjustTarget(p)}>Adjust</button>
                      <button className="danger" onClick={() => handleDelete(p.prod_id)}>Delete</button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {adjustTarget && (
        <Modal title={`Adjust Stock: ${adjustTarget.name}`} onClose={() => setAdjustTarget(null)}>
          <form onSubmit={handleAdjust} className="form-col">
            <input type="number" placeholder="Change (+/- e.g. 10 or -2)" value={adjustChange} onChange={(e) => setAdjustChange(e.target.value)} required />
            <input placeholder="Reason / note" value={adjustNote} onChange={(e) => setAdjustNote(e.target.value)} />
            <button type="submit">Apply Adjustment</button>
          </form>
        </Modal>
      )}
    </div>
  );
}
