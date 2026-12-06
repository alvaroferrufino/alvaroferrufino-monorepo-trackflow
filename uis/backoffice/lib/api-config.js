(function (root) {
  "use strict";
  function resolveApiOrigin() {
    const configured = root.TRACKFLOW_API_BASE_URL || root.TRACKFLOW_API_URL ||
      root.document?.querySelector('meta[name="trackflow-api-base-url"]')?.content ||
      root.localStorage?.getItem("trackflow-api-base-url");
    // All backoffice pages use the same-origin proxy. Direct calls from a
    // Codespaces port to port 8000 trigger cross-origin preflights and fail
    // under the API's restricted CORS policy.
    if (!configured && root.location?.origin) return root.location.origin;
    const origin = configured ? new URL(configured, root.location.origin) : new URL(root.location.origin);
    if (!configured) {
      if (["localhost", "127.0.0.1"].includes(origin.hostname)) {
        origin.protocol = "http:"; origin.hostname = "localhost"; origin.port = "8000";
      } else if (origin.hostname.endsWith(".app.github.dev")) {
        origin.hostname = origin.hostname.replace(/-\d+(?=\.app\.github\.dev$)/, "-8000");
      } else origin.port = "8000";
    }
    return origin.origin + origin.pathname.replace(/\/$/, "");
  }
  const config = { resolveApiOrigin };
  if (typeof module !== "undefined" && module.exports) module.exports = config;
  root.TrackFlowApiConfig = config;
})(typeof window !== "undefined" ? window : globalThis);
