import api, { TOKEN_STORAGE_KEY, fetchAuthenticatedBlobUrl } from "./api";

export const authService = {
  async register(payload) {
    const { data } = await api.post("/api/auth/register", payload);
    if (data.access_token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    }
    return data;
  },

  async login(payload) {
    const { data } = await api.post("/api/auth/login", payload);
    if (data.access_token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    }
    return data;
  },

  async logout() {
    try {
      await api.post("/api/auth/logout");
    } catch {
      // Clear local session regardless of server reachability
    } finally {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  },

  async getMe() {
    const { data } = await api.get("/api/auth/me");
    return data;
  },

  async getProfile() {
    const { data } = await api.get("/api/profile");
    return data;
  },

  async updateProfile(payload) {
    const { data } = await api.put("/api/profile", payload);
    return data;
  },

  async changePassword(payload) {
    const { data } = await api.put("/api/profile/password", payload);
    return data;
  },

  async uploadAvatar(file) {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await api.post("/api/profile/avatar", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async fetchAvatarUrl() {
    return fetchAuthenticatedBlobUrl("/api/profile/avatar");
  },
};
