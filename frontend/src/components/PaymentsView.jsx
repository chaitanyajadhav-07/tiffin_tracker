import { useEffect, useState } from "react";
import { Edit2, Plus, Trash2 } from "lucide-react";
import { api } from "../api";
import { formatDateNice, formatMoney } from "../utils";

export default function PaymentsView({ customers, onRecordPayment, onEditPayment, notify, refreshSignal, onChanged }) {
  const [customerFilter, setCustomerFilter] = useState("");
  const [monthFilter, setMonthFilter] = useState("");
  const [methodFilter, setMethodFilter] = useState("");
  const [data, setData] = useState({ payments: [], total_amount: 0, count: 0 });
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const params = {};
      if (customerFilter) params.customer_id = Number(customerFilter);
      if (monthFilter) {
        const [y, m] = monthFilter.split("-").map(Number);
        params.year = y;
        params.month = m;
      }
      if (methodFilter) params.payment_method = methodFilter;
      const res = await api.listPayments(params);
      setData(res);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [customerFilter, monthFilter, methodFilter, refreshSignal]);

  async function handleDelete(p) {
    if (!window.confirm(`Delete payment of ${formatMoney(p.amount)} from ${p.customer_name}?`)) return;
    try {
      await api.deletePayment(p.id);
      notify("Payment deleted");
      load();
      onChanged();
    } catch (err) {
      notify(err.message, true);
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="section-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="section-title">Payments</h2>
          <div className="muted" style={{ fontSize: "0.88rem" }}>
            Track Cash, UPI, and other settlements per billing month
          </div>
        </div>
        <button className="btn btn-primary" onClick={() => onRecordPayment()} disabled={customers.length === 0}>
          <Plus size={16} /> Record Payment
        </button>
      </div>

      <div className="card">
        <div className="section-header">
          <div className="toolbar">
            <select value={customerFilter} onChange={(e) => setCustomerFilter(e.target.value)}>
              <option value="">All Customers</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.customer_name}
                </option>
              ))}
            </select>
            <input
              type="month"
              value={monthFilter}
              onChange={(e) => setMonthFilter(e.target.value)}
              title="Filter by billing month"
            />
            {monthFilter && (
              <button className="btn btn-secondary btn-sm" onClick={() => setMonthFilter("")}>
                Clear Month
              </button>
            )}
            <select value={methodFilter} onChange={(e) => setMethodFilter(e.target.value)}>
              <option value="">All Methods</option>
              <option value="Cash">Cash</option>
              <option value="UPI">UPI</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div>
            <span className="muted" style={{ fontSize: "0.88rem" }}>
              {data.count} payment{data.count === 1 ? "" : "s"} · Total:{" "}
            </span>
            <strong style={{ color: "var(--green)" }}>{formatMoney(data.total_amount)}</strong>
          </div>
        </div>

        {loading ? (
          <div className="empty-state">Loading payments...</div>
        ) : data.payments.length === 0 ? (
          <div className="empty-state">No payments recorded for this filter.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Customer</th>
                  <th>Billing Month</th>
                  <th>Method</th>
                  <th>Notes</th>
                  <th className="num">Amount</th>
                  <th className="num">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.payments.map((p) => (
                  <tr key={p.id}>
                    <td>{formatDateNice(p.payment_date)}</td>
                    <td><strong>{p.customer_name || `#${p.customer_id}`}</strong></td>
                    <td>{p.billing_month}</td>
                    <td>
                      <span className="badge badge-method">{p.payment_method}</span>
                    </td>
                    <td>{p.notes || <span className="muted">-</span>}</td>
                    <td className="num" style={{ fontWeight: 700, color: "var(--green)" }}>
                      {formatMoney(p.amount)}
                    </td>
                    <td className="num">
                      <div className="toolbar" style={{ justifyContent: "flex-end", gap: 6 }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => onEditPayment(p)}
                          title="Edit payment"
                        >
                          <Edit2 size={14} />
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(p)}
                          title="Delete payment"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
