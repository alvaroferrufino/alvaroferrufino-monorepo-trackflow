const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const root = process.env.TRACKFLOW_UI_ROOT || "/app";
const apiOrigin = new URL(process.env.TRACKFLOW_API_ORIGIN || "http://api:8000");
const mime = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp" };

function proxyApi(req, res) {
  // Incidents and analysis are mounted under /api in FastAPI. Inventory is
  // mounted under /inventory, while suppliers and telemetry retain root paths.
  // Translate frontend /api URLs to the corresponding backend router paths.
  const pathname = new URL(req.url, "http://localhost").pathname;
  let upstreamPath = req.url;
  if (pathname === "/api/analyze" || pathname.startsWith("/api/analyze/")) {
    upstreamPath = req.url.replace(/^\/api\/analyze(?=\/|\?|$)/, "/api/incidents/analyze");
  } else if (pathname === "/api/products" || pathname.startsWith("/api/products/")) {
    upstreamPath = req.url.replace(/^\/api\/products(?=\/|\?|$)/, "/inventory/products");
  } else if (pathname === "/api/orders" || pathname.startsWith("/api/orders/")) {
    upstreamPath = req.url.replace(/^\/api\/orders(?=\/|\?|$)/, "/inventory/orders");
  } else if (!(pathname === "/api/incidents" || pathname.startsWith("/api/incidents/"))) {
    upstreamPath = req.url.replace(/^\/api(?=\/|\?|$)/, "");
  }
  const upstream = new URL(upstreamPath || "/", `${apiOrigin.origin}/`);
  const headers = { ...req.headers, host: upstream.host };
  const proxyReq = http.request(upstream, { method: req.method, headers }, (proxyRes) => {
    // Log only route and status; never log request bodies, which may contain
    // passwords, reset tokens, or other personal information.
    console.log(`[api-proxy] ${req.method} ${new URL(req.url, "http://localhost").pathname} -> ${proxyRes.statusCode || 502}`);
    res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
    proxyRes.pipe(res);
  });
  proxyReq.on("error", (error) => {
    console.error(`[api-proxy] ${req.method} ${new URL(req.url, "http://localhost").pathname} upstream error: ${error.code || "unknown"}`);
    if (!res.headersSent) res.writeHead(502);
    res.end("API upstream unavailable");
  });
  req.pipe(proxyReq);
}

async function serveStatic(req, res, siteRoot) {
  let pathname;
  try { pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname); }
  catch { res.writeHead(400); res.end("Bad request"); return; }
  const target = path.resolve(siteRoot, `.${pathname}`);
  if (!target.startsWith(`${siteRoot}${path.sep}`) && target !== siteRoot) { res.writeHead(403); res.end("Forbidden"); return; }
  let file = target;
  try {
    if ((await fs.promises.stat(file)).isDirectory()) file = path.join(file, "index.html");
    const data = await fs.promises.readFile(file);
    res.writeHead(200, { "Content-Type": mime[path.extname(file)] || "application/octet-stream", "Cache-Control": "no-store" });
    res.end(data);
  } catch { res.writeHead(404); res.end("Not found"); }
}

function createUiServer(siteRoot, port) {
  http.createServer((req, res) => {
    if (req.url.startsWith("/api/")) return proxyApi(req, res);
    void serveStatic(req, res, path.join(root, siteRoot));
  }).listen(port, "0.0.0.0");
}

function createTrackerProxy() {
  http.createServer((req, res) => {
    if (req.url.startsWith("/api/")) return proxyApi(req, res);
    const upstream = http.request({
      hostname: "127.0.0.1",
      port: 3003,
      path: req.url,
      method: req.method,
      headers: { ...req.headers, host: "localhost:3003" },
    }, (upstreamRes) => {
      res.writeHead(upstreamRes.statusCode || 502, upstreamRes.headers);
      upstreamRes.pipe(res);
    });
    upstream.on("error", () => { res.writeHead(502); res.end("Tracker upstream unavailable"); });
    req.pipe(upstream);
  }).listen(3002, "0.0.0.0");
}

if (process.env.TRACKFLOW_PROXY_MODE === "tracker") {
  createTrackerProxy();
} else {
  if (process.env.TRACKFLOW_TEST_PORT) {
    createUiServer("backoffice", Number(process.env.TRACKFLOW_TEST_PORT));
  } else {
    createUiServer("public", 3000);
    createUiServer("backoffice", 3001);
  }
}
