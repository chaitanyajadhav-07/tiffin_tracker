const TOKEN_KEY = "tiffintrack_token";
const API_BASE = import.meta.env.VITE_API_URL || "";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    body:
      options.body && typeof options.body !== "string" && !(options.body instanceof FormData)
        ? JSON.stringify(options.body)
        : options.body,
  });

  if (res.status === 401 && path !== "/auth/login") {
    setToken(null);
    window.dispatchEvent(new Event("tiffintrack:unauthorized"));
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") detail = data.detail;
      else if (Array.isArray(data?.detail) && data.detail[0]?.msg) detail = data.detail[0].msg;
    } catch {
      // ignore non-JSON errors
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) return null;
  return res.json();
}

export async function downloadFile(path, fallbackFilename) {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new ApiError(`Download failed (${res.status})`, res.status);
  }
  const disp = res.headers.get("content-disposition") || "";
  const match = disp.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  // Auth
  login: (email, password) => request("/auth/login", { method: "POST", body: { email, password } }),
  me: () => request("/auth/me"),
  changePassword: (old_password, new_password) =>
    request("/auth/change-password", { method: "POST", body: { old_password, new_password } }),

  // Customers
  listCustomers: ({ search = "", status = "" } = {}) => {
    const p = new URLSearchParams();
    if (search.trim()) p.set("search", search.trim());
    if (status) p.set("status", status);
    const qs = p.toString();
    return request(`/customers${qs ? `?${qs}` : ""}`);
  },
  createCustomer: (data) => request("/customers", { method: "POST", body: data }),
  updateCustomer: (id, data) => request(`/customers/${id}`, { method: "PUT", body: data }),
  setCustomerStatus: (id, status) =>
    request(`/customers/${id}/status`, { method: "PATCH", body: { status } }),
  customerHistory: (id) => request(`/customers/${id}/history`),
  deleteCustomer: (id) => request(`/customers/${id}`, { method: "DELETE" }),

  // Daily Tiffins
  getDay: (dateStr) => request(`/tiffin?date=${encodeURIComponent(dateStr)}`),
  saveDay: (dateStr, entries) =>
    request(`/tiffin?date=${encodeURIComponent(dateStr)}`, { method: "PUT", body: { entries } }),
  getCalendar: (year, month) => request(`/tiffin/calendar?year=${year}&month=${month}`),

  // Billing
  getMonthlyBills: (year, month) => request(`/billing?year=${year}&month=${month}`),
  getCustomerBill: (customerId, year, month) =>
    request(`/billing/${customerId}?year=${year}&month=${month}`),
  downloadMonthlyPdf: (year, month) =>
    downloadFile(`/billing/export/pdf?year=${year}&month=${month}`, `tiffintrack-${year}-${month}.pdf`),
  downloadMonthlyExcel: (year, month) =>
    downloadFile(`/billing/export/excel?year=${year}&month=${month}`, `tiffintrack-${year}-${month}.xlsx`),
  downloadCustomerPdf: (customerId, year, month) =>
    downloadFile(`/billing/${customerId}/pdf?year=${year}&month=${month}`, `bill-${customerId}-${year}-${month}.pdf`),

  // Payments
  listPayments: ({ customer_id, year, month, payment_method } = {}) => {
    const p = new URLSearchParams();
    if (customer_id) p.set("customer_id", String(customer_id));
    if (year) p.set("year", String(year));
    if (month) p.set("month", String(month));
    if (payment_method) p.set("payment_method", payment_method);
    const qs = p.toString();
    return request(`/payments${qs ? `?${qs}` : ""}`);
  },
  createPayment: (data) => request("/payments", { method: "POST", body: data }),
  updatePayment: (id, data) => request(`/payments/${id}`, { method: "PUT", body: data }),
  deletePayment: (id) => request(`/payments/${id}`, { method: "DELETE" }),

  // Reports
  getDashboard: (dateStr) =>
    request(`/reports/dashboard${dateStr ? `?date=${encodeURIComponent(dateStr)}` : ""}`),
  getYearly: (year) => request(`/reports/yearly?year=${year}`),
  getOutstanding: (onlyDue = false) => request(`/reports/outstanding?only_due=${onlyDue}`),
};
