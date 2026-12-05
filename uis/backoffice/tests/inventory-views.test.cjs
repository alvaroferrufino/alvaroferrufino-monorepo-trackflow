const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const root = path.resolve(__dirname, "..");
const read = (file) => fs.readFileSync(path.join(root, file), "utf8");

test("inventory views are guarded and use the shared inventory API", () => {
  for (const file of ["inventory/products/products.js", "inventory/orders/inbound/inbound.js"]) {
    const source = read(file);
    assert.match(source, /TrackFlowAuth\.guard\(\)/);
    assert.match(source, /TrackFlowInventoryApi\.createInventoryApi\(\)/);
    assert.doesNotMatch(source, /\bfetch\s*\(/);
  }
});

test("products view exposes the domain fields, stock levels and entry/exit actions", () => {
  const html = read("inventory/products/index.html");
  const js = read("inventory/products/products.js");
  for (const field of ["name", "sku", "client_name", "category", "warehouse", "current_stock"]) {
    assert.ok(js.includes(`product.${field}`), `Missing ${field}`);
  }
  assert.match(js, /Umbrales de UI/);
  assert.match(js, /Entrada/);
  assert.match(js, /Salida/);
  assert.match(js, /\.\.\/orders\/inbound\/\?sku_id=/);
  assert.match(js, /\.\.\/orders\/outbound\/\?sku_id=/);
  assert.doesNotMatch(js, /\.\.\/\.\.\/orders\/inbound\/\?sku_id=/);
  assert.doesNotMatch(js, /\.\.\/\.\.\/orders\/outbound\/\?sku_id=/);
  assert.match(html, /href="\.\.\/orders\/outbound\/">− Registrar salida/);
  assert.match(html, /products-rows/);
});

test("outbound preselects the requested SKU and resolves article, size and warehouse", () => {
  const html = read("inventory/orders/outbound/index.html");
  const js = read("inventory/orders/outbound/outbound.js");
  for (const id of ["article-select", "article-code", "size-select", "size-status", "warehouse-select"]) {
    assert.match(html, new RegExp(`id="${id}"`));
  }
  assert.match(js, /new URLSearchParams\(window\.location\.search\)\.get\("sku_id"\)/);
  assert.match(js, /updateVariants\(String\(requestedProduct\.id\)\)/);
  assert.match(js, /function selectedSku\(\)/);
  assert.match(js, /articleCode\.value = product\?\.sku/);
  assert.match(js, /sizes\.map\(\(size\) => \[size, size\]\)/);
  assert.match(js, /const explicitSize = name\.match\(\/talla\\s\+\(\[\^\\s·\]\+\)\/i\)/);
  assert.match(js, /if \(product\.category !== "fashion"\) return ""/);
  assert.match(js, /warehouse:\s*product\.warehouse/);
  assert.match(js, /updateWarning/);
  assert.doesNotMatch(js, /\bfetch\s*\(/);
});

test("inbound and outbound headers link to their companion views", () => {
  const inbound = read("inventory/orders/inbound/index.html");
  const outbound = read("inventory/orders/outbound/index.html");
  assert.match(inbound, /href="\.\.\/\.\.\/products\/">Ver productos/);
  assert.match(inbound, /href="\.\.\/">Ver historial/);
  assert.match(outbound, /href="\.\.\/\.\.\/products\/">Ver productos/);
  assert.match(outbound, /href="\.\.\/">Ver historial/);
});

test("outbound optional document shows its filename and is cleared after successful reset", () => {
  const html = read("inventory/orders/outbound/index.html");
  const js = read("inventory/orders/outbound/outbound.js");
  assert.match(html, /id="outbound-document-file"[^>]*type="file"/);
  assert.match(html, /accept="[^"]*\.pdf[^"]*\.csv/);
  assert.match(html, /id="outbound-document-name"/);
  assert.match(html, /Formatos aceptados: PDF, imágenes o CSV/);
  assert.match(js, /documentFile\.addEventListener\("change"/);
  assert.match(js, /documentFile\.files\?\.\[0\]\?\.name/);
  assert.match(js, /form\.reset\(\);\s*documentName\.textContent = "No hay archivo adjunto\."/);
  assert.doesNotMatch(js, /document_file\s*:/);
  assert.doesNotMatch(js, /\bfetch\s*\(/);
});

test("outbound assets resolve correctly from nested route with or without query string", () => {
  const html = read("inventory/orders/outbound/index.html");
  const path = require("node:path");
  const routeDirectory = "/inventory/orders/outbound/";
  for (const asset of ["../../../../styles.css", "../../inventory.css", "../../inventory-extra.css", "../../../../lib/auth.js"]) {
    const resolved = path.posix.normalize(path.posix.join(routeDirectory, asset));
    assert.ok(!resolved.startsWith("/inventory/orders/"), `${asset} debe escapar de la subruta de órdenes`);
    assert.ok(html.includes(`"${asset}"`), `${asset} debe estar declarado en el HTML`);
  }
  assert.ok(html.includes('"./outbound.js"'), "el script local debe cargar desde la ruta actual");
});

test("inbound view preselects query SKU and resolves article, size and warehouse to API payload", () => {
  const html = read("inventory/orders/inbound/index.html");
  const js = read("inventory/orders/inbound/inbound.js");
  assert.match(html, /id="article-select"/);
  assert.match(html, /id="article-code"/);
  assert.match(html, /id="size-select"/);
  assert.match(html, /id="warehouse-select"/);
  assert.match(html, /id="size-status"/);
  assert.match(html, />Artículo </);
  assert.match(html, /Código de artículo/);
  assert.match(html, /id="purchase-order-file"[^>]*type="file"/);
  assert.match(html, /accept="[^\"]*\.pdf[^\"]*\.csv/);
  assert.match(html, /id="purchase-order-name"/);
  assert.match(js, /new URLSearchParams\(window\.location\.search\)\.get\("sku_id"\)/);
  assert.match(js, /updateVariants\(String\(requestedProduct\.id\)\)/);
  assert.match(js, /function resolveProduct\(\)/);
  assert.match(js, /createInboundOrder\(\{\s*sku_id:\s*product\.id,\s*quantity:/);
  assert.match(js, /warehouse:\s*product\.warehouse/);
  assert.match(js, /articleSelect\.value/);
  assert.match(js, /sizeSelect\.value/);
  assert.match(js, /warehouseSelect\.value/);
  assert.match(js, /function articleName\(product\)/);
  assert.match(js, /sizeVariants\.set\(size, true\)/);
  assert.match(js, /sizes\.map\(\(size\) => \[size, size\]\)/);
  assert.match(js, /populateSelect\(articleSelect, "Selecciona un artículo", articles\.map\(\(\[key, item\]\) => \[articleName\(item\), key\]\)/);
  assert.match(js, /\.replace\(\/\\s\*\[-–—,:\]\?\\s\*talla\\s\+\[\^\\s·\]\+\\s\*\$\/i, ""\)/);
  assert.match(js, /El campo name de la API contiene el nombre descriptivo/);
  assert.match(js, /articleCode\.value = visibleCode/);
  assert.match(js, /Este artículo no tiene tallas/);
  assert.match(js, /purchaseOrderFile\.files\?\.\[0\]\?\.name/);
  assert.match(js, /purchaseOrderName\.textContent = "No hay archivo adjunto\."/);
  assert.match(js, /setMessage\(error\.message/);
  assert.match(js, /form\.reset\(\)/);
  assert.doesNotMatch(js, /\bfetch\s*\(/);
});

test("existing sidebars link to both new views", () => {
  for (const file of ["index.html", "suppliers.html", "incident-manager.html"]) {
    const html = read(file);
    assert.match(html, /inventory\/products\//);
    assert.match(html, /inventory\/orders\/inbound\//);
    assert.match(html, /inventory\/orders\/outbound\//);
    assert.match(html, /inventory\/orders\//);
  }
});
