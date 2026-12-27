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

const PROPERTY_TYPES = [
  "Plot",
  "Villa",
  "Apartment",
  "Independent House",
  "Commercial",
  "Shop",
  "Office",
];

const PROPERTY_STATUSES = [
  "Available",
  "Booking Pending Approval",
  "Reserved",
  "Booked",
  "Sold",
];

const FACINGS = ["North", "South", "East", "West", "North-East"];

export default function PropertiesListPage() {
  const [filters, setFilters] = useState({
    q: "",
    project_id: "",
    type: "",
    status: "",
    phase: "",
    sector: "",
    facing: "",
    min_price: "",
    max_price: "",
    min_area: "",
    max_area: "",
  });
  const [applied, setApplied] = useState(filters);
  const [projects, setProjects] = useState([]);
  const [properties, setProperties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadProjects() {
      for (const path of ["/api/projects", "/projects"]) {
        try {
          const res = await api.get(path);
          if (!active) return;
          setProjects(extractList(res, ["projects", "items", "results"]));
          return;
        } catch (err) {
          const status = err?.status ?? err?.response?.status;
          if (status && status !== 404) return;
        }
      }
    }
    loadProjects();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    async function loadProperties() {
      setLoading(true);
      setError("");
      try {
        let res = null;
        for (const path of ["/api/properties", "/properties"]) {
          try {
            res = await api.get(path, { params: applied });
            break;
          } catch (err) {
            const status = err?.status ?? err?.response?.status;
            if (status && status !== 404) throw err;
          }
        }
        if (!active) return;
        setProperties(extractList(res, ["properties", "items", "results"]));
      } catch (err) {
        if (!active) return;
        setError(err?.message || "Failed to load properties.");
      } finally {
        if (active) setLoading(false);
      }
    }
    loadProperties();
    return () => {
      active = false;
    };
  }, [applied]);

  function onChange(e) {
    const { name, value } = e.target;
    setFilters((prev) => ({ ...prev, [name]: value }));
  }

  function onSubmit(e) {
    e.preventDefault();
    setApplied({ ...filters });
  }

  function onReset() {
    const cleared = {
      q: "",
      project_id: "",
      type: "",
      status: "",
      phase: "",
      sector: "",
      facing: "",
      min_price: "",
      max_price: "",
      min_area: "",
      max_area: "",
    };
    setFilters(cleared);
    setApplied(cleared);
  }

  return (
    <div className="portal-wrap">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Inventory Catalog</span>
          <h1 className="admin-title">Properties</h1>
        </div>
        <div className="row-actions">
          <Link className="btn btn-gold" to="/properties/create">
            Add Property
          </Link>
          <Link className="btn btn-outline" to="/admin/dashboard">
            Admin Dashboard
          </Link>
        </div>
      </div>

      <form
        className="panel admin-filters"
        onSubmit={onSubmit}
        style={{ marginBottom: 24 }}
      >
        <input
          type="text"
          name="q"
          value={filters.q}
          onChange={onChange}
          placeholder="Search title, code, location, city"
        />
        <select
          name="project_id"
          value={filters.project_id}
          onChange={onChange}
        >
          <option value="">All Projects</option>
          {projects.map((proj) => (
            <option key={proj.id} value={proj.id}>
              {proj.project_name || proj.name}
            </option>
          ))}
        </select>
        <select name="type" value={filters.type} onChange={onChange}>
          <option value="">All Types</option>
          {PROPERTY_TYPES.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
        <select name="status" value={filters.status} onChange={onChange}>
          <option value="">All Statuses</option>
          {PROPERTY_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <input
          type="text"
          name="phase"
          value={filters.phase}
          onChange={onChange}
          placeholder="Phase"
        />
        <input
          type="text"
          name="sector"
          value={filters.sector}
          onChange={onChange}
          placeholder="Sector"
        />
        <select name="facing" value={filters.facing} onChange={onChange}>
          <option value="">Any Facing</option>
          {FACINGS.map((f) => (
            <option key={f} value={f}>
              {f}
            </option>
          ))}
        </select>
        <input
          type="number"
          step="1000"
          min="0"
          name="min_price"
          value={filters.min_price}
          onChange={onChange}
          placeholder="Min Price (₹)"
        />
        <input
          type="number"
          step="1000"
          min="0"
          name="max_price"
          value={filters.max_price}
          onChange={onChange}
          placeholder="Max Price (₹)"
        />
        <input
          type="number"
          step="10"
          min="0"
          name="min_area"
          value={filters.min_area}
          onChange={onChange}
          placeholder="Min Area (sq ft)"
        />
        <input
          type="number"
          step="10"
          min="0"
          name="max_area"
          value={filters.max_area}
          onChange={onChange}
          placeholder="Max Area (sq ft)"
        />
        <div className="row-actions">
          <button className="btn btn-primary" type="submit">
            Filter
          </button>
          <button className="btn btn-outline" type="button" onClick={onReset}>
            Reset
          </button>
        </div>
      </form>

      {loading ? (
        <div className="panel">
          <p className="muted" style={{ margin: 0 }}>Loading properties...</p>
        </div>
      ) : error ? (
        <div className="flash-item flash-danger">{error}</div>
      ) : properties.length > 0 ? (
        <div className="grid-3">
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
                    {prop.facing ? ` • ${prop.facing}` : ""}
                  </p>
                  <div
                    style={{
                      marginTop: "auto",
                      paddingTop: 12,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                      flexWrap: "wrap",
                    }}
                  >
                    <span className="prop-price">
                      {formatPrice(prop.price ?? prop.base_price)}
                    </span>
                    <div className="row-actions">
                      <Link className="btn btn-primary" to={`/properties/${id}`}>
                        View Unit
                      </Link>
                      <Link className="btn btn-outline" to={`/properties/${id}/edit`}>
                        Edit
                      </Link>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="panel">
          <p className="muted" style={{ margin: 0 }}>
            No properties match your current filter.
          </p>
        </div>
      )}
    </div>
  );
}