const assert = require("node:assert/strict");
const test = require("node:test");
const { createInventoryApi } = require("../lib/inventory-api.js");
const auth = require("../lib/auth.js");

test("inventory API adds Bearer token and calls list endpoint", async () => {
  let captured;
  const fakeWindow = { TrackFlowAuth: { getToken: () => "jwt-token", clearToken() {}, loginUrl: () => "login.html" }, location: { replace() {} } };
  const api = createInventoryApi.call(null, { apiOrigin: "http://localhost:8000", fetch: async (url, init) => {
    captured = { url, init };
    return { ok: true, status: 200, json: async () => [] };
  } });
  // The module runs in Node global scope; provide the minimal shared globals.
  const previous = global.TrackFlowAuth;
  global.TrackFlowAuth = fakeWindow.TrackFlowAuth;
  try {
    assert.deepEqual(await api.listProducts(), []);
    assert.equal(captured.url, "http://localhost:8000/api/inventory/products");
    assert.equal(captured.init.headers.Authorization, "Bearer jwt-token");
  } finally { global.TrackFlowAuth = previous; }
});

test("API errors normalize 400, validation and server failures", async (t) => {
  for (const [status, payload, expected] of [
    [400, { detail: "Insufficient stock" }, "Insufficient stock"],
    [422, { detail: [{ msg: "Quantity required" }] }, "Quantity required"],
    [503, { detail: "secret/internal" }, "El servidor no está disponible o ha fallado. Inténtalo de nuevo en unos minutos."],
  ]) await t.test(String(status), async () => {
    const previous = global.TrackFlowAuth;
    global.TrackFlowAuth = { getToken: () => "t", clearToken() {}, loginUrl: () => "login" };
    try {
      const api = createInventoryApi({ apiOrigin: "http://api.test", fetch: async () => ({ ok: false, status, json: async () => payload }) });
      await assert.rejects(api.listOrders(), (error) => error.status === status && error.message === expected);
    } finally { global.TrackFlowAuth = previous; }
  });
});

test("guard clears missing or expired tokens and preserves safe next paths", () => {
  global.location = { origin: "http://localhost:3000" };
  assert.equal(auth.isValidToken("not-a-jwt"), false);
  assert.equal(auth.safeNext("https://evil.test/"), "./");
  assert.equal(auth.safeNext("/inventory/products"), "/inventory/products");
  delete global.location;
});
