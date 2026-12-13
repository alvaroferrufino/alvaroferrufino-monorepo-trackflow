const http = require("node:http");
const apiOrigin = new URL(process.env.TRACKFLOW_API_ORIGIN || "http://api:8000");

function proxyApi(req, res) {
  const apiPath = req.url.replace(/^\/api(?=\/|\?|$)/, "");
  const upstream = new URL(apiPath || "/", `${apiOrigin.origin}/`);
  const headers = { ...req.headers, host: upstream.host };
  delete headers["content-length"];
  const proxyReq = http.request(upstream, { method: req.method, headers }, (proxyRes) => {
    res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
    proxyRes.pipe(res);
  });
  proxyReq.on("error", () => {
    if (!res.headersSent) res.writeHead(502);
    res.end("API upstream unavailable");
  });
  req.pipe(proxyReq);
}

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
