const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

let onUnauthorized = () => {};
export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn;
}

export function getToken() {
  return sessionStorage.getItem("auth_token") || "";
}

export function setToken(token) {
  if (token) sessionStorage.setItem("auth_token", token);
  else sessionStorage.removeItem("auth_token");
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  if (res.status === 401 && !path.startsWith("/auth/login")) {
    setToken("");
    onUnauthorized();
    throw new Error("Session expired. Please log in again.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.message || data.error || `Request failed (${res.status})`);
  }
  return data;
}

export async function downloadCsv(path, filename) {
  const token = getToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (res.status === 401) {
    setToken("");
    onUnauthorized();
    throw new Error("Session expired.");
  }
  if (!res.ok) throw new Error("Failed to download CSV.");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export const api = {
  health: () => request("/health"),
  login: (email, password) => request("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => request("/auth/me"),

  getBranches: () => request("/branches"),
  createBranch: (body) => request("/branches", { method: "POST", body: JSON.stringify(body) }),
  getStock: (branchId) => request(`/stock${branchId ? `?branch_id=${branchId}` : ""}`),

  getProducts: (q = "") => request(`/products${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  createProduct: (body) => request("/products", { method: "POST", body: JSON.stringify(body) }),
  updateProduct: (id, body) => request(`/products/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteProduct: (id) => request(`/products/${id}`, { method: "DELETE" }),
  getLowStock: (branchId) => request(`/products/low-stock${branchId ? `?branch_id=${branchId}` : ""}`),
  adjustStock: (id, body) => request(`/products/${id}/adjust`, { method: "POST", body: JSON.stringify(body) }),

  getCustomers: (q = "") => request(`/customers${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  createCustomer: (body) => request("/customers", { method: "POST", body: JSON.stringify(body) }),
  updateCustomer: (id, body) => request(`/customers/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteCustomer: (id) => request(`/customers/${id}`, { method: "DELETE" }),
  getCustomerOrders: (id) => request(`/customers/${id}/orders`),

  getSuppliers: () => request("/suppliers"),
  createSupplier: (body) => request("/suppliers", { method: "POST", body: JSON.stringify(body) }),
  deleteSupplier: (id) => request(`/suppliers/${id}`, { method: "DELETE" }),
  getSupplierProducts: (id) => request(`/suppliers/${id}/products`),
  linkSupplierProduct: (id, body) => request(`/suppliers/${id}/products`, { method: "POST", body: JSON.stringify(body) }),

  getPurchaseOrders: (branchId) => request(`/purchase-orders${branchId ? `?branch_id=${branchId}` : ""}`),
  createPurchaseOrder: (body) => request("/purchase-orders", { method: "POST", body: JSON.stringify(body) }),
  receivePurchaseOrder: (id) => request(`/purchase-orders/${id}/receive`, { method: "POST" }),
  cancelPurchaseOrder: (id) => request(`/purchase-orders/${id}/cancel`, { method: "POST" }),
  autoDraftPOs: (branchId) => request("/purchase-orders/auto-draft", { method: "POST", body: JSON.stringify({ branch_id: branchId }) }),

  getOffers: () => request("/offers"),
  createOffer: (body) => request("/offers", { method: "POST", body: JSON.stringify(body) }),
  deleteOffer: (id) => request(`/offers/${id}`, { method: "DELETE" }),

  previewOrder: (body) => request("/orders/preview", { method: "POST", body: JSON.stringify(body) }),
  placeOrder: (body) => request("/orders", { method: "POST", body: JSON.stringify(body) }),
  getOrders: (params = "") => request(`/orders${params ? `?${params}` : ""}`),
  getOrder: (id) => request(`/orders/${id}`),
  payOrder: (id, method) => request(`/orders/${id}/pay`, { method: "POST", body: JSON.stringify({ method }) }),
  cancelOrder: (id) => request(`/orders/${id}/cancel`, { method: "POST" }),
  getInvoice: (id) => request(`/orders/${id}/invoice`),
  getDues: (branchId) => request(`/dues${branchId ? `?branch_id=${branchId}` : ""}`),
  processReturn: (body) => request("/returns", { method: "POST", body: JSON.stringify(body) }),

  getDashboard: (branchId) => request(`/dashboard${branchId ? `?branch_id=${branchId}` : ""}`),
  getReport: (name, qs = "") => request(`/reports/${name}${qs ? `?${qs}` : ""}`),

  // AI extension endpoints (used in Phase 8)
  getAIAgents: (branchId, survivalMode = false) =>
    request(`/ai/agents?survival_mode=${survivalMode}${branchId ? `&branch_id=${branchId}` : ""}`),
  getReorderPlan: (branchId) => request(`/ai/reorder-plan${branchId ? `?branch_id=${branchId}` : ""}`),
  createReorderDrafts: (branchId) => request("/ai/reorder-plan/create-drafts", { method: "POST", body: JSON.stringify({ branch_id: branchId }) }),
  getSlowMovers: (branchId) => request(`/ai/slow-movers${branchId ? `?branch_id=${branchId}` : ""}`),
  getAnomalies: () => request("/ai/anomalies"),
  getBasket: (prodIds) => request(`/ai/basket?prod_ids=${prodIds.join(",")}`),
  askAssistant: (question) => request("/ai/ask", { method: "POST", body: JSON.stringify({ question }) }),
};
