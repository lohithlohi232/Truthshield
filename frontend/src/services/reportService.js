import api, { fetchAuthenticatedBlobUrl } from "./api";

export const reportService = {
  async getStats() {
    const { data } = await api.get("/api/reports/stats");
    return data;
  },

  async listReports({ search = "", analysisType = "all", dateRange = "all" } = {}) {
    const { data } = await api.get("/api/reports", {
      params: {
        search: search || undefined,
        analysis_type: analysisType,
        date_range: dateRange,
      },
    });
    return data;
  },

  async getReportDetail(reportId) {
    const { data } = await api.get(`/api/reports/${reportId}`);
    return data;
  },

  async fetchPreviewPdfUrl(reportId) {
    return fetchAuthenticatedBlobUrl(`/api/reports/${reportId}/preview`);
  },

  async fetchSourcePreviewUrl(reportId) {
    return fetchAuthenticatedBlobUrl(`/api/reports/${reportId}/source-preview`);
  },

  async downloadReportPdf(reportId, filename) {
    const response = await api.get(`/api/reports/${reportId}/download`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(response.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename || `${reportId}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
