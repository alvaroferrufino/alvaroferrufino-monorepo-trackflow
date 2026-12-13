(function (root) {
  "use strict";

  const BATCH_SIZE = 20;
  const FLUSH_INTERVAL_MS = 10_000;
  const MAX_RETRIES = 3;
  const SCHEMA_VERSION = "1.0";
  const RETRY_BASE_MS = 250;
  const queue = [];
  let timer = null;
  let sessionId = null;
  let sessionUserId = null;
  let inFlight = false;

  function uuid() {
    if (root.crypto?.randomUUID) return root.crypto.randomUUID();
    if (root.crypto?.getRandomValues) {
      const bytes = new Uint8Array(16);
      root.crypto.getRandomValues(bytes);
      bytes[6] = (bytes[6] & 0x0f) | 0x40;
      bytes[8] = (bytes[8] & 0x3f) | 0x80;
      const hex = [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
      return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
    }
    throw new Error("Secure UUID generation is unavailable");
  }

  function endpoint() {
    return root.NEXT_PUBLIC_TELEMETRY_ENDPOINT || "";
  }

  function authenticatedUserId() {
    const token = root.TrackFlowAuth?.getToken?.();
    if (!token) return null;
    try {
      const payload = JSON.parse(root.atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
      return typeof payload.sub === "string" && payload.sub.length > 0 ? payload.sub : null;
    } catch {
      return null;
    }
  }

  function syncSession() {
    const userId = authenticatedUserId();
    if (userId !== sessionUserId) {
      sessionUserId = userId;
      sessionId = userId ? uuid() : null;
    }
  }

  function scheduleFlush() {
    if (timer !== null || queue.length === 0) return;
    timer = root.setTimeout(() => {
      timer = null;
      void flushWithRetry();
    }, FLUSH_INTERVAL_MS);
  }

  function retryDelay(attempt) {
    return RETRY_BASE_MS * (2 ** (attempt - 1));
  }

  function wait(ms) {
    return new Promise((resolve) => root.setTimeout(resolve, ms));
  }

  async function postBatch(batch) {
    const url = endpoint();
    if (!url) return false;
    try {
      const response = await root.fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ events: batch }),
        keepalive: true,
      });
      return response.ok;
    } catch {
      return false;
    }
  }

  async function flushWithRetry() {
    if (inFlight || queue.length === 0) return;
    inFlight = true;
    const batch = queue.splice(0, queue.length);
    if (timer !== null) {
      root.clearTimeout(timer);
      timer = null;
    }
    try {
      for (let attempt = 1; attempt <= MAX_RETRIES + 1; attempt += 1) {
        if (await postBatch(batch)) return;
        if (attempt <= MAX_RETRIES) await wait(retryDelay(attempt));
      }
    } finally {
      inFlight = false;
      if (queue.length >= BATCH_SIZE) void flushWithRetry();
      else scheduleFlush();
    }
  }

  function flushWithBeacon() {
    if (queue.length === 0 || typeof root.navigator?.sendBeacon !== "function") return;
    const url = endpoint();
    if (!url) return;
    const batch = queue.splice(0, queue.length);
    if (timer !== null) {
      root.clearTimeout(timer);
      timer = null;
    }
    const body = new Blob([JSON.stringify({ events: batch })], { type: "application/json" });
    if (!root.navigator.sendBeacon(url, body)) queue.unshift(...batch);
  }

  function onVisibilityChange() {
    if (root.document?.visibilityState === "hidden") flushWithBeacon();
  }

  function track(eventType, properties) {
    if (typeof eventType !== "string" || !/^[a-z][a-z0-9]*(_[a-z0-9]+)+$/.test(eventType)) return;
    if (!properties || typeof properties !== "object" || Array.isArray(properties)) return;
    syncSession();
    queue.push({
      eventId: uuid(),
      timestamp: new Date().toISOString(),
      sessionId,
      userId: sessionUserId,
      event_type: eventType,
      schemaVersion: SCHEMA_VERSION,
      requestId: uuid(),
      properties: { ...properties },
    });
    if (queue.length >= BATCH_SIZE) void flushWithRetry();
    else scheduleFlush();
  }

  if (root.document?.addEventListener) {
    root.document.addEventListener("visibilitychange", onVisibilityChange);
    root.addEventListener?.("pagehide", flushWithBeacon);
  }

  const service = { track };
  if (typeof module !== "undefined" && module.exports) module.exports = service;
  root.TrackFlowTelemetry = service;
})(typeof window !== "undefined" ? window : globalThis);
