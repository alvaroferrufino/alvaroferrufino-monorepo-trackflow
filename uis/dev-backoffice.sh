#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
export TRACKFLOW_UI_ROOT="${TRACKFLOW_UI_ROOT:-$ROOT/uis/backoffice}"
export TRACKFLOW_API_ORIGIN="${TRACKFLOW_API_ORIGIN:-http://127.0.0.1:8000}"
exec node - "$ROOT/uis/backoffice" <<'NODE'
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");

const root = path.resolve(process.argv[2]);
const apiOrigin = new URL(process.env.TRACKFLOW_API_ORIGIN);
const mime = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp" };

function proxyApi(req, res) {
	const url = new URL(req.url, "http://localhost");
	const upstream = new URL(req.url, `${apiOrigin.origin}/`);
	const headers = { ...req.headers, host: upstream.host };
	const proxy = http.request(upstream, { method: req.method, headers }, (response) => {
		res.writeHead(response.statusCode || 502, response.headers);
		response.pipe(res);
	});
	proxy.on("error", () => { if (!res.headersSent) res.writeHead(502); res.end("API upstream unavailable"); });
	req.pipe(proxy);
}

http.createServer(async (req, res) => {
	const url = new URL(req.url, "http://localhost");
	if (url.pathname === "/api" || url.pathname.startsWith("/api/")) return proxyApi(req, res);
	let file = path.resolve(root, `.${decodeURIComponent(url.pathname)}`);
	if (file !== root && !file.startsWith(`${root}${path.sep}`)) { res.writeHead(403); res.end("Forbidden"); return; }
	try {
		if ((await fs.promises.stat(file)).isDirectory()) file = path.join(file, "index.html");
		res.writeHead(200, { "Content-Type": mime[path.extname(file)] || "application/octet-stream", "Cache-Control": "no-store" });
		res.end(await fs.promises.readFile(file));
	} catch { res.writeHead(404); res.end("Not found"); }
}).listen(3001, "0.0.0.0");
NODE