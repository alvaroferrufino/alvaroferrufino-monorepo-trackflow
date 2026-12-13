const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../lib/telemetry.js"), "utf8");

function createTelemetry(options = {}) {
  const listeners = {};
  const documentListeners = {};
  const storage = options.storage || new Map();
  let uuidCounter = 0;
  const root = {
    NEXT_PUBLIC_TELEMETRY_ENDPOINT: options.endpoint || "http://localhost:3001/api/telemetry/events",
    crypto: { randomUUID: () => `event-${++uuidCounter}` },
    TrackFlowAuth: { getToken: () => options.token || null },
    atob: (value) => Buffer.from(value, "base64").toString("binary"),
    document: {
      visibilityState: "visible",
      addEventListener: (name, callback) => { documentListeners[name] = callback; },
    },
    navigator: { sendBeacon: options.sendBeacon || (() => true) },
    sessionStorage: {
      getItem: (key) => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, String(value)),
      removeItem: (key) => storage.delete(key),
    },
    addEventListener: (name, callback) => { listeners[name] = callback; },
    setTimeout: options.setTimeout || setTimeout,
    clearTimeout: options.clearTimeout || clearTimeout,
    fetch: options.fetch || (async () => ({ ok: true })),
  };
  const context = { window: root, module: { exports: {} }, Blob, URL, console };
  vm.runInNewContext(source, context);
  return { service: root.TrackFlowTelemetry, root, listeners, documentListeners, storage };
}

test("track assigns envelope fields at capture and sends pending batch with sendBeacon", async () => {
  let beaconUrl;
  let beaconPayload;
  const tokenPayload = Buffer.from(JSON.stringify({ sub: "user-42" })).toString("base64url");
  const token = `header.${tokenPayload}.signature`;
  const telemetry = createTelemetry({
    token,
    sendBeacon: (url, body) => { beaconUrl = url; beaconPayload = body; return true; },
  });
  const beforeCapture = Date.now();

  telemetry.service.track("backoffice_module_opened", { module: "inventory" });
  telemetry.root.document.visibilityState = "hidden";
  telemetry.documentListeners.visibilitychange();

  const { events } = JSON.parse(await beaconPayload.text());
  assert.equal(beaconUrl, "http://localhost:3001/api/telemetry/events");
  assert.equal(events.length, 1);
  assert.equal(events[0].event_type, "backoffice_module_opened");
  assert.equal(events[0].userId, "user-42");
  assert.match(events[0].sessionId, /^event-/);
  assert.match(events[0].eventId, /^event-/);
  assert.match(events[0].requestId, /^event-/);
  assert.equal(events[0].schemaVersion, "1.0");
  assert.ok(Date.parse(events[0].timestamp) >= beforeCapture);
  assert.deepEqual(events[0].properties, { module: "inventory" });
});

test("20 events trigger one batch POST", async () => {
  let calls = 0;
  let payload;
  const telemetry = createTelemetry({
    fetch: async (_url, init) => { calls += 1; payload = JSON.parse(init.body); return { ok: true }; },
  });

  for (let index = 0; index < 20; index += 1) {
    telemetry.service.track("backoffice_module_opened", { module: `inventory-${index}` });
  }
  await new Promise((resolve) => setImmediate(resolve));

  assert.equal(calls, 1);
  assert.equal(payload.events.length, 20);
});

test("module and inventory-list telemetry are throttled", async () => {
  const telemetry = createTelemetry({ sendBeacon: () => true });
  telemetry.service.track("backoffice_module_opened", { module: "inventory" });
  telemetry.service.track("backoffice_module_opened", { module: "inventory" });
  const listProperties = {
    warehouse: null, client_id: null, product_id: null, product_category: null,
    quantity: null, filter_count: 0, result_count_bucket: "0",
  };
  telemetry.service.track("inventory_list_viewed", listProperties);
  telemetry.service.track("inventory_list_viewed", listProperties);
  let body;
  telemetry.root.navigator.sendBeacon = (_url, payload) => { body = payload; return true; };
  telemetry.root.document.visibilityState = "hidden";
  telemetry.documentListeners.visibilitychange();
  const events = JSON.parse(await body.text()).events;
  assert.equal(events.filter((event) => event.event_type === "backoffice_module_opened").length, 1);
  assert.equal(events.filter((event) => event.event_type === "inventory_list_viewed").length, 1);
});

test("failed batches are retried three times and then discarded", async () => {
  let calls = 0;
  const telemetry = createTelemetry({
    fetch: async () => { calls += 1; return { ok: false }; },
  });
  for (let index = 0; index < 20; index += 1) {
    telemetry.service.track("backoffice_module_opened", { module: `inventory-${index}` });
  }
  await new Promise((resolve) => setTimeout(resolve, 2000));
  assert.equal(calls, 4);
});

test("failed batch persists only allowlisted envelopes for the tab session", async () => {
  const telemetry = createTelemetry({
    fetch: async () => ({ ok: false }),
    sendBeacon: () => true,
  });
  for (let index = 0; index < 20; index += 1) {
    telemetry.service.track("backoffice_module_opened", {
      module: `inventory-${index}`, entry_point: "direct_navigation", email: "private@example.test",
    });
  }
  await new Promise((resolve) => setTimeout(resolve, 1800));
  const saved = JSON.parse(telemetry.storage.get("trackflow.telemetry.pending.v1"));
  assert.equal(saved.length, 20);
  assert.deepEqual(saved[0].event.properties, {
    module: "inventory-0", entry_point: "direct_navigation",
  });

  let resent;
  const reloaded = createTelemetry({
    storage: telemetry.storage,
    setTimeout: (callback, delay) => delay === 10_000
      ? setImmediate(callback)
      : setTimeout(callback, delay),
    clearTimeout,
    fetch: async (_url, init) => { resent = JSON.parse(init.body); return { ok: true }; },
  });
  await new Promise((resolve) => setTimeout(resolve, 20));
  assert.equal(resent.events.length, 20);
});

