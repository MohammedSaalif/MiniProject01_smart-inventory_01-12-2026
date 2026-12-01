import { useEffect, useState } from "react";
import { api } from "../api";
import { EmptyState, ErrorBanner, Modal } from "../ui";

export default function POS({ branchId, aiEnabled, notify }) {
  const [customers, setCustomers] = useState([]);
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [custId, setCustId] = useState("");
  const [cart, setCart] = useState([]);
  const [preview, setPreview] = useState(null);
  const [basket, setBasket] = useState([]);
  const [payMethod, setPayMethod] = useState("CASH");
  const [payNow, setPayNow] = useState(true);
  const [invoice, setInvoice] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.getCustomers(), api.getProducts()])
      .then(([c, p]) => { setCustomers(c); setProducts(p); if (c[0]) setCustId(String(c[0].cust_id)); })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (cart.length === 0) { setPreview(null); setBasket([]); return; }
    api.previewOrder({ items: cart.map((c) => ({ prod_id: c.prod_id, quantity: c.quantity })) })
      .then(setPreview)
      .catch((e) => notify(e.message, "error"));
    if (aiEnabled) {
      api.getBasket(cart.map((c) => c.prod_id)).then(setBasket).catch(() => setBasket([]));
    }
  }, [cart, aiEnabled]);

  function addToCart(p) {
    setCart((prev) => {
      const existing = prev.find((i) => i.prod_id === p.prod_id);
      if (existing) return prev.map((i) => i.prod_id === p.prod_id ? { ...i, quantity: i.quantity + 1 } : i);
      return [...prev, { prod_id: p.prod_id, name: p.name, quantity: 1 }];
    });
  }

  function updateQty(pid, qty) {
    if (qty <= 0) setCart((prev) => prev.filter((i) => i.prod_id !== pid));
    else setCart((prev) => prev.map((i) => i.prod_id === pid ? { ...i, quantity: qty } : i));
  }

  async function checkout() {
    if (!branchId) return notify("Select a branch in the top bar first.", "error");
    if (!custId || cart.length === 0) return notify("Select customer and add items.", "error");
    try {
      let order = await api.placeOrder({
        cust_id: Number(custId),
        branch_id: Number(branchId),
        items: cart.map((c) => ({ prod_id: c.prod_id, quantity: c.quantity })),
      });
      if (payNow) {
        order = await api.payOrder(order.order_id, payMethod);
      }
      const inv = await api.getInvoice(order.order_id);
      setInvoice(inv);
      setCart([]);
      notify("Order placed!", "success");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  const filtered = products.filter((p) =>
    `${p.name} ${p.sku}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="split">
      <div className="card">
        <ErrorBanner error={error} />
        <div className="between" style={{ marginBottom: "0.75rem" }}>
          <h3>Catalog</h3>
          <input placeholder="Search product..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        {filtered.length === 0 ? <EmptyState /> : (
          <table>
            <thead><tr><th>Product</th><th>Price</th><th></th></tr></thead>
            <tbody>
              {filtered.slice(0, 20).map((p) => (
                <tr key={p.prod_id}>
                  <td>{p.name} <span className="muted">({p.sku})</span></td>
                  <td>₹{p.price}</td>
                  <td><button onClick={() => addToCart(p)}>Add</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3 style={{ marginBottom: "0.75rem" }}>Current Bill</h3>
        <div className="form-col">
          <select value={custId} onChange={(e) => setCustId(e.target.value)}>
            <option value="">Select Customer</option>
            {customers.map((c) => <option key={c.cust_id} value={c.cust_id}>{c.name}</option>)}
          </select>

          {cart.length === 0 ? <EmptyState text="Cart is empty." /> : (
            <table>
              <thead><tr><th>Item</th><th>Qty</th><th></th></tr></thead>
              <tbody>
                {cart.map((c) => (
                  <tr key={c.prod_id}>
                    <td>{c.name}</td>
                    <td><input type="number" style={{ width: 65 }} value={c.quantity} onChange={(e) => updateQty(c.prod_id, Number(e.target.value))} /></td>
                    <td><button className="danger" onClick={() => updateQty(c.prod_id, 0)}>×</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {preview && (
            <div className="card" style={{ background: "#f8fafc", marginBottom: 0 }}>
              <div className="between"><span>Subtotal</span><span>₹{preview.subtotal}</span></div>
              <div className="between"><span>Discount</span><span>-₹{preview.discount_total}</span></div>
              <div className="between"><span>Tax</span><span>₹{preview.tax_total}</span></div>
              <div className="between" style={{ fontWeight: 700, marginTop: "0.35rem" }}><span>Total</span><span>₹{preview.total_amount}</span></div>
            </div>
          )}

          {basket.length > 0 && (
            <div className="card" style={{ background: "#eff6ff", marginBottom: 0 }}>
              <div className="muted" style={{ marginBottom: "0.35rem" }}>Frequently Bought Together</div>
              <div className="row">
                {basket.map((b) => (
                  <button key={b.prod_id} className="secondary" onClick={() => addToCart(b)}>+ {b.name}</button>
                ))}
              </div>
            </div>
          )}

          <div className="row">
            <label className="row"><input type="checkbox" checked={payNow} onChange={(e) => setPayNow(e.target.checked)} /> Pay now</label>
            {payNow && (
              <select value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                <option value="CASH">CASH</option>
                <option value="CARD">CARD</option>
                <option value="UPI">UPI</option>
              </select>
            )}
          </div>
          <button className="success" disabled={cart.length === 0} onClick={checkout}>Place Order</button>
        </div>
      </div>

      {invoice && (
        <Modal title={`Invoice ${invoice.invoice_number}`} onClose={() => setInvoice(null)}>
          <p><strong>Customer:</strong> {invoice.customer?.name}</p>
          <p><strong>Branch:</strong> {invoice.branch?.name}</p>
          <p><strong>Status:</strong> {invoice.status} / {invoice.payment_status}</p>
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
