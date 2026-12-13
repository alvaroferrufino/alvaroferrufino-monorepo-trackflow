(function () {
  "use strict";
  if (!window.TrackFlowAuth.guard()) return;
  const api = window.TrackFlowInventoryApi.createInventoryApi();
  const form = document.getElementById("inbound-form");
  const articleSelect = document.getElementById("article-select");
  const sizeSelect = document.getElementById("size-select");
  const sizeStatus = document.getElementById("size-status");
  const articleCode = document.getElementById("article-code");
  const warehouseSelect = document.getElementById("warehouse-select");
  const quantity = document.getElementById("quantity");
  const reference = document.getElementById("reference");
  const purchaseOrderFile = document.getElementById("purchase-order-file");
  const purchaseOrderName = document.getElementById("purchase-order-name");
  const status = document.getElementById("inbound-status");
  const selectedProduct = document.getElementById("selected-product");
  const message = document.getElementById("submit-message");
  const submitButton = document.getElementById("submit-button");
  let products = [];
  let requestedId = null;
  const formStartedAt = Date.now();
  let formStep = "form_opened";
  let orderSubmitted = false;
  let formInteracted = false;
  window.addEventListener("pagehide", () => {
    if (orderSubmitted || !formInteracted) return;
    const warehouse = warehouseSelect.value === "LA" ? "los_angeles" : warehouseSelect.value === "ZGZ" ? "zaragoza" : null;
    window.TrackFlowTelemetry?.trackOrderFormAbandonment({ orderType: "inbound", warehouse, step: formStep, startedAt: formStartedAt });
  });
  function setMessage(text, type = "success") {
    message.textContent = text;
    message.className = `inventory-message ${type}`;
    message.hidden = false;
  }
  function refreshSelected() {
    const product = resolveProduct();
    const articleProducts = selectedArticleProducts();
    const visibleCode = product?.sku || articleProducts.find((item) => productSize(item) === sizeSelect.value)?.sku || articleProducts[0]?.sku || "";
    articleCode.value = visibleCode;
    selectedProduct.textContent = product ? `SKU seleccionado: ${product.sku} · Almacén: ${product.warehouse} · Stock actual: ${product.current_stock}` : "Selecciona artículo, talla (si aplica) y almacén.";
  }
  function productSize(product) {
    const name = String(product.name || "");
    const code = String(product.sku || "");
    return name.match(/talla\s+([^\s·]+)/i)?.[1] || code.match(/(?:^|[-_])([0-9]{1,3}(?:\/[0-9]{1,3})?)(?:$|[-_])/i)?.[1] || "";
  }
  function articleName(product) {
    // El campo name de la API contiene el nombre descriptivo. Solo quitamos
    // la talla explícita, preservando género, marca y modelo si están incluidos.
    return String(product.name || "")
      .replace(/\s*[-–—,:]?\s*talla\s+[^\s·]+\s*$/i, "")
      .replace(/\s+/g, " ")
      .trim();
  }
  function articleKey(product) { return `${articleName(product)}|||${product.client_name}|||${product.category}`; }
  function selectedArticleProducts() {
    return products.filter((item) => articleKey(item) === articleSelect.value);
  }
  function populateSelect(select, placeholder, options, selectedValue) {
    select.replaceChildren(new Option(placeholder, ""));
    for (const [label, value] of options) select.add(new Option(label, value));
    if (selectedValue && options.some(([, value]) => value === selectedValue)) select.value = selectedValue;
  }
  function resolveProduct() {
    return selectedArticleProducts().find((item) => productSize(item) === sizeSelect.value && item.warehouse === warehouseSelect.value) || null;
  }
  function updateVariants(preferredId) {
    const candidates = selectedArticleProducts();
    const previousSize = sizeSelect.value;
    const previousWarehouse = warehouseSelect.value;
    const sizeVariants = new Map();
    for (const product of candidates) {
      const size = productSize(product);
      if (size) sizeVariants.set(size, true);
    }
    const sizes = [...sizeVariants.keys()].sort((a, b) => a.localeCompare(b, "es", { numeric: true }));
    populateSelect(sizeSelect, sizes.length ? "Selecciona una talla" : "Este artículo no tiene talla", sizes.map((size) => [size, size]));
    sizeSelect.disabled = sizes.length === 0;
    sizeSelect.hidden = sizes.length === 0;
    sizeSelect.required = sizes.length > 0;
    sizeStatus.textContent = sizes.length ? `${sizes.length} talla${sizes.length === 1 ? "" : "s"} disponible${sizes.length === 1 ? "" : "s"}.` : "Este artículo no tiene tallas; no es necesario seleccionar una.";
    const desiredProduct = candidates.find((item) => String(item.id) === preferredId)
      || candidates.find((item) => productSize(item) === previousSize && item.warehouse === previousWarehouse)
      || candidates.find((item) => productSize(item) === previousSize)
      || candidates[0];
    if (desiredProduct) sizeSelect.value = productSize(desiredProduct);
    const matchingSize = candidates.filter((item) => productSize(item) === sizeSelect.value);
    const warehouses = [...new Set(matchingSize.map((item) => item.warehouse))];
    const warehouseChoice = warehouses.includes(previousWarehouse) && !preferredId ? previousWarehouse : desiredProduct?.warehouse;
    populateSelect(warehouseSelect, "Selecciona un almacén", warehouses.map((warehouse) => [warehouse, warehouse]), warehouseChoice);
    warehouseSelect.disabled = warehouses.length === 0;
    warehouseSelect.required = warehouses.length > 0;
    refreshSelected();
  }
  api.listProducts().then((items) => {
    products = items;
    requestedId = new URLSearchParams(window.location.search).get("sku_id");
    const requestedProduct = products.find((item) => String(item.id) === requestedId);
    const articles = [...new Map(products.map((item) => [articleKey(item), item])).entries()];
    populateSelect(articleSelect, "Selecciona un artículo", articles.map(([key, item]) => [articleName(item), key]), requestedProduct ? articleKey(requestedProduct) : null);
    articleSelect.disabled = products.length === 0;
    submitButton.disabled = products.length === 0;
    status.textContent = products.length ? `${products.length} SKU disponibles.` : "No hay SKUs disponibles para registrar una entrada.";
    if (requestedProduct) updateVariants(String(requestedProduct.id));
    else refreshSelected();
  }).catch((error) => {
    status.className = "inventory-message error";
    status.textContent = error.message || "No se pudieron cargar los SKUs. Inténtalo de nuevo.";
  });
  form.addEventListener("input", () => { formInteracted = true; formStep = "editing"; });
  form.addEventListener("change", () => { formInteracted = true; formStep = "editing"; });
  articleSelect.addEventListener("change", () => updateVariants(null));
  sizeSelect.addEventListener("change", () => updateVariants(null));
  warehouseSelect.addEventListener("change", refreshSelected);
  purchaseOrderFile.addEventListener("change", () => {
    purchaseOrderName.textContent = purchaseOrderFile.files?.[0]?.name || "No hay archivo adjunto.";
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.hidden = true;
    quantity.setCustomValidity("");
    reference.setCustomValidity("");
    if (!form.reportValidity()) return;
    const amount = Number(quantity.value);
    if (!Number.isInteger(amount) || amount <= 0) {
      quantity.setCustomValidity("Introduce una cantidad entera mayor que cero.");
      quantity.reportValidity();
      return;
    }
    const product = resolveProduct();
    if (!product) { setMessage("Selecciona un SKU válido.", "error"); return; }
    if (product.warehouse !== warehouseSelect.value) { setMessage("El almacén seleccionado no corresponde al SKU elegido.", "error"); return; }
    submitButton.disabled = true;
    submitButton.textContent = "Registrando…";
    try {
      await api.createInboundOrder({ sku_id: product.id, quantity: amount, reference: reference.value.trim(), warehouse: product.warehouse });
      orderSubmitted = true;
      form.reset();
      purchaseOrderName.textContent = "No hay archivo adjunto.";
      selectedProduct.textContent = "";
      setMessage(`Recepción registrada: ${amount} unidades de ${product.sku} en ${product.warehouse}.`, "success");
      try {
        products = await api.listProducts();
        articleSelect.value = "";
        articleCode.value = "";
        sizeSelect.replaceChildren(new Option("Sin talla / no aplica", ""));
        sizeSelect.hidden = false;
        sizeSelect.required = false;
        warehouseSelect.value = "";
        articleSelect.disabled = products.length === 0;
        sizeSelect.disabled = true;
        warehouseSelect.disabled = true;
        status.textContent = `${products.length} SKU disponibles.`;
        refreshSelected();
      } catch { /* La recepción ya se confirmó; se conserva la confirmación del movimiento. */ }
    } catch (error) {
      setMessage(error.message || "No se pudo registrar la recepción. Inténtalo de nuevo.", "error");
    } finally {
      submitButton.disabled = products.length === 0;
      submitButton.textContent = "Registrar recepción";
    }
  });
})();
