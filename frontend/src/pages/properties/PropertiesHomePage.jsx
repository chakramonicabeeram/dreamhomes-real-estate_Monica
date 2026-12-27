import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { formatPrice, getPropertyImageUrl } from "../../services/api";

function extractList(payload, keys) {
  if (Array.isArray(payload)) return payload;
  for (const key of keys) {
    if (Array.isArray(payload?.[key])) return payload[key];
    if (Array.isArray(payload?.data?.[key])) return payload.data[key];
  }
  if (Array.isArray(payload?.data)) return payload.data;
  return [];
}

async function getFirstOk(paths) {
  for (const path of paths) {
    try {
      const res = await api.get(path);
      if (res != null) return res;
    } catch (err) {
      const status = err?.status ?? err?.response?.status;
      if (status && status !== 404) throw err;
    }
  }
  return null;
}

async function postFirstOk(paths, body) {
  let lastErr;
  for (const path of paths) {
    try {
      return await api.post(path, body);
    } catch (err) {
      lastErr = err;
      const status = err?.status ?? err?.response?.status;
      if (status && status !== 404) throw err;
    }
  }
  throw lastErr || new Error("Could not submit enquiry.");
}

export default function PropertiesHomePage() {
  const [properties, setProperties] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [enquiry, setEnquiry] = useState({
    full_name: "",
    phone: "",
    email: "",
    preferred_type: "",
    notes: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [flash, setFlash] = useState(null);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        setLoading(true);
        setError("");

        const [propRes, projRes] = await Promise.all([
          getFirstOk(["/api/properties", "/properties"]),
          getFirstOk(["/api/projects", "/projects"]),
        ]);

        if (!active) return;

        const propList = extractList(propRes, ["properties", "items", "results"]);
        const projList = extractList(projRes, ["projects", "items", "results"]);

        setProperties(propList.slice(0, 6));
        setProjects(projList);
      } catch (err) {
        if (!active) return;
        setError(err?.message || "Unable to load properties.");
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, []);

  function onEnquiryChange(e) {
    const { name, value } = e.target;
    setEnquiry((prev) => ({ ...prev, [name]: value }));
  }

  async function onEnquirySubmit(e) {
    e.preventDefault();
    setFlash(null);
    setSubmitting(true);
    try {
      await postFirstOk(
        ["/api/inquiries", "/inquiries", "/api/enquiries", "/enquiries"],
        enquiry
      );
      setFlash({
        type: "success",
        message: "Enquiry submitted. Our team will contact you shortly.",
      });
      setEnquiry({
        full_name: "",
        phone: "",
        email: "",
        preferred_type: "",
        notes: "",
      });
    } catch (err) {
      setFlash({
        type: "danger",
        message: err?.message || "Failed to submit enquiry.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="portal-wrap">
      <section className="hero-banner">
        <span className="eyebrow">Master Township &amp; Property Inventory</span>
        <h1>Discover Your Next Home at Dream Homes</h1>
        <p>
          Explore plots, villas, apartments, and commercial spaces with
          transparent availability, site visits, and booking workflows.
        </p>
        <div className="row-actions" style={{ marginTop: 20, gap: 12 }}>
          <Link className="btn btn-gold" to="/properties/list">
            Browse Properties
          </Link>
          <Link className="btn btn-outline" to="/login">
            Portal Login
          </Link>
        </div>
      </section>

      <div className="page-heading">
        <div>
          <span className="eyebrow">Featured Inventory</span>
          <h1 className="admin-title">Latest Properties</h1>
        </div>
        <Link className="btn btn-outline" to="/properties/list">
          View All Properties
        </Link>
      </div>

      {loading ? (
        <div className="panel" style={{ marginBottom: 32 }}>
          <p className="muted" style={{ margin: 0 }}>Loading properties...</p>
        </div>
      ) : error ? (
        <div className="flash-item flash-danger" style={{ marginBottom: 32 }}>
          {error}
        </div>
      ) : properties.length > 0 ? (
        <div className="grid-3" style={{ marginBottom: 32 }}>
          {properties.map((prop) => {
            const id = prop.id || prop._id;
            const imgSrc = getPropertyImageUrl(prop);
            return (
              <article key={id} className="prop-card">
                {imgSrc && (
                  <img
                    src={imgSrc}
                    alt={prop.title || "Property"}
                    onError={(e) => {
                      e.currentTarget.style.display = "none";
                    }}
                  />
                )}
                <div className="prop-card-body">
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <span className="badge-soft">{prop.property_type || "Unit"}</span>
                    <span className="muted" style={{ fontSize: 12, fontWeight: 700 }}>
                      {prop.status || "Available"}
                    </span>
                  </div>
                  <h2 className="section-title" style={{ margin: "4px 0 0" }}>
                    {prop.title}
                  </h2>
                  <p className="muted" style={{ margin: 0, fontSize: 13 }}>
                    {[prop.location, prop.city].filter(Boolean).join(", ")}
                    {prop.property_code ? ` (${prop.property_code})` : ""}
                  </p>
                  <p className="muted" style={{ margin: 0, fontSize: 13 }}>
                    {prop.area_sqft ? `${prop.area_sqft} sq ft` : ""}
                    {prop.phase ? ` • ${prop.phase}` : ""}
                  </p>
                  <div
                    style={{
                      marginTop: "auto",
                      paddingTop: 12,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <span className="prop-price">
                      {formatPrice(prop.price ?? prop.base_price)}
                    </span>
                    <Link className="btn btn-primary" to={`/properties/${id}`}>
                      Details
                    </Link>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="panel" style={{ marginBottom: 32 }}>
          <p className="muted" style={{ margin: 0 }}>
            No properties added yet. Sign in as an administrator or sales manager
            to add property units.
          </p>
        </div>
      )}

      <div className="grid-2">
        <div className="panel">
          <span className="eyebrow">Active Developments</span>
          <h2 className="section-title" style={{ marginTop: 4 }}>
            Projects
          </h2>
          {projects.length > 0 ? (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Name</th>
                    <th>City</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {projects.map((proj, idx) => (
                    <tr key={proj.id || proj.project_code || idx}>
                      <td>{proj.project_code || proj.code || "—"}</td>
                      <td>{proj.project_name || proj.name || "—"}</td>
                      <td>{proj.city || "—"}</td>
                      <td>
                        <span className="badge-soft">
                          {proj.project_status || proj.status || "Active"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="muted" style={{ margin: 0 }}>
              No active projects listed yet.
            </p>
          )}
        </div>

        <div className="panel">
          <span className="eyebrow">Direct Enquiry</span>
          <h2 className="section-title" style={{ marginTop: 4 }}>
            Request Call Back
          </h2>
          <form onSubmit={onEnquirySubmit} style={{ display: "grid", gap: 12 }}>
            <div>
              <label htmlFor="enq-name">Full Name *</label>
              <input
                id="enq-name"
                className="form-control"
                type="text"
                name="full_name"
                required
                minLength={2}
                placeholder="Your Full Name"
                value={enquiry.full_name}
                onChange={onEnquiryChange}
              />
            </div>
            <div>
              <label htmlFor="enq-phone">Phone Number *</label>
              <input
                id="enq-phone"
                className="form-control"
                type="tel"
                name="phone"
                required
                placeholder="Phone Number"
                value={enquiry.phone}
                onChange={onEnquiryChange}
              />
            </div>
            <div>
              <label htmlFor="enq-email">Email Address (for auto-confirmation)</label>
              <input
                id="enq-email"
                className="form-control"
                type="email"
                name="email"
                placeholder="you@example.com"
                value={enquiry.email}
                onChange={onEnquiryChange}
              />
            </div>
            <div>
              <label htmlFor="enq-type">Preferred Property Type</label>
              <input
                id="enq-type"
                className="form-control"
                type="text"
                name="preferred_type"
                placeholder="Plot, Villa, Apartment"
                value={enquiry.preferred_type}
                onChange={onEnquiryChange}
              />
            </div>
            <div>
              <label htmlFor="enq-notes">Notes</label>
              <textarea
                id="enq-notes"
                className="form-control"
                name="notes"
                rows={3}
                placeholder="Budget or requirement notes"
                value={enquiry.notes}
                onChange={onEnquiryChange}
              />
            </div>
            {flash && (
              <div className={`flash-item flash-${flash.type}`}>{flash.message}</div>
            )}
            <button className="btn btn-gold" type="submit" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit Enquiry"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}