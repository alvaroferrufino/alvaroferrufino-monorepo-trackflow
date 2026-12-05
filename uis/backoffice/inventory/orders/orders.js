(function () {
  "use strict";
  if (!window.TrackFlowAuth.guard()) return;
  const api = window.TrackFlowInventoryApi.createInventoryApi();
  const rows = document.getElementById("orders-rows");
  const status = document.getElementById("orders-status");
  const dateFormatter = new Intl.DateTimeFormat("es-ES", { dateStyle: "medium", timeStyle: "short" });
  function addCell(row, text) { const cell = document.createElement("td"); cell.textContent = text ?? "—"; row.append(cell); return cell; }
  function render(orders) {
    rows.replaceChildren();
    if (!orders.length) { status.textContent = "Aún no hay movimientos registrados."; return; }
    status.textContent = `${orders.length} movimiento${orders.length === 1 ? "" : "s"} cargado${orders.length === 1 ? "" : "s"}.`;
    for (const order of orders) {
      const isEntry = order.movement_type === "entry";
      const movement = isEntry ? order.entry : order.exit;
      const row = document.createElement("tr");
      const typeCell = addCell(row, isEntry ? "Entrada" : "Salida");
      const badge = document.createElement("span");
      badge.className = `movement-badge ${isEntry ? "movement-entry" : "movement-exit"}`;
      badge.textContent = isEntry ? "↓ Entrada" : "↑ Salida";
      typeCell.replaceChildren(badge);
      addCell(row, order.sku?.sku || "—");
      addCell(row, order.sku?.name || "—");
      addCell(row, movement?.warehouse || order.sku?.warehouse || "—");
      addCell(row, movement?.quantity == null ? "—" : String(movement.quantity));
      const detail = isEntry
        ? (movement?.reference || "—")
        : `${movement?.exit_type || "Salida"}${movement?.tracking_number ? ` · ${movement.tracking_number}` : " · —"}`;
      addCell(row, detail);
      let formattedDate = "—";
      if (movement?.created_at) {
        const date = new Date(movement.created_at);
        if (!Number.isNaN(date.getTime())) formattedDate = dateFormatter.format(date);
      }
      addCell(row, formattedDate);
      addCell(row, movement?.user_uuid == null ? "—" : String(movement.user_uuid));
      rows.append(row);
    }
  }
  api.listOrders().then(render).catch((error) => {
    status.className = "inventory-message error";
    status.textContent = error.message || "No se pudo cargar el historial. Inténtalo de nuevo.";
  });
})();
