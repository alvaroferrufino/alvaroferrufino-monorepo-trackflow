const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const http = require("node:http");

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

test("proxy keeps native /api routes and maps legacy API routes", () => {
  assert.match(proxy, /pathname\.startsWith\("\/api\/incidents\/"\)/);
  assert.match(proxy, /pathname === "\/api\/analyze"/);
  assert.match(proxy, /req\.url\.replace\(\/\^\\\/api/);
  assert.match(js, /method:"PATCH",body:JSON\.stringify\(\{status:target\}\)/);
  assert.match(js, /`\/\$\{encodeURIComponent\(item\.id\)\}\/status`/);
});

test("running proxy forwards native and legacy API paths to their handlers", async () => {
  const upstream = http.createServer((req, res) => {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ method: req.method, url: req.url }));
  });
  await new Promise((resolve) => upstream.listen(0, "127.0.0.1", resolve));
  const proxyPort = await new Promise((resolve, reject) => {
    const probe = http.createServer();
    probe.once("error", reject);
    probe.listen(0, "127.0.0.1", () => {
      const port = probe.address().port;
      probe.close(() => resolve(port));
    });
  });
  const proxySource = fs.readFileSync(path.join(root, "uis/proxy-server.js"), "utf8");
  const { proxyApi } = (() => {
    const start = proxySource.indexOf("function proxyApi(req, res) {");
    const end = proxySource.indexOf("\n}\n", start) + 2;
    const implementation = proxySource.slice(start, end);
    return new Function("http", "apiOrigin", `${implementation}; return { proxyApi };`)(
      http, new URL(`http://127.0.0.1:${upstream.address().port}`),
    );
  })();
  const server = http.createServer(proxyApi);
  await new Promise((resolve) => server.listen(proxyPort, "127.0.0.1", resolve));
  try {
    const cases = [
      ["PATCH", "/api/incidents/abc-123/status?source=ui", "/api/incidents/abc-123/status?source=ui"],
      ["POST", "/api/analyze", "/api/incidents/analyze"],
      ["POST", "/api/incidents/analyze", "/api/incidents/analyze"],
      ["GET", "/api/products?limit=3", "/inventory/products?limit=3"],
      ["GET", "/api/orders", "/inventory/orders"],
      ["GET", "/api/suppliers", "/suppliers"],
      ["POST", "/api/telemetry/events", "/telemetry/events"],
    ];
    for (const [method, requestPath, expectedPath] of cases) {
      const response = await new Promise((resolve, reject) => {
      const request = http.request({
        hostname: "127.0.0.1", port: proxyPort,
        path: requestPath, method,
        headers: { "Content-Type": "application/json" },
      }, (res) => {
        let body = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => { body += chunk; });
        res.on("end", () => resolve({ status: res.statusCode, body: JSON.parse(body) }));
      });
      request.on("error", reject);
      if (method === "GET") request.end();
      else request.end(JSON.stringify({ status: "resolved" }));
      });
      assert.equal(response.status, 200, requestPath);
      assert.deepEqual(response.body, { method, url: expectedPath });
    }
  } finally {
    await Promise.all([
      new Promise((resolve) => server.close(resolve)),
      new Promise((resolve) => upstream.close(resolve)),
    ]);
  }
});
