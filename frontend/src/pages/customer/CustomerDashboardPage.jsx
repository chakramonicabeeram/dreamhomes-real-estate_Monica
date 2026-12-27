import { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import "../../styles/customer_style.css";

export default function CustomerDashboardPage() {
  const [bookings, setBookings] = useState([]);
  const [visits, setVisits] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const data = await apiRequest("/api/portal/dashboard");
        setBookings(data.bookings || []);
        setVisits(data.visits || []);
        setNotifications(data.notifications || []);
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  return (
    <div className="customer-container">
      <h2>Customer Dashboard</h2>
      {error && <div className="alert alert-danger">{error}</div>}

      <h3>My Bookings</h3>
      <table className="data-table">
        <thead>
          <tr>
            <th>Code</th>
            <th>Property</th>
            <th>Amount</th>
            <th>Paid</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {bookings.map((b) => (
            <tr key={b.id}>
              <td>{b.booking_code}</td>
              <td>{b.property_title}</td>
              <td>₹{Number(b.booking_amount || 0).toLocaleString()}</td>
              <td>₹{Number(b.total_paid || 0).toLocaleString()}</td>
              <td>{b.status}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Scheduled Site Visits</h3>
      <table className="data-table">
        <thead>
          <tr>
            <th>Property</th>
            <th>Date</th>
            <th>Status</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody>
          {visits.map((v) => (
            <tr key={v.id}>
              <td>{v.property_title}</td>
              <td>{v.visit_date}</td>
              <td>{v.status}</td>
              <td>{v.notes}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Notifications</h3>
      <ul className="notif-list">
        {notifications.map((n) => (
          <li key={n.id}>
            <strong>{n.title}:</strong> {n.message}
          </li>
        ))}
      </ul>
    </div>
  );
}