(function () {
  "use strict";
  if (!window.TrackFlowAuth.guard()) return;
  const api = window.TrackFlowInventoryApi.createInventoryApi();
  const rows = document.getElementById("products-rows");
  const status = document.getElementById("products-status");
  const categoryNames = { fashion: "Moda", electronics: "Electrónica", cosmetics: "Cosmética" };
  function stockLevel(value) {
    // Umbrales de UI: 0 = agotado; 1–9 = bajo; 10 o más = disponible.
    if (value <= 0) return { label: "Agotado", icon: "●", className: "stock-out" };
    if (value < 10) return { label: "Stock bajo", icon: "▲", className: "stock-low" };
    return { label: "Disponible", icon: "✓", className: "stock-ok" };
  }
  function cell(text) { const td = document.createElement("td"); td.textContent = text ?? "—"; return td; }
  function render(products) {
    window.TrackFlowTelemetry?.track("inventory_list_viewed", {
      warehouse: null, client_id: null, product_id: null, product_category: null,
      quantity: null, filter_count: 0,
      result_count_bucket: products.length === 0 ? "0" : products.length <= 10 ? "1_10" : products.length <= 50 ? "11_50" : "51_plus",
    });
    rows.replaceChildren();
    if (!products.length) { status.textContent = "Aún no hay productos registrados."; return; }
    status.textContent = `${products.length} SKU${products.length === 1 ? "" : "s"} cargado${products.length === 1 ? "" : "s"}.`;
    for (const product of products) {
      const tr = document.createElement("tr");
      tr.append(cell(product.name)); tr.append(cell(product.sku)); tr.append(cell(product.client_name));
      tr.append(cell(categoryNames[product.category] || product.category));
      const warehouse = cell(product.warehouse); warehouse.className = "warehouse-pill"; tr.append(warehouse);
      const stockCell = document.createElement("td");
      const level = stockLevel(Number(product.current_stock));
      const badge = document.createElement("span"); badge.className = `stock-indicator ${level.className}`;
      badge.setAttribute("aria-label", `${level.label}: ${product.current_stock} unidades`);
      badge.textContent = `${level.icon} ${level.label} · ${product.current_stock}`;
      stockCell.append(badge); tr.append(stockCell);
      const actions = document.createElement("td"); actions.className = "inventory-actions";
      const inbound = document.createElement("a"); inbound.className = "inventory-row-link";
      inbound.href = `../orders/inbound/?sku_id=${encodeURIComponent(product.id)}`; inbound.textContent = "＋ Entrada";
      const outbound = document.createElement("a"); outbound.className = "inventory-row-link secondary";
      outbound.href = `../orders/outbound/?sku_id=${encodeURIComponent(product.id)}`; outbound.textContent = "− Salida";
      actions.append(inbound, outbound); tr.append(actions); rows.append(tr);
    }
  }
  api.listProducts().then(render).catch((error) => {
    status.className = "inventory-message error";
    status.textContent = error.message || "No se pudieron cargar los productos. Inténtalo de nuevo.";
  });
})();
