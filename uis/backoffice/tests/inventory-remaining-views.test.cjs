const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const read = (relative) => fs.readFileSync(path.join(root, relative), 'utf8');

test('salida protege la sesión y usa la API compartida, con validación de despacho/pérdida', () => {
  const html = read('inventory/orders/outbound/index.html');
  const script = read('inventory/orders/outbound/outbound.js');
  assert.match(script, /TrackFlowAuth\.guard\(\)/);
  assert.match(script, /api\.listProducts\(\)/);
  assert.match(script, /api\.createOutboundOrder\(payload\)/);
  assert.match(script, /sku_id:\s*product\.id/);
  assert.match(script, /exit_type:\s*exitType\.value/);
  assert.match(script, /warehouse:\s*product\.warehouse/);
  assert.match(html, /id="article-select"/);
  assert.match(html, /id="article-code"[^>]*readonly/);
  assert.match(html, /id="size-select"/);
  assert.match(html, /id="warehouse-select"/);
  assert.match(script, /function selectedSku\(\)/);
  assert.match(script, /new URLSearchParams\(window\.location\.search\)\.get\("sku_id"\)/);
  assert.match(script, /tracking_number: exitType\.value === "dispatch" \? trackingNumber : null/);
  assert.match(script, /error\.status === 400[\s\S]*setQuantityError\(error\.message\)/);
  assert.match(script, /updateWarning/);
  assert.doesNotMatch(script, /\bfetch\s*\(/);
  assert.match(html, /id="quantity-error"[^>]*role="alert"/);
  assert.match(html, /id="quantity-warning"/);
  assert.match(script, /tracking\.required = dispatch/);
});

test('historial es de solo lectura y presenta datos del movimiento', () => {
  const html = read('inventory/orders/index.html');
  const script = read('inventory/orders/orders.js');
  assert.match(script, /TrackFlowAuth\.guard\(\)/);
  assert.match(script, /api\.listOrders\(\)/);
  assert.match(script, /movement_type === "entry"/);
  assert.match(script, /movement-badge/);
  assert.match(script, /order\.sku\?\.name/);
  assert.match(script, /order\.sku\?\.sku/);
  assert.match(script, /movement\?\.quantity/);
  assert.match(script, /movement\?\.created_at/);
  assert.match(script, /movement\?\.user_uuid/);
  assert.doesNotMatch(script, /\bfetch\s*\(/);
  assert.doesNotMatch(html, /<button[^>]*>\s*(Editar|Borrar|Eliminar)/i);
});

test('sidebars del backoffice ofrecen salida e historial', () => {
  for (const file of ['index.html', 'suppliers.html', 'incident-manager.html']) {
    const html = read(file);
    assert.match(html, /inventory\/orders\/outbound\//, `${file} debe enlazar salida`);
    assert.match(html, /inventory\/orders\//, `${file} debe enlazar historial`);
  }
});
