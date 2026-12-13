(function (root) {
  "use strict";
  root.NEXT_PUBLIC_TELEMETRY_ENDPOINT = root.NEXT_PUBLIC_TELEMETRY_ENDPOINT ||
    "http://localhost:8000/telemetry/events";
})(typeof window !== "undefined" ? window : globalThis);
