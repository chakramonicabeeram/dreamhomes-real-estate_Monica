import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/property_style.css";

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

export default function PropertyFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState({
    property_code: "",
    title: "",
    property_type: "Plot",
    project_id: "",
    status: "Available",
    phase: "",
    sector: "",
    facing: "",
    location: "",
    city: "",
    area_sqft: "",
    price: "",
    image_url: "",
    description: "",
  });
  const [imageFile, setImageFile] = useState(null);
  const [galleryFiles, setGalleryFiles] = useState([]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const listRes = await apiRequest("/api/properties");
        setProjects(listRes.projects || []);

        if (isEdit) {
          const detailRes = await apiRequest(`/api/properties/${id}`);
          const p = detailRes.property;
          setForm({
            property_code: p.property_code || "",
            title: p.title || "",
            property_type: p.property_type || "Plot",
            project_id: p.project_id ? String(p.project_id) : "",
            status: p.status || "Available",
            phase: p.phase || "",
            sector: p.sector || "",
            facing: p.facing || "",
            location: p.location || "",
            city: p.city || "",
            area_sqft: p.area_sqft ?? "",
            price: p.price ?? "",
            image_url: p.image_url || "",
            description: p.description || "",
          });
        }
      } catch (err) {
        setError(err.message);
      }
    })();
  }, [id, isEdit]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v ?? ""));
      if (imageFile) fd.append("image_file", imageFile);
      for (const gf of galleryFiles) {
        fd.append("gallery_files", gf);
      }

      const endpoint = isEdit ? `/api/properties/${id}` : "/api/properties";
      const method = isEdit ? "PUT" : "POST";
      const res = await apiRequest(endpoint, { method, body: fd });
      const propId = res.property?.id || id;
      navigate(`/properties/${propId}`, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="property-page">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Inventory Management</span>
          <h1 className="admin-title">{isEdit ? "Edit Property" : "Add New Property"}</h1>
        </div>
        <Link className="btn btn-outline" to="/properties/list">
          Back to Catalog
        </Link>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <form
        className="panel"
        onSubmit={handleSubmit}
        style={{ display: "grid", gap: 14, maxWidth: 900 }}
      >
        <div className="grid-2">
          <div>
            <label htmlFor="prop-code">Property Code *</label>
            <input
              id="prop-code"
              className="form-control"
              type="text"
              required
              placeholder="DH-V-101"
              value={form.property_code}
              onChange={(e) => setForm({ ...form, property_code: e.target.value })}
            />
          </div>
          <div>
            <label htmlFor="prop-title">Title *</label>
            <input
              id="prop-title"
              className="form-control"
              type="text"
              required
              placeholder="Horizon Villa 101"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>
        </div>

        <div className="grid-3">
          <div>
            <label htmlFor="prop-type">Property Type *</label>
            <select
              id="prop-type"
              className="form-select"
              required
              value={form.property_type}
              onChange={(e) => setForm({ ...form, property_type: e.target.value })}
            >
              {PROPERTY_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="prop-project">Project</label>
            <select
              id="prop-project"
              className="form-select"
              value={form.project_id}
              onChange={(e) => setForm({ ...form, project_id: e.target.value })}
            >
              <option value="">Select Project</option>
              {projects.map((proj) => (
                <option key={proj.id} value={proj.id}>
                  {proj.project_name} ({proj.project_code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="prop-status">Status *</label>
            <select
              id="prop-status"
              className="form-select"
              required
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              {PROPERTY_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid-3">
          <div>
            <label>Phase</label>
            <input
              className="form-control"
              type="text"
              placeholder="Phase 1"
              value={form.phase}
              onChange={(e) => setForm({ ...form, phase: e.target.value })}
            />
          </div>
          <div>
            <label>Sector</label>
            <input
              className="form-control"
              type="text"
              placeholder="Sector A"
              value={form.sector}
              onChange={(e) => setForm({ ...form, sector: e.target.value })}
            />
          </div>
          <div>
            <label>Facing</label>
            <input
              className="form-control"
              type="text"
              placeholder="East"
              value={form.facing}
              onChange={(e) => setForm({ ...form, facing: e.target.value })}
            />
          </div>
        </div>

        <div className="grid-3">
          <div>
            <label>Location *</label>
            <input
              className="form-control"
              type="text"
              required
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
            />
          </div>
          <div>
            <label>City *</label>
            <input
              className="form-control"
              type="text"
              required
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
            />
          </div>
          <div>
            <label>Area (sq ft)</label>
            <input
              className="form-control"
              type="number"
              step="0.01"
              min="0"
              value={form.area_sqft}
              onChange={(e) => setForm({ ...form, area_sqft: e.target.value })}
            />
          </div>
        </div>

        <div className="grid-2">
          <div>
            <label>Price (₹) *</label>
            <input
              className="form-control"
              type="number"
              step="0.01"
              min="0"
              required
              value={form.price}
              onChange={(e) => setForm({ ...form, price: e.target.value })}
            />
          </div>
          <div>
            <label>Image URL (optional)</label>
            <input
              className="form-control"
              type="text"
              placeholder="https://..."
              value={form.image_url}
              onChange={(e) => setForm({ ...form, image_url: e.target.value })}
            />
          </div>
        </div>

        <div className="grid-2">
          <div>
            <label>Upload Cover Image</label>
            <input
              className="form-control"
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.gif"
              onChange={(e) => setImageFile(e.target.files?.[0] || null)}
            />
          </div>
          <div>
            <label>Upload Gallery Images (multiple)</label>
            <input
              className="form-control"
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.gif"
              multiple
              onChange={(e) => setGalleryFiles(Array.from(e.target.files || []))}
            />
          </div>
        </div>

        <div>
          <label>Description</label>
          <textarea
            className="form-control"
            rows={4}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
        </div>

        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? "Saving..." : isEdit ? "Save Changes" : "Create Property"}
        </button>
      </form>
    </div>
  );
}