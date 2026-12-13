const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../lib/telemetry.js"), "utf8");

function createTelemetry(options = {}) {
  const listeners = {};
  const documentListeners = {};
  let uuidCounter = 0;
  const root = {
    NEXT_PUBLIC_TELEMETRY_ENDPOINT: "http://localhost:8000/telemetry/events",
    crypto: { randomUUID: () => `event-${++uuidCounter}` },
    TrackFlowAuth: { getToken: () => options.token || null },
    atob: (value) => Buffer.from(value, "base64").toString("binary"),
    document: {
      visibilityState: "visible",
      addEventListener: (name, callback) => { documentListeners[name] = callback; },
    },
    navigator: { sendBeacon: options.sendBeacon || (() => true) },
    addEventListener: (name, callback) => { listeners[name] = callback; },
    setTimeout,
    clearTimeout,
    fetch: options.fetch || (async () => ({ ok: true })),
  };
  const context = { window: root, module: { exports: {} }, Blob, URL, console };
  vm.runInNewContext(source, context);
  return { service: root.TrackFlowTelemetry, root, listeners, documentListeners };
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
  assert.equal(beaconUrl, "http://localhost:8000/telemetry/events");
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
    telemetry.service.track("backoffice_module_opened", { module: "inventory" });
  }
  await new Promise((resolve) => setImmediate(resolve));

  assert.equal(calls, 1);
  assert.equal(payload.events.length, 20);
});

test("failed batches are retried three times and then discarded", async () => {
  let calls = 0;
  const telemetry = createTelemetry({
    fetch: async () => { calls += 1; return { ok: false }; },
  });
  for (let index = 0; index < 20; index += 1) {
    telemetry.service.track("backoffice_module_opened", { module: "inventory" });
  }
  await new Promise((resolve) => setTimeout(resolve, 2000));
  assert.equal(calls, 4);
});
