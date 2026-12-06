import { useEffect, useMemo, useState } from "react";
import { Calendar, ChevronLeft, ChevronRight, Copy, Plus, Save, X } from "lucide-react";
import { api } from "../api";
import { MONTHS, formatMoney, shiftDateISO, todayISO } from "../utils";

const EXTRA_ITEMS = ["Extra Bhaji", "Extra Chapati", "Extra Rice", "Extra Dal", "Sweet"];
const QUICK_AMOUNTS = [10, 20, 30, 50];

function ExtraAdditionModal({ row, onClose, onApply }) {
  const [note, setNote] = useState(row.extra_note || "");
  const [amount, setAmount] = useState(row.extra_amount > 0 ? String(row.extra_amount) : "");
  const [error, setError] = useState("");

  function appendItem(label) {
    setNote((prev) => {
      const trimmed = prev.trim();
      if (!trimmed) return label;
      const parts = trimmed.split(",").map((p) => p.trim().toLowerCase());
      if (parts.includes(label.toLowerCase())) return prev;
      return `${trimmed}, ${label}`;
    });
  }

  function addQuickAmount(delta) {
    const current = Number(amount) || 0;
    setAmount(String(Number((current + delta).toFixed(2))));
    setError("");
  }

  function handleSubmit(e) {
    e.preventDefault();
    const numericAmount = Number(amount || 0);
    const cleanedNote = note.trim();
    if (numericAmount < 0) {
      setError("Extra amount cannot be negative.");
      return;
    }
    if (cleanedNote && numericAmount <= 0) {
      setError("Please enter the extra charge (₹) for these extra items.");
      return;
    }
    onApply(row.customer_id, numericAmount, cleanedNote || null);
    onClose();
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Extra Addition — {row.customer_name}</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        <p className="muted" style={{ marginTop: 0, fontSize: "0.88rem" }}>
          Add extra bhaji, chapati, or custom add-ons to today&apos;s tiffin entry.
        </p>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Quick Add Items</label>
            <div className="chip-row">
              {EXTRA_ITEMS.map((item) => (
                <button key={item} type="button" className="chip" onClick={() => appendItem(item)}>
                  + {item}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="extra-note">Extra Item Details</label>
            <input
              id="extra-note"
              type="text"
              maxLength={200}
              value={note}
              onChange={(e) => {
                setNote(e.target.value);
                setError("");
              }}
              placeholder="e.g. Extra Bhaji, 2 Chapati"
              autoFocus
            />
          </div>

          <div className="form-group">
            <label htmlFor="extra-amount">Extra Amount (₹)</label>
            <input
              id="extra-amount"
              type="number"
              step="0.01"
              min="0"
              value={amount}
              onChange={(e) => {
                setAmount(e.target.value);
                setError("");
              }}
              placeholder="e.g. 30"
            />
            <div className="chip-row" style={{ marginTop: 8 }}>
              {QUICK_AMOUNTS.map((val) => (
                <button key={val} type="button" className="chip" onClick={() => addQuickAmount(val)}>
                  + ₹{val}
                </button>
              ))}
            </div>
          </div>

          <div className="toolbar" style={{ justifyContent: "space-between", marginTop: 18 }}>
            <button
              type="button"
              className="btn btn-danger btn-sm"
              onClick={() => {
                onApply(row.customer_id, 0, null);
                onClose();
              }}
            >
              Clear Extra
            </button>
            <div className="toolbar">
              <button type="button" className="btn btn-secondary" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary">
                Apply Extra
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function DailyEntryView({ notify, onNavigate }) {
  const [dateStr, setDateStr] = useState(todayISO());
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState("");
  const [dirty, setDirty] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showCal, setShowCal] = useState(false);
  const [calData, setCalData] = useState(null);
  const [extraModalCustomerId, setExtraModalCustomerId] = useState(null);

  const [year, month] = useMemo(() => dateStr.split("-").map(Number), [dateStr]);

  async function loadDay(targetDate) {
    setLoading(true);
    try {
      const data = await api.getDay(targetDate);
      setRows(data.rows);
      setDirty(false);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoading(false);
    }
  }

  async function loadCalendar(y, m) {
    try {
      const data = await api.getCalendar(y, m);
      setCalData(data);
    } catch (err) {
      notify(err.message, true);
    }
  }

  useEffect(() => {
    loadDay(dateStr);
  }, [dateStr]);

  useEffect(() => {
    if (showCal) loadCalendar(year, month);
  }, [showCal, year, month]);

  function recalcRow(r) {
    const morning_amount = Number((r.morning_quantity * r.morning_price).toFixed(2));
    const night_amount = Number((r.night_quantity * r.night_price).toFixed(2));
    const extra_amount = Number(Number(r.extra_amount || 0).toFixed(2));
    const daily_amount = Number((morning_amount + night_amount + extra_amount).toFixed(2));
    return { ...r, morning_amount, night_amount, extra_amount, daily_amount };
  }

  function updateQty(customerId, field, nextVal) {
    const qty = Math.max(0, Math.min(100, Number(nextVal) || 0));
    setRows((prev) =>
      prev.map((r) => (r.customer_id === customerId ? recalcRow({ ...r, [field]: qty }) : r))
    );
    setDirty(true);
  }

  function applyExtra(customerId, extraAmount, extraNote) {
    setRows((prev) =>
      prev.map((r) =>
        r.customer_id === customerId
          ? recalcRow({ ...r, extra_amount: extraAmount, extra_note: extraNote })
          : r
      )
    );
    setDirty(true);
  }

  async function handleCopyPrevious() {
    const prevDate = shiftDateISO(dateStr, -1);
    try {
      const prev = await api.getDay(prevDate);
      const prevMap = new Map(prev.rows.map((r) => [r.customer_id, r]));
      setRows((cur) =>
        cur.map((r) => {
          if (r.status !== "Active") return r;
          const p = prevMap.get(r.customer_id);
          if (!p) return r;
          return recalcRow({
            ...r,
            morning_quantity: p.morning_quantity,
            night_quantity: p.night_quantity,
          });
        })
      );
      setDirty(true);
      notify(`Loaded quantities from ${prevDate} — click Save Day to confirm`);
    } catch (err) {
      notify(err.message, true);
    }
  }

  async function handleSave() {
    setSaving(true);
    try {
      const entries = rows.map((r) => ({
        customer_id: r.customer_id,
        morning_quantity: r.morning_quantity,
        night_quantity: r.night_quantity,
        extra_amount: Number(r.extra_amount || 0),
        extra_note: r.extra_note || null,
      }));
      const saved = await api.saveDay(dateStr, entries);
      setRows(saved.rows);
      setDirty(false);
      if (showCal) loadCalendar(year, month);
      notify(`Saved deliveries for ${dateStr}`);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setSaving(false);
    }
  }

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return q ? rows.filter((r) => r.customer_name.toLowerCase().includes(q)) : rows;
  }, [rows, search]);

  const totals = useMemo(() => {
    return rows.reduce(
      (acc, r) => {
        acc.morning += r.morning_quantity;
        acc.night += r.night_quantity;
        acc.extra += Number(r.extra_amount || 0);
        acc.amount += r.daily_amount;
        return acc;
      },
      { morning: 0, night: 0, extra: 0, amount: 0 }
    );
  }, [rows]);

  const extraModalRow = rows.find((r) => r.customer_id === extraModalCustomerId) || null;
  const daysInMonth = new Date(year, month, 0).getDate();
  const firstWeekday = new Date(year, month - 1, 1).getDay();

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="section-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="section-title">Daily Tiffin Entry</h2>
          <div className="muted" style={{ fontSize: "0.88rem" }}>
            Enter morning/night quantities and any extra bhaji, chapati, or add-on items.
          </div>
        </div>

        <div className="toolbar">
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setDateStr((d) => shiftDateISO(d, -1))}
            title="Previous day"
          >
            <ChevronLeft size={16} />
          </button>
          <input type="date" value={dateStr} onChange={(e) => e.target.value && setDateStr(e.target.value)} />
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setDateStr((d) => shiftDateISO(d, 1))}
            title="Next day"
          >
            <ChevronRight size={16} />
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => setDateStr(todayISO())}>
            Today
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => setShowCal((v) => !v)}>
            <Calendar size={15} /> {showCal ? "Hide Calendar" : "Calendar"}
          </button>
        </div>
      </div>

      {showCal && calData && (
        <div className="card">
          <div className="section-header" style={{ marginBottom: 10 }}>
            <strong>
              {MONTHS[month - 1]} {year}
            </strong>
            <span className="muted" style={{ fontSize: "0.82rem" }}>
              Green days have saved deliveries
            </span>
          </div>
          <div className="cal-grid">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
              <div key={d} className="cal-head">
                {d}
              </div>
            ))}
            {Array.from({ length: firstWeekday }).map((_, idx) => (
              <div key={`pad-${idx}`} />
            ))}
            {Array.from({ length: daysInMonth }).map((_, idx) => {
              const dayNum = idx + 1;
              const iso = `${year}-${String(month).padStart(2, "0")}-${String(dayNum).padStart(2, "0")}`;
              const info = calData.days?.[iso];
              return (
                <button
                  key={iso}
                  type="button"
                  className={`cal-day ${info ? "has-data" : ""} ${iso === dateStr ? "selected" : ""}`}
                  onClick={() => setDateStr(iso)}
                >
                  <span style={{ fontWeight: 700, fontSize: "0.85rem" }}>{dayNum}</span>
                  {info && (
                    <span style={{ fontSize: "0.72rem", color: "var(--green)", fontWeight: 600 }}>
                      {info.morning}M / {info.night}N
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}

      <div className="card">
        <div className="section-header">
          <div className="toolbar" style={{ flex: 1 }}>
            <input
              type="search"
              placeholder="Filter customer by name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ maxWidth: 280, width: "100%" }}
            />
          </div>
          <div className="toolbar">
            <button className="btn btn-secondary btn-sm" onClick={handleCopyPrevious} disabled={rows.length === 0}>
              <Copy size={14} /> Copy Previous Day
            </button>
            <button className="btn btn-primary btn-sm" onClick={handleSave} disabled={saving || rows.length === 0}>
              <Save size={14} /> {saving ? "Saving..." : "Save Day"}
            </button>
          </div>
        </div>

        {loading ? (
          <div className="empty-state">Loading daily sheet...</div>
        ) : rows.length === 0 ? (
          <div className="empty-state">
            <p>No active customers yet.</p>
            <button className="btn btn-primary" onClick={() => onNavigate("customers")}>
              Add Your First Customer
            </button>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Customer</th>
                  <th>Morning Qty</th>
                  <th>Night Qty</th>
                  <th>Extra (Bhaji / Chapati)</th>
                  <th className="num">Day Amount</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((r) => {
                  const hasExtra = Number(r.extra_amount || 0) > 0 || Boolean(r.extra_note);
                  return (
                    <tr key={r.customer_id}>
                      <td>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <strong>{r.customer_name}</strong>
                          {r.status === "Inactive" && <span className="badge badge-inactive">Inactive</span>}
                        </div>
                        <div className="muted" style={{ fontSize: "0.8rem" }}>
                          Rates: {formatMoney(r.morning_price)} M · {formatMoney(r.night_price)} N
                        </div>
                      </td>
                      <td>
                        <div className="stepper">
                          <button
                            type="button"
                            onClick={() => updateQty(r.customer_id, "morning_quantity", r.morning_quantity - 1)}
                          >
                            -
                          </button>
                          <input
                            type="number"
                            min={0}
                            max={100}
                            value={r.morning_quantity}
                            onChange={(e) => updateQty(r.customer_id, "morning_quantity", e.target.value)}
                          />
                          <button
                            type="button"
                            onClick={() => updateQty(r.customer_id, "morning_quantity", r.morning_quantity + 1)}
                          >
                            +
                          </button>
                        </div>
                      </td>
                      <td>
                        <div className="stepper">
                          <button
                            type="button"
                            onClick={() => updateQty(r.customer_id, "night_quantity", r.night_quantity - 1)}
                          >
                            -
                          </button>
                          <input
                            type="number"
                            min={0}
                            max={100}
                            value={r.night_quantity}
                            onChange={(e) => updateQty(r.customer_id, "night_quantity", e.target.value)}
                          />
                          <button
                            type="button"
                            onClick={() => updateQty(r.customer_id, "night_quantity", r.night_quantity + 1)}
                          >
                            +
                          </button>
                        </div>
                      </td>
                      <td>
                        {hasExtra ? (
                          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                            <button
                              type="button"
                              className="extra-pill"
                              onClick={() => setExtraModalCustomerId(r.customer_id)}
                              title="Edit extra bhaji / chapati"
                            >
                              + {formatMoney(r.extra_amount)}
                              {r.extra_note ? ` · ${r.extra_note}` : ""}
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              style={{ padding: "4px 6px" }}
                              onClick={() => applyExtra(r.customer_id, 0, null)}
                              title="Remove extra"
                              aria-label="Remove extra"
                            >
                              <X size={13} />
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => setExtraModalCustomerId(r.customer_id)}
                          >
                            <Plus size={14} /> Extra
                          </button>
                        )}
                      </td>
                      <td className="num" style={{ fontWeight: 700 }}>
                        {formatMoney(r.daily_amount)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {rows.length > 0 && (
        <div className="sticky-save-bar">
          <div style={{ display: "flex", gap: 18, flexWrap: "wrap", alignItems: "center" }}>
            <span>
              <strong>{totals.morning}</strong> Morning
            </span>
            <span>
              <strong>{totals.night}</strong> Night
            </span>
            {totals.extra > 0 && (
              <span>
                Extras: <strong>{formatMoney(totals.extra)}</strong>
              </span>
            )}
            <span>
              Total: <strong>{formatMoney(totals.amount)}</strong>
            </span>
            {dirty && (
              <span style={{ color: "#fbbf24", fontSize: "0.85rem", fontWeight: 700 }}>
                • Unsaved changes
              </span>
            )}
          </div>
          <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
            <Save size={16} /> {saving ? "Saving..." : "Save Day"}
          </button>
        </div>
      )}

      {extraModalRow && (
        <ExtraAdditionModal
          row={extraModalRow}
          onClose={() => setExtraModalCustomerId(null)}
          onApply={applyExtra}
        />
      )}
    </div>
  );
}
