import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import "../../styles/property_style.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000";

export default function PropertyDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [prop, setProp] = useState(null);
  const [canManage, setCanManage] = useState(false);
  const [tokenAmount, setTokenAmount] = useState("");
  const [bookingNotes, setBookingNotes] = useState("");
  const [visitForm, setVisitForm] = useState({
    visitor_name: "",
    visitor_phone: "",
    visit_date: "",
    notes: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadDetail() {
    const data = await apiRequest(`/api/properties/${id}`);
    setProp(data.property);
    setCanManage(Boolean(data.can_manage));
  }

  useEffect(() => {
    loadDetail().catch((err) => setError(err.message));
  }, [id]);

  async function handleBook(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      const res = await apiRequest(`/api/portal/book/${id}`, {
        method: "POST",
        body: JSON.stringify({ token_amount: tokenAmount, notes: bookingNotes }),
      });
      setMessage(res.message);
      await loadDetail();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleVisit(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      const res = await apiRequest(`/api/portal/visit/${id}`, {
        method: "POST",
        body: JSON.stringify(visitForm),
      });
      setMessage(res.message);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete() {
    try {
      await apiRequest(`/api/properties/${id}`, { method: "DELETE" });
      navigate("/properties/list", { replace: true });
    } catch (err) {
      setError(err.message);
    }
  }

  if (!prop) return <div className="property-page">{error || "Loading property..."}</div>;

  return (
    <div className="property-page">
      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="detail-header">
        <h2>{prop.title}</h2>
        <span>
          {prop.property_code} · {prop.status}
        </span>
      </div>

      {prop.image_src && (
        <img src={`${API_BASE}${prop.image_src}`} alt={prop.title} className="detail-hero-img" />
      )}

      <p>{prop.description}</p>
      <p>
        <strong>Price:</strong> ₹{Number(prop.price || 0).toLocaleString()} | <strong>Area:</strong>{" "}
        {prop.area_sqft || "-"} sq.ft | <strong>Location:</strong> {prop.location}, {prop.city}
      </p>

      {canManage && (
        <div className="actions-row">
          <Link to={`/properties/${prop.id}/edit`} className="btn btn-secondary">
            Edit Property
          </Link>
          <button type="button" className="btn btn-danger" onClick={handleDelete}>
            Delete Property
          </button>
        </div>
      )}

      {user && prop.status === "Available" && (
        <form onSubmit={handleBook} className="card-form">
          <h3>Request Booking</h3>
          <input
            type="number"
            placeholder={`Token / Booking Amount (Default ${prop.price})`}
            value={tokenAmount}
            onChange={(e) => setTokenAmount(e.target.value)}
          />
          <textarea
            placeholder="Booking notes"
            value={bookingNotes}
            onChange={(e) => setBookingNotes(e.target.value)}
          />
          <button type="submit" className="btn btn-primary">
            Submit Booking
          </button>
        </form>
      )}

      <form onSubmit={handleVisit} className="card-form">
        <h3>Schedule Site Visit</h3>
        <input
          type="text"
          placeholder="Visitor Name"
          required
          value={visitForm.visitor_name}
          onChange={(e) => setVisitForm({ ...visitForm, visitor_name: e.target.value })}
        />
        <input
          type="text"
          placeholder="Visitor Phone"
          required
          value={visitForm.visitor_phone}
          onChange={(e) => setVisitForm({ ...visitForm, visitor_phone: e.target.value })}
        />
        <input
          type="datetime-local"
          required
          value={visitForm.visit_date}
          onChange={(e) => setVisitForm({ ...visitForm, visit_date: e.target.value })}
        />
        <textarea
          placeholder="Notes"
          value={visitForm.notes}
          onChange={(e) => setVisitForm({ ...visitForm, notes: e.target.value })}
        />
        <button type="submit" className="btn btn-secondary">
          Schedule Visit
        </button>
      </form>
    </div>
  );
}