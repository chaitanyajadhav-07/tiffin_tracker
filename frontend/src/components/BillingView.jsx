import { useEffect, useState } from "react";
import { Download, Eye, IndianRupee, X } from "lucide-react";
import { api } from "../api";
import { MONTHS, formatDateNice, formatMoney, monthKey, todayISO } from "../utils";

function BillDetailModal({ customerId, year, month, onClose, onRecordPayment, notify }) {
  const [bill, setBill] = useState(null);

  useEffect(() => {
    api
      .getCustomerBill(customerId, year, month)
      .then(setBill)
      .catch((err) => {
        notify(err.message, true);
        onClose();
      });
  }, [customerId, year, month]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{bill ? `${bill.customer_name} — ${MONTHS[month - 1]} ${year} Bill` : "Loading bill..."}</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {bill && (
          <div style={{ display: "grid", gap: 16 }}>
            <div className="toolbar" style={{ justifyContent: "space-between" }}>
              <div className="muted" style={{ fontSize: "0.86rem" }}>
                {bill.phone || "No phone"} {bill.address ? `· ${bill.address}` : ""}
              </div>
              <div className="toolbar">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => api.downloadCustomerPdf(customerId, year, month).catch((e) => notify(e.message, true))}
                >
                  <Download size={14} /> Download PDF
                </button>
                {bill.balance > 0 && (
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => {
                      onClose();
                      onRecordPayment({
                        customer_id: bill.customer_id,
                        amount: bill.balance,
                        billing_month: monthKey(year, month),
                      });
                    }}
                  >
                    <IndianRupee size={14} /> Record Payment
                  </button>
                )}
              </div>
            </div>

            <div className="grid-4">
              <div className="card" style={{ padding: 12 }}>
                <div className="kpi-label">Total Bill</div>
                <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>{formatMoney(bill.total_bill)}</div>
              </div>
              <div className="card" style={{ padding: 12 }}>
                <div className="kpi-label">Paid</div>
                <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4, color: "var(--green)" }}>
                  {formatMoney(bill.amount_paid)}
                </div>
              </div>
              <div className="card" style={{ padding: 12 }}>
                <div className="kpi-label">Month Balance</div>
                <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4, color: bill.balance > 0 ? "var(--amber)" : "var(--green)" }}>
                  {formatMoney(bill.balance)}
                </div>
              </div>
              <div className="card" style={{ padding: 12 }}>
                <div className="kpi-label">All-Time Due</div>
                <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>{formatMoney(bill.overall_outstanding)}</div>
              </div>
            </div>

            <div>
              <h4 style={{ margin: "0 0 8px" }}>Rate Breakdown</h4>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Meal</th>
                      <th className="num">Qty</th>
                      <th className="num">Rate</th>
                      <th className="num">Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bill.morning_lines.map((l, idx) => (
                      <tr key={`m-${idx}`}>
                        <td>Morning</td>
                        <td className="num">{l.quantity}</td>
                        <td className="num">{formatMoney(l.rate)}</td>
                        <td className="num">{formatMoney(l.amount)}</td>
                      </tr>
                    ))}
                    {bill.night_lines.map((l, idx) => (
                      <tr key={`n-${idx}`}>
                        <td>Night</td>
                        <td className="num">{l.quantity}</td>
                        <td className="num">{formatMoney(l.rate)}</td>
                        <td className="num">{formatMoney(l.amount)}</td>
                      </tr>
                    ))}
                    {bill.extra_amount > 0 && (
                      <tr>
                        <td>Extras (Bhaji / Chapati / Add-ons)</td>
                        <td className="num">-</td>
                        <td className="num">-</td>
                        <td className="num">{formatMoney(bill.extra_amount)}</td>
                      </tr>
                    )}
                    {bill.morning_lines.length === 0 && bill.night_lines.length === 0 && !bill.extra_amount && (
                      <tr>
                        <td colSpan={4} className="muted">
                          No deliveries in this month.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {bill.daily.length > 0 && (
              <div>
                <h4 style={{ margin: "0 0 8px" }}>Daily Deliveries ({bill.daily.length} days)</h4>
                <div className="table-wrap" style={{ maxHeight: 220 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th className="num">Morning</th>
                        <th className="num">Night</th>
                        <th>Extra</th>
                        <th className="num">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {bill.daily.map((d) => (
                        <tr key={d.date}>
                          <td>{formatDateNice(d.date)}</td>
                          <td className="num">{d.morning_quantity}</td>
                          <td className="num">{d.night_quantity}</td>
                          <td>
                            {d.extra_amount > 0 ? (
                              <span>
                                {formatMoney(d.extra_amount)}
                                {d.extra_note ? ` (${d.extra_note})` : ""}
                              </span>
                            ) : (
                              <span className="muted">-</span>
                            )}
                          </td>
                          <td className="num">{formatMoney(d.amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {bill.payments?.length > 0 && (
              <div>
                <h4 style={{ margin: "0 0 8px" }}>Payments This Month</h4>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Method</th>
                        <th>Notes</th>
                        <th className="num">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {bill.payments.map((p) => (
                        <tr key={p.id}>
                          <td>{formatDateNice(p.payment_date)}</td>
                          <td><span className="badge badge-method">{p.payment_method}</span></td>
                          <td>{p.notes || "-"}</td>
                          <td className="num" style={{ color: "var(--green)", fontWeight: 700 }}>{formatMoney(p.amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default function BillingView({ onRecordPayment, notify, refreshSignal }) {
  const now = todayISO();
  const [monthValue, setMonthValue] = useState(now.slice(0, 7));
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailCustomerId, setDetailCustomerId] = useState(null);

  const [year, month] = monthValue.split("-").map(Number);

  async function load() {
    setLoading(true);
    try {
      const res = await api.getMonthlyBills(year, month);
      setData(res);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [monthValue, refreshSignal]);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="section-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="section-title">Monthly Bills & Exports</h2>
          <div className="muted" style={{ fontSize: "0.88rem" }}>
            Recomputed live from daily records and payments
          </div>
        </div>
        <div className="toolbar">
          <input
            type="month"
            value={monthValue}
            onChange={(e) => e.target.value && setMonthValue(e.target.value)}
          />
          <button
            className="btn btn-secondary"
            onClick={() => api.downloadMonthlyPdf(year, month).catch((e) => notify(e.message, true))}
          >
            <Download size={15} /> Summary PDF
          </button>
          <button
            className="btn btn-primary"
            onClick={() => api.downloadMonthlyExcel(year, month).catch((e) => notify(e.message, true))}
          >
            <Download size={15} /> Export Excel
          </button>
        </div>
      </div>

      {data && (
        <div className="grid-4">
          <div className="card">
            <div className="kpi-label">Total Tiffins</div>
            <div className="kpi-value">{data.totals.total_quantity}</div>
            <div className="kpi-sub">
              {data.totals.morning_quantity} Morning · {data.totals.night_quantity} Night
            </div>
          </div>
          <div className="card">
            <div className="kpi-label">Revenue Generated</div>
            <div className="kpi-value">{formatMoney(data.totals.revenue_generated)}</div>
          </div>
          <div className="card">
            <div className="kpi-label">Collected</div>
            <div className="kpi-value" style={{ color: "var(--green)" }}>
              {formatMoney(data.totals.amount_collected)}
            </div>
          </div>
          <div className="card">
            <div className="kpi-label">Month Pending</div>
            <div className="kpi-value" style={{ color: data.totals.pending > 0 ? "var(--amber)" : "var(--green)" }}>
              {formatMoney(data.totals.pending)}
            </div>
          </div>
        </div>
      )}

      <div className="card">
        {loading ? (
          <div className="empty-state">Calculating monthly bills...</div>
        ) : !data?.bills?.length ? (
          <div className="empty-state">No customers or activity found for {MONTHS[month - 1]} {year}.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Customer</th>
                  <th className="num">Morning</th>
                  <th className="num">Night</th>
                  <th className="num">Bill</th>
                  <th className="num">Paid</th>
                  <th className="num">Month Bal</th>
                  <th className="num">All-Time Due</th>
                  <th className="num">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.bills.map((b) => (
                  <tr key={b.customer_id}>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <strong>{b.customer_name}</strong>
                        {b.status === "Inactive" && <span className="badge badge-inactive">Inactive</span>}
                      </div>
                    </td>
                    <td className="num">{b.morning_quantity}</td>
                    <td className="num">{b.night_quantity}</td>
                    <td className="num">{formatMoney(b.total_bill)}</td>
                    <td className="num" style={{ color: "var(--green)" }}>{formatMoney(b.amount_paid)}</td>
                    <td className="num" style={{ fontWeight: 700, color: b.balance > 0 ? "var(--amber)" : "var(--green)" }}>
                      {formatMoney(b.balance)}
                    </td>
                    <td className="num">{formatMoney(b.overall_outstanding)}</td>
                    <td className="num">
                      <div className="toolbar" style={{ justifyContent: "flex-end", gap: 6 }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => setDetailCustomerId(b.customer_id)}
                          title="View itemized bill"
                        >
                          <Eye size={14} /> View
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() =>
                            api.downloadCustomerPdf(b.customer_id, year, month).catch((e) => notify(e.message, true))
                          }
                          title="Download customer bill PDF"
                        >
                          <Download size={14} /> PDF
                        </button>
                        <button
                          className="btn btn-primary btn-sm"
                          onClick={() =>
                            onRecordPayment({
                              customer_id: b.customer_id,
                              amount: b.balance > 0 ? b.balance : b.overall_outstanding > 0 ? b.overall_outstanding : "",
                              billing_month: monthValue,
                            })
                          }
                        >
                          <IndianRupee size={14} /> Pay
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

      {detailCustomerId && (
        <BillDetailModal
          customerId={detailCustomerId}
          year={year}
          month={month}
          onClose={() => setDetailCustomerId(null)}
          onRecordPayment={onRecordPayment}
          notify={notify}
        />
      )}
    </div>
  );
}
