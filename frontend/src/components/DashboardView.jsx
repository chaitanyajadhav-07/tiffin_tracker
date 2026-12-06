import { useEffect, useState } from "react";
import { CalendarDays, Download, IndianRupee, Plus, Users } from "lucide-react";
import { api } from "../api";
import { MONTHS, formatMoney, todayISO } from "../utils";

export default function DashboardView({ onNavigate, onRecordPayment, notify }) {
  const [dateStr, setDateStr] = useState(todayISO());
  const [year, setYear] = useState(() => Number(todayISO().slice(0, 4)));
  const [dash, setDash] = useState(null);
  const [yearly, setYearly] = useState(null);
  const [outstanding, setOutstanding] = useState(null);
  const [loading, setLoading] = useState(true);

  async function loadAll(targetDate = dateStr, targetYear = year) {
    setLoading(true);
    try {
      const [d, y, o] = await Promise.all([
        api.getDashboard(targetDate),
        api.getYearly(targetYear),
        api.getOutstanding(true),
      ]);
      setDash(d);
      setYearly(y);
      setOutstanding(o);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll(dateStr, year);
  }, [dateStr, year]);

  if (loading && !dash) {
    return <div className="card">Loading overview...</div>;
  }

  const m = dash?.month;
  const maxMethod = Math.max(
    1,
    m?.payment_methods?.Cash || 0,
    m?.payment_methods?.UPI || 0,
    m?.payment_methods?.Other || 0
  );
  const maxMonthRev = Math.max(1, ...(yearly?.months || []).map((x) => x.revenue_generated));

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <div className="section-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="section-title">Overview</h2>
          <div className="muted" style={{ fontSize: "0.88rem" }}>
            Daily deliveries, monthly collection, and pending dues
          </div>
        </div>
        <div className="toolbar">
          <input
            type="date"
            value={dateStr}
            onChange={(e) => {
              const val = e.target.value;
              setDateStr(val);
              if (val) setYear(Number(val.slice(0, 4)));
            }}
          />
          <button className="btn btn-primary" onClick={() => onNavigate("daily")}>
            <CalendarDays size={16} /> Log Today&apos;s Tiffins
          </button>
          <button className="btn btn-secondary" onClick={() => onRecordPayment()}>
            <Plus size={16} /> Record Payment
          </button>
        </div>
      </div>

      {dash && (
        <div className="grid-4">
          <div className="card">
            <div className="kpi-label">Day Tiffins ({dash.date})</div>
            <div className="kpi-value">{dash.today.total_quantity}</div>
            <div className="kpi-sub">
              {dash.today.morning_quantity} Morning · {dash.today.night_quantity} Night ({dash.today.customers_served} customers)
            </div>
          </div>

          <div className="card">
            <div className="kpi-label">Day Revenue</div>
            <div className="kpi-value">{formatMoney(dash.today.revenue)}</div>
            <div className="kpi-sub">
              {dash.customers.active} Active · {dash.customers.inactive} Inactive customers
            </div>
          </div>

          <div className="card">
            <div className="kpi-label">
              {MONTHS[m.month - 1]} {m.year} Billed
            </div>
            <div className="kpi-value">{formatMoney(m.revenue_generated)}</div>
            <div className="kpi-sub">
              Collected {formatMoney(m.amount_collected)} · Pending {formatMoney(m.pending)}
            </div>
          </div>

          <div className="card">
            <div className="kpi-label">Overall Outstanding</div>
            <div className="kpi-value" style={{ color: dash.overall_outstanding > 0 ? "var(--amber)" : "var(--green)" }}>
              {formatMoney(dash.overall_outstanding)}
            </div>
            <div className="kpi-sub">Across all months & customers</div>
          </div>
        </div>
      )}

      <div className="grid-2">
        {/* Payment Method Breakdown + Exports */}
        <div className="card">
          <div className="section-header">
            <h3 style={{ margin: 0, fontSize: "1rem" }}>
              {m ? `${MONTHS[m.month - 1]} ${m.year} Collections` : "Collections"}
            </h3>
            {m && (
              <div className="toolbar">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => api.downloadMonthlyPdf(m.year, m.month).catch((e) => notify(e.message, true))}
                >
                  <Download size={14} /> PDF
                </button>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => api.downloadMonthlyExcel(m.year, m.month).catch((e) => notify(e.message, true))}
                >
                  <Download size={14} /> Excel
                </button>
              </div>
            )}
          </div>

          {m && (
            <div style={{ display: "grid", gap: 12 }}>
              {["Cash", "UPI", "Other"].map((method) => {
                const val = m.payment_methods[method] || 0;
                const pct = Math.round((val / maxMethod) * 100);
                return (
                  <div key={method}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem", marginBottom: 4 }}>
                      <strong>{method}</strong>
                      <span>{formatMoney(val)}</span>
                    </div>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${val > 0 ? Math.max(4, pct) : 0}%` }} />
                    </div>
                  </div>
                );
              })}
              <div className="muted" style={{ fontSize: "0.84rem", marginTop: 4 }}>
                Total Month Tiffins: <strong>{m.total_quantity}</strong> ({m.morning_quantity} Morning, {m.night_quantity} Night)
              </div>
            </div>
          )}
        </div>

        {/* Outstanding Balances */}
        <div className="card">
          <div className="section-header">
            <h3 style={{ margin: 0, fontSize: "1rem" }}>Pending Customer Dues</h3>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("customers")}>
              <Users size={14} /> Customers
            </button>
          </div>
          {!outstanding?.customers?.length ? (
            <div className="empty-state" style={{ padding: "18px 8px" }}>
              All customer accounts are settled!
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th className="num">Due</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {outstanding.customers.slice(0, 6).map((row) => (
                    <tr key={row.customer_id}>
                      <td>
                        <strong>{row.customer_name}</strong>
                        {row.phone && <div className="muted" style={{ fontSize: "0.78rem" }}>{row.phone}</div>}
                      </td>
                      <td className="num" style={{ fontWeight: 700, color: "var(--amber)" }}>
                        {formatMoney(row.outstanding)}
                      </td>
                      <td className="num">
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() =>
                            onRecordPayment({
                              customer_id: row.customer_id,
                              amount: row.outstanding,
                            })
                          }
                        >
                          <IndianRupee size={13} /> Pay
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Yearly Summary */}
      {yearly && (
        <div className="card">
          <div className="section-header">
            <h3 style={{ margin: 0, fontSize: "1rem" }}>Yearly Performance ({yearly.year})</h3>
            <div className="toolbar">
              <button className="btn btn-secondary btn-sm" onClick={() => setYear((y) => y - 1)}>
                &lt; {year - 1}
              </button>
              <button className="btn btn-secondary btn-sm" onClick={() => setYear((y) => y + 1)}>
                {year + 1} &gt;
              </button>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th className="num">Tiffins</th>
                  <th style={{ minWidth: 120 }}>Trend</th>
                  <th className="num">Billed</th>
                  <th className="num">Collected</th>
                  <th className="num">Pending</th>
                </tr>
              </thead>
              <tbody>
                {yearly.months.map((mo) => (
                  <tr key={mo.month}>
                    <td><strong>{mo.month_name}</strong></td>
                    <td className="num">{mo.total_quantity}</td>
                    <td>
                      <div className="bar-track">
                        <div
                          className="bar-fill"
                          style={{
                            width: `${mo.revenue_generated > 0 ? Math.max(4, Math.round((mo.revenue_generated / maxMonthRev) * 100)) : 0}%`,
                          }}
                        />
                      </div>
                    </td>
                    <td className="num">{formatMoney(mo.revenue_generated)}</td>
                    <td className="num" style={{ color: "var(--green)" }}>{formatMoney(mo.amount_collected)}</td>
                    <td className="num" style={{ color: mo.pending > 0 ? "var(--amber)" : "var(--muted)" }}>
                      {formatMoney(mo.pending)}
                    </td>
                  </tr>
                ))}
                <tr style={{ background: "var(--surface-alt)", fontWeight: 700 }}>
                  <td>Total</td>
                  <td className="num">{yearly.totals.total_quantity}</td>
                  <td></td>
                  <td className="num">{formatMoney(yearly.totals.revenue_generated)}</td>
                  <td className="num" style={{ color: "var(--green)" }}>{formatMoney(yearly.totals.amount_collected)}</td>
                  <td className="num">{formatMoney(yearly.totals.pending)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
