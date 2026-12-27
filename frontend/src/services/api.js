import { apiRequest } from "../api/client";

const BACKEND_ORIGIN =
  (typeof import.meta !== "undefined" && import.meta.env?.VITE_API_ORIGIN) ||
  "http://127.0.0.1:5000";

function buildUrl(path, params) {
  if (!params || typeof params !== "object") return path;
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.append(key, String(value));
    }
  }
  const query = search.toString();
  if (!query) return path;
  return `${path}${path.includes("?") ? "&" : "?"}${query}`;
}

function request(method, path, { params, body } = {}) {
  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;
  return apiRequest(buildUrl(path, params), {
    method,
    body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
  });
}

export function formatPrice(value, currency = "INR") {
  if (value === null || value === undefined || value === "") return "Price on request";
  const numeric = Number(String(value).replace(/[^0-9.-]+/g, ""));
  if (Number.isNaN(numeric)) return String(value);

  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(numeric);
  } catch {
    return `₹${numeric.toLocaleString("en-IN")}`;
  }
}

export function resolveMediaUrl(path) {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${BACKEND_ORIGIN}${normalized}`;
}

export function getPropertyImageUrl(propertyOrImage) {
  if (!propertyOrImage) return "/static/uploads/properties/8fcdd8cfa5464b4db98be8cea37c0414.png";

  let raw = "";
  if (typeof propertyOrImage === "string") {
    raw = propertyOrImage;
  } else if (Array.isArray(propertyOrImage.images) && propertyOrImage.images.length > 0) {
    const first = propertyOrImage.images[0];
    raw = typeof first === "string" ? first : first?.url || first?.image_url || first?.path || "";
  } else {
    raw =
      propertyOrImage.image_url ||
      propertyOrImage.image ||
      propertyOrImage.thumbnail ||
      propertyOrImage.cover_image ||
      "";
  }

  if (!raw) return resolveMediaUrl("/static/uploads/properties/8fcdd8cfa5464b4db98be8cea37c0414.png");
  if (/^https?:\/\//i.test(raw)) return raw;
  if (raw.startsWith("/")) return resolveMediaUrl(raw);
  if (raw.startsWith("static/")) return resolveMediaUrl(`/${raw}`);
  return resolveMediaUrl(`/static/uploads/properties/${raw}`);
}

const api = {
  request,
  get: (path, config) => request("GET", path, config),
  post: (path, body, config) => request("POST", path, { ...config, body }),
  put: (path, body, config) => request("PUT", path, { ...config, body }),
  patch: (path, body, config) => request("PATCH", path, { ...config, body }),
  delete: (path, config) => request("DELETE", path, config),
};

export default api;