import axios from "axios";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const TOKEN_STORAGE_KEY = "ts_access_token";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 90000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const reqUrl = error?.config?.url || "";
    if (status === 401 && !reqUrl.includes("/api/auth/login") && !reqUrl.includes("/api/auth/register")) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      window.dispatchEvent(new CustomEvent("ts:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(error, fallback = "An unexpected error occurred.") {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
    }
  }
  if (error?.code === "ERR_NETWORK" || !error?.response) {
    return "Unable to reach the TruthShield AI backend server. Please verify the backend is running.";
  }
  return error?.message || fallback;
}

export async function fetchAuthenticatedBlobUrl(endpoint) {
  const response = await api.get(endpoint, { responseType: "blob" });
  return URL.createObjectURL(response.data);
}

export default api;
