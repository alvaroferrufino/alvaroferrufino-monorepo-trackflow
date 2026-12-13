const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const root = path.resolve(__dirname, "../../..");
const html = fs.readFileSync(path.join(root, "uis/backoffice/incident-manager.html"), "utf8");
const js = fs.readFileSync(path.join(root, "uis/backoffice/incident-manager.js"), "utf8");
const proxy = fs.readFileSync(path.join(root, "uis/proxy-server.js"), "utf8");

test("manager loads shared authentication before startup script", () => {
  assert.ok(html.indexOf('src="lib/auth.js"') < html.indexOf('src="incident-manager.js"'));
  assert.ok(html.indexOf('src="lib/root-auth-guard.js"') < html.indexOf('src="incident-manager.js"'));
});

test("both list and summary loads use same-origin authenticated API helper", () => {
  assert.match(js, /window\.TrackFlowAuth\.authHeaders/);
  assert.match(js, /credentials:\s*"same-origin"/);
  assert.match(js, /api\(`\$\{query \? `\?\$\{query\}` : ""\}`\)/);
  assert.match(js, /api\("\/summary"\)/);
  assert.match(js, /\$\("retry-list"\)\.addEventListener\("click",loadIncidents\)/);
  assert.match(js, /\$\("retry-summary"\)\.addEventListener\("click",loadSummary\)/);
});

test("port-3001 proxy preserves all registered incident manager paths", () => {
  const keepRoutes = proxy.slice(proxy.indexOf("const incidentRoutesKeepApiPrefix"), proxy.indexOf("]);", proxy.indexOf("const incidentRoutesKeepApiPrefix")));
  for (const route of ["/api/incidents", "/api/incidents/summary", "/api/incidents/analyze", "/api/incidents/results/export"]) {
    assert.ok(keepRoutes.includes(`"${route}"`), `${route} should retain the /api prefix`);
  }
  assert.match(proxy, /requestUrl\.pathname\.startsWith\("\/api\/incidents\/"\)/);
  assert.match(js, /method:"PATCH",body:JSON\.stringify\(\{status:target\}\)/);
  assert.match(js, /`\/\$\{encodeURIComponent\(item\.id\)\}\/status`/);
});
