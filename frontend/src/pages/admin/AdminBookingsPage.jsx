import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import "../../styles/admin_style.css";

const STATUS_OPTIONS = ["Pending Approval", "Confirmed", "Booked", "Rejected", "Cancelled"];

export default function AdminBookingsPage() {
  const { user } = useAuth();
  const role = (user?.role || "").toLowerCase();
  const canApprove = ["super_admin", "admin", "sales_manager"].includes(role);
  const canPay = ["super_admin", "admin", "accounts_exec"].includes(role);

  const [bookings, setBookings] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [payInputs, setPayInputs] = useState({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadBookings(nextStatus = statusFilter) {
    const params = new URLSearchParams();
    if (nextStatus) params.set("status", nextStatus);
    const data = await apiRequest(`/api/admin/bookings?${params.toString()}`);
    setBookings(data.bookings || []);
  }

  useEffect(() => {
    loadBookings(statusFilter).catch((err) => setError(err.message));
  }, [statusFilter]);

  async function handleStatus(bookingId, nextStatus) {
    setMessage("");
    setError("");
    try {
      const res = await apiRequest(`/api/admin/bookings/${bookingId}/status`, {
        method: "POST",
        body: JSON.stringify({ status: nextStatus }),
      });
      setMessage(res.message);
      await loadBookings();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handlePay(e, bookingId) {
    e.preventDefault();
    setMessage("");
    setError("");
    const current = payInputs[bookingId] || { amount: "", payment_mode: "UPI", reference_no: "" };
    try {
      const res = await apiRequest(`/api/admin/bookings/${bookingId}/payments`, {
        method: "POST",
        body: JSON.stringify(current),
      });
      setMessage(res.message);
      setPayInputs((prev) => ({ ...prev, [bookingId]: { amount: "", payment_mode: "UPI", reference_no: "" } }));
      await loadBookings();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Sales &amp; Finance</span>
          <h1 className="admin-title">Bookings &amp; Payments</h1>
        </div>
        <Link className="btn btn-outline" to="/admin/dashboard">
          Back to Dashboard
        </Link>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="panel">
        <div className="admin-filters">
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Booking Statuses</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Property</th>
                <th>Customer</th>
                <th>Paid</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {bookings.length === 0 ? (
                <tr>
                  <td colSpan={6} className="muted">
                    No bookings found.
                  </td>
                </tr>
              ) : (
                bookings.map((b) => {
                  const pVal = payInputs[b.id] || { amount: "", payment_mode: "UPI", reference_no: "" };
                  return (
                    <tr key={b.id}>
                      <td>
                        <strong>{b.booking_code}</strong>
                      </td>
                      <td>{b.property_title}</td>
                      <td>{b.customer_name}</td>
                      <td>₹ {Number(b.total_paid || 0).toLocaleString()}</td>
                      <td>
                        <span className="badge-soft">{b.status}</span>
                      </td>
                      <td>
                        <div className="row-actions">
                          {canApprove && (
                            <>
                              <button
                                type="button"
                                className="btn-sm btn-approve"
                                onClick={() => handleStatus(b.id, "Confirmed")}
                              >
                                Approve
                              </button>
                              <button
                                type="button"
                                className="btn-sm btn-reject"
                                onClick={() => handleStatus(b.id, "Rejected")}
                              >
                                Reject
                              </button>
                            </>
                          )}
                          {canPay && (
                            <form className="inline-form row-actions" onSubmit={(e) => handlePay(e, b.id)}>
                              <input
                                style={{ width: 110 }}
                                className="form-control"
                                type="number"
                                step="0.01"
                                min="1"
                                required
                                placeholder="₹ Amt"
                                value={pVal.amount}
                                onChange={(e) =>
                                  setPayInputs((prev) => ({
                                    ...prev,
                                    [b.id]: { ...pVal, amount: e.target.value },
                                  }))
                                }
                              />
                              <select
                                style={{ width: 100 }}
                                className="form-select"
                                value={pVal.payment_mode}
                                onChange={(e) =>
                                  setPayInputs((prev) => ({
                                    ...prev,
                                    [b.id]: { ...pVal, payment_mode: e.target.value },
                                  }))
                                }
                              >
                                <option value="UPI">UPI</option>
                                <option value="NEFT">NEFT</option>
                                <option value="Card">Card</option>
                                <option value="Cash">Cash</option>
                              </select>
                              <button className="btn-sm btn-gold" type="submit">
                                Pay
                              </button>
                            </form>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}