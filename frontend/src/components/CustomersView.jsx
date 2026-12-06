import { useEffect, useState } from "react";
import { Edit2, History, Plus, Power, Trash2, X } from "lucide-react";
import { api } from "../api";
import { formatDateNice, formatMoney, todayISO } from "../utils";

function CustomerFormModal({ initial, onClose, onSaved, notify }) {
  const isEdit = Boolean(initial?.id);
  const [name, setName] = useState(initial?.customer_name || "");
  const [phone, setPhone] = useState(initial?.phone || "");
  const [address, setAddress] = useState(initial?.address || "");
  const [morningPrice, setMorningPrice] = useState(
    initial?.morning_price !== undefined ? String(initial.morning_price) : "60"
  );
  const [nightPrice, setNightPrice] = useState(
    initial?.night_price !== undefined ? String(initial.night_price) : "60"
  );
  const [joiningDate, setJoiningDate] = useState(initial?.joining_date || todayISO());
  const [status, setStatus] = useState(initial?.status || "Active");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const payload = {
        customer_name: name.trim(),
        phone: phone.trim() || null,
        address: address.trim() || null,
        morning_price: Number(morningPrice),
        night_price: Number(nightPrice),
        joining_date: joiningDate || null,
        status,
      };
      if (isEdit) {
        await api.updateCustomer(initial.id, payload);
        notify("Customer updated");
      } else {
        await api.createCustomer(payload);
        notify("Customer added");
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
          <h3>{isEdit ? "Edit Customer" : "Add Customer"}</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Customer Name</label>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} required autoFocus />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Phone</label>
              <input type="text" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Optional" />
            </div>
            <div className="form-group">
              <label>Joining Date</label>
              <input type="date" value={joiningDate} onChange={(e) => setJoiningDate(e.target.value)} />
            </div>
          </div>

          <div className="form-group">
            <label>Address</label>
            <input type="text" value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Optional" />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Morning Price (₹)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={morningPrice}
                onChange={(e) => setMorningPrice(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label>Night Price (₹)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={nightPrice}
                onChange={(e) => setNightPrice(e.target.value)}
                required
              />
            </div>
          </div>

          {isEdit && (
            <div className="muted" style={{ fontSize: "0.82rem", marginBottom: 12 }}>
              Note: Changing prices only affects future daily entries; past records keep their original snapshot.
            </div>
          )}

          <div className="form-group">
            <label>Status</label>
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </div>

          <div className="toolbar" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : isEdit ? "Save Changes" : "Add Customer"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function CustomerHistoryModal({ customerId, onClose, notify }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    api
      .customerHistory(customerId)
      .then(setData)
      .catch((err) => {
        notify(err.message, true);
        onClose();
      });
  }, [customerId]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{data ? `${data.customer.customer_name} — Billing History` : "Loading history..."}</h3>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        {data && (
          <>
            <div className="muted" style={{ fontSize: "0.86rem", marginBottom: 14 }}>
              Rates: {formatMoney(data.customer.morning_price)} Morning · {formatMoney(data.customer.night_price)} Night
              {data.customer.phone ? ` · ${data.customer.phone}` : ""}
            </div>
            {data.months.length === 0 ? (
              <div className="empty-state">No deliveries or payments recorded yet.</div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Month</th>
                      <th className="num">Tiffins</th>
                      <th className="num">Billed</th>
                      <th className="num">Paid</th>
                      <th className="num">Balance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.months.map((m) => (
                      <tr key={m.month}>
                        <td><strong>{m.month}</strong></td>
                        <td className="num">{m.tiffins}</td>
                        <td className="num">{formatMoney(m.billed)}</td>
                        <td className="num" style={{ color: "var(--green)" }}>{formatMoney(m.paid)}</td>
                        <td className="num" style={{ fontWeight: 700, color: m.balance > 0 ? "var(--amber)" : "var(--green)" }}>
                          {formatMoney(m.balance)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default function CustomersView({ notify, onCustomersChanged }) {
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(null);
  const [creating, setCreating] = useState(false);
  const [historyId, setHistoryId] = useState(null);

  async function load() {
    setLoading(true);
    try {
      const list = await api.listCustomers({ search, status: statusFilter });
      setCustomers(list);
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [search, statusFilter]);

  async function handleToggleStatus(c) {
    const next = c.status === "Active" ? "Inactive" : "Active";
    try {
      await api.setCustomerStatus(c.id, next);
      notify(`${c.customer_name} marked ${next}`);
      load();
      onCustomersChanged();
    } catch (err) {
      notify(err.message, true);
    }
  }

  async function handleDelete(c) {
    if (!window.confirm(`Delete "${c.customer_name}"? (Customers with history must be marked Inactive instead.)`)) {
      return;
    }
    try {
      await api.deleteCustomer(c.id);
      notify(`${c.customer_name} deleted`);
      load();
      onCustomersChanged();
    } catch (err) {
      notify(err.message, true);
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="section-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="section-title">Customers</h2>
          <div className="muted" style={{ fontSize: "0.88rem" }}>
            Manage customer profiles, morning/night pricing, and account history
          </div>
        </div>
        <button className="btn btn-primary" onClick={() => setCreating(true)}>
          <Plus size={16} /> Add Customer
        </button>
      </div>

      <div className="card">
        <div className="toolbar" style={{ marginBottom: 14 }}>
          <input
            type="search"
            placeholder="Search by customer name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ minWidth: 220 }}
          />
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="Active">Active Only</option>
            <option value="Inactive">Inactive Only</option>
          </select>
        </div>

        {loading ? (
          <div className="empty-state">Loading customers...</div>
        ) : customers.length === 0 ? (
          <div className="empty-state">No customers match your filter.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Contact</th>
                  <th className="num">Morning</th>
                  <th className="num">Night</th>
                  <th>Joined</th>
                  <th>Status</th>
                  <th className="num">Actions</th>
                </tr>
              </thead>
              <tbody>
                {customers.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <strong>{c.customer_name}</strong>
                      {c.address && <div className="muted" style={{ fontSize: "0.8rem" }}>{c.address}</div>}
                    </td>
                    <td>{c.phone || <span className="muted">-</span>}</td>
                    <td className="num">{formatMoney(c.morning_price)}</td>
                    <td className="num">{formatMoney(c.night_price)}</td>
                    <td>{formatDateNice(c.joining_date)}</td>
                    <td>
                      <span className={`badge ${c.status === "Active" ? "badge-active" : "badge-inactive"}`}>
                        {c.status}
                      </span>
                    </td>
                    <td className="num">
                      <div className="toolbar" style={{ justifyContent: "flex-end", gap: 6 }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => setHistoryId(c.id)}
                          title="View billing history"
                        >
                          <History size={14} /> History
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => setEditing(c)}
                          title="Edit customer"
                        >
                          <Edit2 size={14} />
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleToggleStatus(c)}
                          title={c.status === "Active" ? "Mark Inactive" : "Mark Active"}
                        >
                          <Power size={14} />
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(c)}
                          title="Delete customer"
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

      {(creating || editing) && (
        <CustomerFormModal
          initial={editing}
          onClose={() => {
            setCreating(false);
            setEditing(null);
          }}
          onSaved={() => {
            load();
            onCustomersChanged();
          }}
          notify={notify}
        />
      )}

      {historyId && <CustomerHistoryModal customerId={historyId} onClose={() => setHistoryId(null)} notify={notify} />}
    </div>
  );
}
