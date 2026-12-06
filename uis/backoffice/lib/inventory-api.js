(function (root) {
  "use strict";
  class ApiError extends Error {
    constructor(status, message, detail) { super(message); this.name = "ApiError"; this.status = status; this.detail = detail; }
  }
  function errorMessage(status, payload) {
    if (status >= 500) return "El servidor no está disponible o ha fallado. Inténtalo de nuevo en unos minutos.";
    const detail = payload?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((item) => item?.msg).filter(Boolean).join("; ") || "Revisa los campos enviados.";
    if (typeof payload?.message === "string") return payload.message;
    if (typeof payload?.error === "string") return payload.error;
    return `No se pudo completar la operación (HTTP ${status}).`;
  }
  function createInventoryApi(options = {}) {
    const apiOrigin = (options.apiOrigin || root.TrackFlowApiConfig.resolveApiOrigin()).replace(/\/$/, "");
    const fetchImpl = options.fetch || root.fetch.bind(root);
    async function request(path, init = {}) {
      const token = root.TrackFlowAuth.getToken();
      const headers = { ...(init.body ? { "Content-Type": "application/json" } : {}), ...(init.headers || {}) };
      if (token) headers.Authorization = `Bearer ${token}`;
      let response;
      try { response = await fetchImpl(`${apiOrigin}/api/inventory${path}`, { ...init, headers }); }
      catch { throw new ApiError(0, `No se puede conectar con la API. Comprueba que esté disponible en ${apiOrigin}.`); }
      let payload = null;
      try { payload = response.status === 204 ? null : await response.json(); } catch { /* Non-JSON response */ }
      if (!response.ok) {
        const error = new ApiError(response.status, errorMessage(response.status, payload), payload?.detail);
        if (response.status === 401) { root.TrackFlowAuth.clearToken(); root.location.replace(root.TrackFlowAuth.loginUrl()); }
        throw error;
      }
      return payload;
    }
    return {
      listProducts: () => request("/products"),
      createInboundOrder: (payload) => request("/orders/inbound", { method: "POST", body: JSON.stringify(payload) }),
      createOutboundOrder: (payload) => request("/orders/outbound", { method: "POST", body: JSON.stringify(payload) }),
      listOrders: () => request("/orders"),
    };
  }
  const api = { ApiError, createInventoryApi, errorMessage };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.TrackFlowInventoryApi = api;
})(typeof window !== "undefined" ? window : globalThis);
