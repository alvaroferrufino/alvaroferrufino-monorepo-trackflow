(function (root) {
  "use strict";
  const configured = root.NEXT_PUBLIC_TELEMETRY_ENDPOINT ||
    (typeof root.document !== "undefined" &&
      root.document.documentElement?.dataset.telemetryEndpoint) ||
    (typeof root.document !== "undefined" &&
      root.document.querySelector('meta[name="trackflow-telemetry-endpoint"]')?.content) ||
    (typeof root.localStorage !== "undefined" &&
      root.localStorage.getItem("trackflow-telemetry-endpoint"));
  root.NEXT_PUBLIC_TELEMETRY_ENDPOINT = configured ||
    `${root.location?.origin || "http://localhost:3001"}/api/telemetry/events`;
})(typeof window !== "undefined" ? window : globalThis);
