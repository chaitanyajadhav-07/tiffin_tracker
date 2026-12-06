import { useState } from "react";
import { X } from "lucide-react";
import { api } from "../api";
import { newIdempotencyKey, todayISO } from "../utils";

export default function PaymentModal({ customers, initial, onClose, onSaved, notify }) {
  const isEdit = Boolean(initial?.id);
  const [customerId, setCustomerId] = useState(
    initial?.customer_id ? String(initial.customer_id) : customers[0] ? String(customers[0].id) : ""
  );
  const [amount, setAmount] = useState(initial?.amount ? String(initial.amount) : "");
  const [paymentDate, setPaymentDate] = useState(initial?.payment_date || todayISO());
  const [paymentMethod, setPaymentMethod] = useState(initial?.payment_method || "Cash");
  const [billingMonth, setBillingMonth] = useState(
    initial?.billing_month || todayISO().slice(0, 7)
  );
  const [notes, setNotes] = useState(initial?.notes || "");
  const [idempotencyKey] = useState(() => newIdempotencyKey());
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      if (isEdit) {
        await api.updatePayment(initial.id, {
          amount: Number(amount),
          payment_date: paymentDate,
          payment_method: paymentMethod,
          billing_month: billingMonth,
          notes: notes.trim() || null,
        });
        notify("Payment updated");
      } else {
        await api.createPayment({
          customer_id: Number(customerId),
          amount: Number(amount),
          payment_date: paymentDate,
          payment_method: paymentMethod,
          billing_month: billingMonth,
          notes: notes.trim() || null,
          idempotency_key: idempotencyKey,
        });
        notify("Payment recorded");
      }
      onSaved();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{isEdit ? "Edit Payment" : "Record Payment"}</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Customer</label>
            <select
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              disabled={isEdit}
              required
            >
              <option value="" disabled>
                Select customer
              </option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.customer_name} {c.status === "Inactive" ? "(Inactive)" : ""}
                </option>
              ))}
            </select>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Amount (₹)</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="e.g. 1500"
                required
              />
            </div>
            <div className="form-group">
              <label>Payment Method</label>
              <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                <option value="Cash">Cash</option>
                <option value="UPI">UPI</option>
                <option value="Other">Other</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Payment Date</label>
              <input
                type="date"
                value={paymentDate}
                onChange={(e) => setPaymentDate(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label>Billing Month</label>
              <input
                type="month"
                value={billingMonth}
                onChange={(e) => setBillingMonth(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Notes (optional)</label>
            <input
              type="text"
              maxLength={300}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. GPay from Rahul, settled Nov bill"
            />
          </div>

          <div className="toolbar" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving || !customerId}>
              {saving ? "Saving..." : isEdit ? "Save Changes" : "Save Payment"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
