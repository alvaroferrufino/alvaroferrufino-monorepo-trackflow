(function (root) {
  "use strict";

  const BATCH_SIZE = 20;
  const FLUSH_INTERVAL_MS = 10_000;
  const MAX_RETRIES = 3;
  const SCHEMA_VERSION = "1.0";
  const RETRY_BASE_MS = 250;
  const PERSISTENCE_KEY = "trackflow.telemetry.pending.v1";
  const PERSISTENCE_TTL_MS = 24 * 60 * 60 * 1000;
  const PERSISTENCE_MAX_EVENTS = 100;
  const EVENT_DEBOUNCE_MS = 10_000;
  const LIST_VIEW_THROTTLE_MS = 30_000;
  // Keep this producer-side allowlist synchronized with docs/telemetry/event-schemas.json.
  const PROPERTY_ALLOWLISTS = {
    inbound_order_created: ["warehouse", "client_id", "product_id", "product_category", "quantity", "order_id", "actor_role"],
    outbound_order_created: ["warehouse", "client_id", "product_id", "product_category", "quantity", "order_id", "actor_role"],
    stock_threshold_triggered: ["warehouse", "client_id", "product_id", "product_category", "quantity", "threshold", "threshold_rule_id"],
    direct_stock_edit_rejected: ["warehouse", "client_id", "product_id", "product_category", "quantity", "actor_role", "reason_code"],
    inventory_discrepancy_detected: ["warehouse", "client_id", "product_id", "product_category", "quantity", "system_quantity", "quantity_delta", "audit_id"],
    inventory_list_viewed: ["warehouse", "client_id", "product_id", "product_category", "quantity", "filter_count", "result_count_bucket"],
    product_sku_lookup_performed: ["warehouse", "client_id", "product_id", "product_category", "quantity", "outcome", "duration_ms"],
    inbound_order_validation_failed: ["warehouse", "client_id", "product_id", "product_category", "quantity", "reason_code", "field_group"],
    outbound_order_validation_failed: ["warehouse", "client_id", "product_id", "product_category", "quantity", "reason_code", "field_group"],
    login_succeeded: ["auth_method", "outcome", "actor_role"],
    login_failed: ["auth_method", "reason_code", "outcome"],
    session_expired: ["reason"],
    access_denied: ["route_family", "reason_code", "role"],
    api_request_slow: ["route_family", "method", "status_code", "duration_ms", "threshold_ms"],
    api_request_failed: ["route_family", "method", "status_code", "failure_class"],
    api_validation_rejected: ["route_family", "method", "reason_code", "field_group"],
    backoffice_action_failed: ["module", "action", "failure_class", "request_id"],
    backoffice_module_opened: ["module", "entry_point"],
    inventory_order_form_abandoned: ["order_type", "step", "warehouse", "elapsed_seconds_bucket"],
    supplier_record_created: ["supplier_id", "country", "category", "status"],
    incident_analysis_completed: ["analysis_id_hash", "total_count", "valid_count", "invalid_count", "duration_ms"],
    user_profile_updated: ["user_id_hash", "field_groups", "actor_role"],
    web_vital_measured: ["metric", "value", "route_family", "page"],
  };
  const queue = [];
  let timer = null;
  let sessionId = null;
  let sessionUserId = null;
  let inFlight = false;
  const lastEmittedAt = new Map();

  function shouldEmit(eventType, key, interval) {
    const now = Date.now();
    const id = `${eventType}:${key}`;
    const last = lastEmittedAt.get(id) || 0;
    if (now - last < interval) return false;
    lastEmittedAt.set(id, now);
    return true;
  }

  function restorePending() {
    try {
      const stored = root.sessionStorage?.getItem(PERSISTENCE_KEY);
      if (!stored) return;
      const parsed = JSON.parse(stored);
      if (!Array.isArray(parsed)) return;
      const now = Date.now();
      for (const item of parsed.slice(-PERSISTENCE_MAX_EVENTS)) {
        if (!item || typeof item.savedAt !== "number" || now - item.savedAt > PERSISTENCE_TTL_MS) continue;
        const event = item.event;
        if (!event || !Object.prototype.hasOwnProperty.call(PROPERTY_ALLOWLISTS, event.event_type)) continue;
        if (!event.properties || typeof event.properties !== "object" || Array.isArray(event.properties)) continue;
        const allowed = new Set(PROPERTY_ALLOWLISTS[event.event_type]);
        event.properties = Object.fromEntries(Object.entries(event.properties).filter(([key]) => allowed.has(key)));
        queue.push(event);
      }
    } catch { /* Storage may be unavailable, disabled, or corrupt. */ }
  }

  function persistPending(events) {
    try {
      if (!root.sessionStorage) return;
      const existing = JSON.parse(root.sessionStorage.getItem(PERSISTENCE_KEY) || "[]");
      const retained = Array.isArray(existing) ? existing.filter((item) =>
        item && typeof item.savedAt === "number" && Date.now() - item.savedAt <= PERSISTENCE_TTL_MS
      ) : [];
      const knownIds = new Set(retained.map((item) => item.event?.eventId));
      const additions = events.filter((event) => !knownIds.has(event.eventId))
        .map((event) => ({ savedAt: Date.now(), event }));
      root.sessionStorage.setItem(PERSISTENCE_KEY,
        JSON.stringify([...retained, ...additions].slice(-PERSISTENCE_MAX_EVENTS)));
    } catch { /* Quota/privacy mode: delivery remains best-effort. */ }
  }

  function removePersisted(events) {
    try {
      if (!root.sessionStorage) return;
      const ids = new Set(events.map((event) => event.eventId));
      const existing = JSON.parse(root.sessionStorage.getItem(PERSISTENCE_KEY) || "[]");
      if (!Array.isArray(existing)) return;
      const remaining = existing.filter((item) => !ids.has(item?.event?.eventId));
      if (remaining.length) root.sessionStorage.setItem(PERSISTENCE_KEY, JSON.stringify(remaining));
      else root.sessionStorage.removeItem(PERSISTENCE_KEY);
    } catch { /* Storage is optional. */ }
  }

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
        if (await postBatch(batch)) {
          removePersisted(batch);
          return;
        }
        if (attempt <= MAX_RETRIES) await wait(retryDelay(attempt));
      }
      persistPending(batch);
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
    persistPending(batch);
    if (timer !== null) {
      root.clearTimeout(timer);
      timer = null;
    }
    const body = new Blob([JSON.stringify({ events: batch })], { type: "application/json" });
    if (!root.navigator.sendBeacon(url, body)) queue.unshift(...batch);
    else persistPending(batch);
  }

  function onVisibilityChange() {
    if (root.document?.visibilityState === "hidden") flushWithBeacon();
  }

  function track(eventType, properties) {
    if (!Object.prototype.hasOwnProperty.call(PROPERTY_ALLOWLISTS, eventType)) return;
    if (!properties || typeof properties !== "object" || Array.isArray(properties)) return;
    if (eventType === "backoffice_module_opened" &&
      !shouldEmit(eventType, properties.module, EVENT_DEBOUNCE_MS)) return;
    if (eventType === "inventory_list_viewed" &&
      !shouldEmit(eventType, "inventory", LIST_VIEW_THROTTLE_MS)) return;
    const allowed = new Set(PROPERTY_ALLOWLISTS[eventType]);
    const safeProperties = Object.fromEntries(Object.entries(properties).filter(([key]) => allowed.has(key)));
    if (eventType === "session_expired" && !["token_expired", "unauthorized_response"].includes(safeProperties.reason)) return;
    if (eventType === "inventory_list_viewed") {
      safeProperties.warehouse ??= null;
      safeProperties.client_id ??= null;
      safeProperties.product_id ??= null;
      safeProperties.product_category ??= null;
      safeProperties.quantity ??= null;
    }
    if (eventType === "web_vital_measured") {
      if (!Number.isFinite(safeProperties.value) || safeProperties.value < 0) return;
      if (!["CLS", "FCP", "INP", "LCP", "TTFB"].includes(safeProperties.metric)) return;
    }
    if (eventType === "login_failed" && !["invalid_credentials", "request_failed", "network_error"].includes(safeProperties.reason_code)) return;
    syncSession();
    queue.push({
      eventId: uuid(),
      timestamp: new Date().toISOString(),
      sessionId,
      userId: sessionUserId,
      event_type: eventType,
      schemaVersion: SCHEMA_VERSION,
      requestId: uuid(),
      properties: safeProperties,
    });
    if (queue.length >= BATCH_SIZE) void flushWithRetry();
    else scheduleFlush();
  }

   function trackOrderFormAbandonment({ orderType, warehouse, step, startedAt }) {
     if (!['inbound', 'outbound'].includes(orderType)) return;
     const elapsed = Math.max(0, Math.floor((Date.now() - startedAt) / 1000));
     const elapsedBucket = elapsed <= 10 ? '0_10' : elapsed <= 30 ? '11_30' : elapsed <= 60 ? '31_60' : '61_plus';
     track('inventory_order_form_abandoned', {
       order_type: orderType,
       warehouse: ['los_angeles', 'zaragoza'].includes(warehouse) ? warehouse : null,
       step: ['form_opened', 'editing', 'review'].includes(step) ? step : 'form_opened',
       elapsed_seconds_bucket: elapsedBucket,
     });
   }

  restorePending();
  if (queue.length > 0) scheduleFlush();
  if (root.document?.addEventListener) {
    root.document.addEventListener("visibilitychange", onVisibilityChange);
    root.addEventListener?.("pagehide", flushWithBeacon);
  }

  function pageContext() {
    const path = root.location?.pathname || "";
    if (path.includes("/inventory/products")) return { page: "inventory_products", route_family: "inventory_products" };
    if (path.includes("/inventory/orders")) return { page: "inventory_orders", route_family: "inventory_orders" };
    if (path.endsWith("login.html")) return { page: "login", route_family: "auth" };
    if (path.endsWith("suppliers.html")) return { page: "suppliers", route_family: "suppliers" };
    if (path.endsWith("incident-manager.html")) return { page: "incidents", route_family: "incidents" };
    return { page: "backoffice_home", route_family: "backoffice_other" };
  }

  if (root.addEventListener) {
    root.addEventListener("error", () => {
      const context = pageContext();
      track("backoffice_action_failed", {
        module: context.page === "inventory_products" || context.page === "inventory_orders" ? "inventory" : context.page === "login" ? "auth" : context.page === "suppliers" ? "suppliers" : context.page === "incidents" ? "incidents" : "other",
        action: "uncaught_error", failure_class: "javascript_error", request_id: null,
      });
    });
    root.addEventListener("unhandledrejection", () => {
      const context = pageContext();
      track("backoffice_action_failed", {
        module: context.page === "inventory_products" || context.page === "inventory_orders" ? "inventory" : context.page === "login" ? "auth" : context.page === "suppliers" ? "suppliers" : context.page === "incidents" ? "incidents" : "other",
        action: "unhandled_rejection", failure_class: "promise_rejection", request_id: null,
      });
    });
  }

  if (root.document?.addEventListener && root.location) {
    const context = pageContext();
    const module = context.page === "inventory_products" || context.page === "inventory_orders" ? "inventory" : context.page === "login" ? "auth" : context.page === "suppliers" ? "suppliers" : context.page === "incidents" ? "incidents" : "other";
    track("backoffice_module_opened", { module, entry_point: "direct_navigation" });
  }

  if (root.PerformanceObserver && root.location) {
    const context = pageContext();
    try {
      const observer = new root.PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.name === "largest-contentful-paint") track("web_vital_measured", { metric: "LCP", value: entry.startTime, ...context });
          if (entry.name === "first-contentful-paint") track("web_vital_measured", { metric: "FCP", value: entry.startTime, ...context });
          if (entry.entryType === "layout-shift" && !entry.hadRecentInput) track("web_vital_measured", { metric: "CLS", value: entry.value, ...context });
          if (entry.entryType === "event" && entry.duration >= 0) track("web_vital_measured", { metric: "INP", value: entry.duration, ...context });
        }
      });
        try {
          observer.observe({ type: "largest-contentful-paint", buffered: true });
          observer.observe({ type: "paint", buffered: true });
          observer.observe({ type: "layout-shift", buffered: true });
          observer.observe({ type: "event", buffered: true, durationThreshold: 40 });
        } catch {
          // Unsupported entry type: keep observing the remaining metrics.
        }
      const navigation = root.performance?.getEntriesByType?.("navigation")?.[0];
      if (navigation) track("web_vital_measured", { metric: "TTFB", value: navigation.responseStart, ...context });
    } catch { /* Unsupported performance entry type; do not break the page. */ }
  }

  const service = { track };
   service.trackOrderFormAbandonment = trackOrderFormAbandonment;
  if (typeof module !== "undefined" && module.exports) module.exports = service;
  root.TrackFlowTelemetry = service;
})(typeof window !== "undefined" ? window : globalThis);
