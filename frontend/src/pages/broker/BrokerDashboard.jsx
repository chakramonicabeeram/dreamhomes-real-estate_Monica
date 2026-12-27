import { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import "../../styles/customer_style.css";

export default function BrokerDashboard() {
  const [bookings, setBookings] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function loadBookings(nextStatus = statusFilter) {
    setError("");
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (nextStatus) params.set("status", nextStatus);
      const query = params.toString();
      const data = await apiRequest(
        `/api/portal/broker-dashboard${query ? `?${query}` : ""}`
      );
      setBookings(data.bookings || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadBookings(statusFilter);
  }, [statusFilter]);

  return (
    <div className="customer-container">
      <h2>Broker / Channel Partner Dashboard</h2>
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="filter-bar">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All Statuses</option>
          <option value="Pending Approval">Pending Approval</option>
          <option value="Confirmed">Confirmed</option>
          <option value="Booked">Booked</option>
          <option value="Rejected">Rejected</option>
          <option value="Cancelled">Cancelled</option>
        </select>
      </div>

      {loading ? (
        <p>Loading referred bookings...</p>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Property</th>
              <th>Customer</th>
              <th>Amount</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {bookings.map((b) => (
              <tr key={b.id}>
                <td>{b.booking_code}</td>
                <td>{b.property_title}</td>
                <td>{b.customer_name}</td>
                <td>₹{Number(b.booking_amount || 0).toLocaleString()}</td>
                <td>{b.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}