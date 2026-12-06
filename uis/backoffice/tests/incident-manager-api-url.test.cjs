const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../incident-manager.js"), "utf8");
const urlSetup = source.split("const $ =")[0];

  for (const [origin, expected] of [
    ["http://localhost:3001", "http://localhost:3001/api/incidents"],
    ["http://127.0.0.1:5173", "http://127.0.0.1:5173/api/incidents"],
    ["https://curly-fiesta-97pgxjp4jgv6cp6v-3001.app.github.dev", "https://curly-fiesta-97pgxjp4jgv6cp6v-3001.app.github.dev/api/incidents"],
    ["https://trackflow-3001.app.github.dev", "https://trackflow-3001.app.github.dev/api/incidents"],
    ["https://trackflow.internal:3001", "https://trackflow.internal:3001/api/incidents"],
]) {
  test(`incident manager API URL for ${origin}`, () => {
    const result = vm.runInNewContext(`${urlSetup}\nAPI_URL`, {
      URL,
      window: { location: { origin } },
      document: { querySelector: () => null },
      localStorage: { getItem: () => null },
    });
    assert.equal(result, expected);
  });
}

test("uses the same-origin API proxy even when an external base is configured", () => {
  const result = vm.runInNewContext(`${urlSetup}\nAPI_URL`, {
    URL,
    window: { location: { origin: "https://trackflow-4173.app.github.dev" }, TRACKFLOW_API_BASE_URL: "https://api.example.test/v1" },
    document: { querySelector: () => null },
    localStorage: { getItem: () => null },
  });
  assert.equal(result, "https://trackflow-4173.app.github.dev/api/incidents");
});