test("unknown events are dropped and properties are projected to the event allowlist", async () => {
  let payload;
  const telemetry = createTelemetry({
    fetch: async (_url, init) => { payload = JSON.parse(init.body); return { ok: true }; },
  });
  telemetry.service.track("not_in_catalogue", { email: "private@example.test" });
  telemetry.service.track("backoffice_module_opened", {
    module: "inventory", entry_point: "nav", email: "private@example.test",
  });
  telemetry.root.document.visibilityState = "hidden";
  let beacon;
  telemetry.root.navigator.sendBeacon = (_url, body) => { beacon = body; return true; };
  telemetry.documentListeners.visibilitychange();
  const events = JSON.parse(await beacon.text()).events;
  assert.equal(events.length, 1);
  assert.deepEqual(events[0].properties, { module: "inventory", entry_point: "nav" });
});

test("session expiry and Web Vitals accept only controlled properties", async () => {
  let body;
  const telemetry = createTelemetry({ sendBeacon: (_url, payload) => { body = payload; return true; } });
  telemetry.service.track("session_expired", { reason: "token_expired", token: "secret" });
  telemetry.service.track("session_expired", { reason: "password leaked" });
  telemetry.service.track("web_vital_measured", { metric: "LCP", value: 42, page: "login", route_family: "auth", url: "https://host/?secret=x" });
  telemetry.root.document.visibilityState = "hidden";
  telemetry.documentListeners.visibilitychange();
  const events = JSON.parse(await body.text()).events;
  assert.equal(events.length, 2);
  assert.deepEqual(events[0].properties, { reason: "token_expired" });
  assert.deepEqual(events[1].properties, { metric: "LCP", value: 42, page: "login", route_family: "auth" });
});

test("inventory event producers allow only domain dimensions", async () => {
  const telemetry = createTelemetry({ sendBeacon: () => true });
  telemetry.service.track("inbound_order_created", {
    warehouse: "los_angeles", client_id: "client-opaque-1", product_id: "sku-1",
    product_category: "fashion", quantity: 5, order_id: "order-1",
    carrier: "private carrier", recipient: "private recipient", tracking_number: "secret",
  });
  telemetry.root.document.visibilityState = "hidden";
  let beacon;
  telemetry.root.navigator.sendBeacon = (_url, body) => { beacon = body; return true; };
  telemetry.documentListeners.visibilitychange();
  const events = JSON.parse(await beacon.text()).events;
  assert.deepEqual(events[0].properties, {
    warehouse: "los_angeles", client_id: "client-opaque-1", product_id: "sku-1",
    product_category: "fashion", quantity: 5, order_id: "order-1",
  });
});

test("products list telemetry preserves nullable warehouse and list buckets", async () => {
  const telemetry = createTelemetry({ sendBeacon: () => true });
  telemetry.service.track("inventory_list_viewed", {
    warehouse: null, client_id: null, product_id: null, product_category: null,
    quantity: null, filter_count: 0, result_count_bucket: "11_50",
  });
  telemetry.root.document.visibilityState = "hidden";
  let beacon;
  telemetry.root.navigator.sendBeacon = (_url, body) => { beacon = body; return true; };
  telemetry.documentListeners.visibilitychange();
  const event = JSON.parse(await beacon.text()).events[0];
  assert.deepEqual(event.properties, {
    warehouse: null, client_id: null, product_id: null, product_category: null,
    quantity: null, filter_count: 0, result_count_bucket: "11_50",
  });
});

test("order form abandonment emits only controlled dimensions and time bucket", async () => {
  const telemetry = createTelemetry();
  telemetry.service.trackOrderFormAbandonment({
    orderType: "inbound", warehouse: "los_angeles", step: "editing",
    startedAt: Date.now() - 35_000,
  });
  telemetry.root.document.visibilityState = "hidden";
  let beacon;
  telemetry.root.navigator.sendBeacon = (_url, body) => { beacon = body; return true; };
  telemetry.documentListeners.visibilitychange();
  const event = JSON.parse(await beacon.text()).events[0];
  assert.equal(event.event_type, "inventory_order_form_abandoned");
  assert.deepEqual(event.properties, {
    order_type: "inbound", warehouse: "los_angeles", step: "editing",
    elapsed_seconds_bucket: "31_60",
  });
  telemetry.service.trackOrderFormAbandonment({ orderType: "invalid", startedAt: Date.now() });
});

test("order form scripts gate abandonment until interaction", () => {
  for (const file of [
    "uis/backoffice/inventory/orders/inbound/inbound.js",
    "uis/backoffice/inventory/orders/outbound/outbound.js",
  ]) {
    const source = fs.readFileSync(path.join(process.cwd(), file), "utf8");
    assert.match(source, /orderSubmitted \|\| !formInteracted/);
    assert.match(source, /addEventListener\("input"/);
    assert.match(source, /addEventListener\("change"/);
  }
});
