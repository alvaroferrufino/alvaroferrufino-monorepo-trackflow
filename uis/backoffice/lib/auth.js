(function (root) {
  "use strict";
  const TOKEN_KEY = "trackflow_access_token";
  const LEGACY_KEYS = [["localStorage", "access_token"], ["sessionStorage", "access_token"]];
  function getToken() {
    const preferred = root.localStorage?.getItem(TOKEN_KEY);
    if (preferred) return preferred;
    for (const [storeName, key] of LEGACY_KEYS) {
      const token = root[storeName]?.getItem(key);
      if (token) return token;
    }
    return null;
  }
  function authHeaders(extra = {}) {
    const headers = { ...extra };
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    return headers;
  }
  function clearToken() {
    root.localStorage?.removeItem(TOKEN_KEY);
    for (const [storeName, key] of LEGACY_KEYS) root[storeName]?.removeItem(key);
  }
  function isValidToken(token) {
    if (!token) return false;
    try {
      const parts = token.split(".");
      if (parts.length !== 3) return false;
      const payload = JSON.parse(root.atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
      return typeof payload.exp === "number" && payload.exp * 1000 > Date.now();
    } catch { return false; }
  }
  function loginUrl(next = root.location.pathname + root.location.search) {
    const path = root.location.pathname;
    const inventoryIndex = path.indexOf("/inventory/");
    const loginPath = inventoryIndex >= 0 ? `${path.slice(0, inventoryIndex)}/login.html` : "login.html";
    return loginPath + "?next=" + encodeURIComponent(next);
  }
  function guard() {
    const token = getToken();
    if (!isValidToken(token)) {
      if (token) root.TrackFlowTelemetry?.track("session_expired", { reason: "token_expired" });
      clearToken();
      root.location.replace(loginUrl());
      return false;
    }
    return true;
  }
  function safeNext(value) {
    if (!value || !value.startsWith("/") || value.startsWith("//") || value.includes("\\")) return "./";
    try {
      const url = new URL(value, root.location.origin);
      if (url.origin !== root.location.origin || !(url.pathname.startsWith("/backoffice/") || url.pathname.startsWith("/inventory/"))) return "./";
      return url.pathname + url.search + url.hash;
    } catch { return "./"; }
  }
  const auth = { TOKEN_KEY, getToken, authHeaders, clearToken, isValidToken, guard, loginUrl, safeNext };
  if (typeof module !== "undefined" && module.exports) module.exports = auth;
  root.TrackFlowAuth = auth;
})(typeof window !== "undefined" ? window : globalThis);
