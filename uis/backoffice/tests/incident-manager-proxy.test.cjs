const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const http = require("node:http");
const { spawn } = require("node:child_process");
const os = require("node:os");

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

test("running proxy forwards dynamic incident status PATCH with /api prefix", async () => {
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
  const child = spawn(process.execPath, [path.join(root, "uis/proxy-server.js")], {
    env: {
      ...process.env,
      TRACKFLOW_UI_ROOT: path.join(root, "uis/backoffice"),
      TRACKFLOW_API_ORIGIN: `http://127.0.0.1:${upstream.address().port}`,
      TRACKFLOW_TEST_PORT: String(proxyPort),
    },
    stdio: "ignore",
  });
  try {
    await new Promise((resolve, reject) => {
      const deadline = Date.now() + 3000;
      const check = () => {
        if (child.exitCode !== null) return reject(new Error("proxy exited early"));
        const request = http.get(`http://127.0.0.1:${proxyPort}/`, (response) => {
          response.resume();
          resolve();
        });
        request.on("error", () => Date.now() < deadline ? setTimeout(check, 25) : reject(new Error("proxy did not start")));
      };
      check();
    });
    const response = await new Promise((resolve, reject) => {
      const request = http.request({
        hostname: "127.0.0.1", port: proxyPort,
        path: "/api/incidents/abc-123/status?source=ui", method: "PATCH",
        headers: { "Content-Type": "application/json" },
      }, (res) => {
        let body = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => { body += chunk; });
        res.on("end", () => resolve({ status: res.statusCode, body: JSON.parse(body) }));
      });
      request.on("error", reject);
      request.end(JSON.stringify({ status: "resolved" }));
    });
    assert.equal(response.status, 200);
    assert.deepEqual(response.body, { method: "PATCH", url: "/api/incidents/abc-123/status?source=ui" });
  } finally {
    child.kill("SIGTERM");
    await new Promise((resolve) => upstream.close(resolve));
  }
});
