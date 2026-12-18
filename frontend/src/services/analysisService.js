import api, { fetchAuthenticatedBlobUrl } from "./api";

export const analysisService = {
  async getDashboardStats(period = "all") {
    const { data } = await api.get("/api/dashboard/stats", { params: { period } });
    return data;
  },

  // Image Analysis
  async uploadImageAnalysis(file) {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await api.post("/api/image-analysis/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async runImageAnalysis(analysisId) {
    const { data } = await api.post(`/api/image-analysis/${analysisId}/analyze`);
    return data;
  },

  async generateImageAnalysisReport(analysisId) {
    const { data } = await api.post(`/api/image-analysis/${analysisId}/report`);
    return data;
  },

  async deleteImageAnalysis(analysisId) {
    const { data } = await api.delete(`/api/image-analysis/${analysisId}`);
    return data;
  },

  async fetchImageAnalysisFileUrl(analysisId) {
    return fetchAuthenticatedBlobUrl(`/api/image-analysis/${analysisId}/file`);
  },

  // Document Analysis
  async uploadDocumentAnalysis(file) {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await api.post("/api/document-analysis/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async runDocumentAnalysis(analysisId) {
    const { data } = await api.post(`/api/document-analysis/${analysisId}/analyze`);
    return data;
  },

  async generateDocumentAnalysisReport(analysisId) {
    const { data } = await api.post(`/api/document-analysis/${analysisId}/report`);
    return data;
  },

  async deleteDocumentAnalysis(analysisId) {
    const { data } = await api.delete(`/api/document-analysis/${analysisId}`);
    return data;
  },

  async fetchDocumentAnalysisFileUrl(analysisId) {
    return fetchAuthenticatedBlobUrl(`/api/document-analysis/${analysisId}/file`);
  },

  // Image Investigation
  async uploadImageInvestigation(file) {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await api.post("/api/image-investigation/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async runImageInvestigation(investigationId) {
    const { data } = await api.post(`/api/image-investigation/${investigationId}/analyze`);
    return data;
  },

  async generateImageInvestigationReport(investigationId) {
    const { data } = await api.post(`/api/image-investigation/${investigationId}/report`);
    return data;
  },

  async deleteImageInvestigation(investigationId) {
    const { data } = await api.delete(`/api/image-investigation/${investigationId}`);
    return data;
  },

  async fetchImageInvestigationFileUrl(investigationId) {
    return fetchAuthenticatedBlobUrl(`/api/image-investigation/${investigationId}/file`);
  },

  // Settings
  async getSettingsStatus() {
    const { data } = await api.get("/api/settings/status");
    return data;
  },

  async testGeminiKey(apiKey) {
    const { data } = await api.post("/api/settings/gemini-key/test", {
      api_key: apiKey || null,
    });
    return data;
  },

  async updateGeminiKey(apiKey) {
    const { data } = await api.put("/api/settings/gemini-key", {
      api_key: apiKey,
    });
    return data;
  },

  async deleteGeminiKey() {
    const { data } = await api.delete("/api/settings/gemini-key");
    return data;
  },
};
