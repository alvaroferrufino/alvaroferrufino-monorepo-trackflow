(function () {
  "use strict";
  if (!window.TrackFlowAuth.guard()) return;
  const api = window.TrackFlowInventoryApi.createInventoryApi();
  const form = document.getElementById("outbound-form");
  const articleSelect = document.getElementById("article-select");
  const articleCode = document.getElementById("article-code");
  const sizeSelect = document.getElementById("size-select");
  const sizeStatus = document.getElementById("size-status");
  const warehouseSelect = document.getElementById("warehouse-select");
  const quantity = document.getElementById("quantity");
  const exitType = document.getElementById("exit-type");
  const tracking = document.getElementById("tracking-number");
  const trackingField = document.getElementById("tracking-field");
  const documentFile = document.getElementById("outbound-document-file");
  const documentName = document.getElementById("outbound-document-name");
  const stockAvailable = document.getElementById("stock-available");
  const warning = document.getElementById("quantity-warning");
  const fieldError = document.getElementById("quantity-error");
  const status = document.getElementById("outbound-status");
  const message = document.getElementById("submit-message");
  const formStartedAt = Date.now();
  let formStep = "form_opened";
  let orderSubmitted = false;
  let formInteracted = false;
  window.addEventListener("pagehide", () => {
    if (orderSubmitted || !formInteracted) return;
    const warehouse = warehouseSelect.value === "LA" ? "los_angeles" : warehouseSelect.value === "ZGZ" ? "zaragoza" : null;
    window.TrackFlowTelemetry?.trackOrderFormAbandonment({ orderType: "outbound", warehouse, step: formStep, startedAt: formStartedAt });
  });
  form.addEventListener("input", () => { formInteracted = true; formStep = "editing"; });
  form.addEventListener("change", () => { formInteracted = true; formStep = "editing"; });
  const submitButton = document.getElementById("submit-button");
  let products = [];

  function productSize(product) {
    const name = String(product.name || "");
    const code = String(product.sku || "");
    const explicitSize = name.match(/talla\s+([^\s·]+)/i)?.[1];
    if (explicitSize) return explicitSize;
    // Los códigos de moda suelen codificar la talla, pero los números en
    // cosmética/electrónica pueden ser volumen o parte del modelo (p. ej. 30ml, 030).
    if (product.category !== "fashion") return "";
    return code.match(/(?:^|[-_])([0-9]{1,3}(?:\/[0-9]{1,3})?)(?:$|[-_])/i)?.[1] || "";
  }
  function articleName(product) {
    return String(product.name || "").replace(/\s*[-–—,:]?\s*talla\s+[^\s·]+\s*$/i, "").replace(/\s+/g, " ").trim();
  }
  function articleKey(product) { return `${articleName(product)}|||${product.client_name}|||${product.category}`; }
  function articleProducts() { return products.filter((item) => articleKey(item) === articleSelect.value); }
  function selectedSku() {
    return articleProducts().find((item) => (!productSize(item) || productSize(item) === sizeSelect.value) && item.warehouse === warehouseSelect.value) || null;
  }
  function populateSelect(select, placeholder, options, selectedValue) {
    select.replaceChildren(new Option(placeholder, ""));
    for (const [label, value] of options) select.add(new Option(label, value));
    if (selectedValue && options.some(([, value]) => value === selectedValue)) select.value = selectedValue;
  }
  function updateStock() {
    const product = selectedSku();
    articleCode.value = product?.sku || articleProducts().find((item) => (!productSize(item) || productSize(item) === sizeSelect.value))?.sku || "";
    stockAvailable.textContent = product
      ? `Stock disponible: ${product.current_stock} unidades · Almacén ${product.warehouse} · ${product.sku}`
      : "Selecciona artículo, talla (si aplica) y almacén para consultar su stock actual.";
    updateWarning();
  }
  function updateWarning() {
    const product = selectedSku();
    const amount = Number(quantity.value);
    if (product && quantity.value && Number.isInteger(amount) && amount > Number(product.current_stock)) {
      warning.textContent = `La cantidad (${amount}) supera el stock disponible (${product.current_stock}) en ${product.warehouse}. La API confirmará si la operación puede completarse.`;
      warning.hidden = false;
    } else { warning.textContent = ""; warning.hidden = true; }
  }
  function setMessage(text, type) {
    message.textContent = text;
    message.className = `inventory-message ${type}`;
    message.hidden = false;
  }
  function setQuantityError(text) {
    fieldError.textContent = text;
    fieldError.hidden = !text;
    quantity.setAttribute("aria-invalid", text ? "true" : "false");
  }
  function configureTracking() {
    const dispatch = exitType.value === "dispatch";
    trackingField.hidden = !dispatch;
    tracking.required = dispatch;
    if (!dispatch) tracking.value = "";
  }
  function updateVariants(preferredId) {
    const candidates = articleProducts();
    const oldSize = sizeSelect.value;
    const oldWarehouse = warehouseSelect.value;
    const sizes = [...new Set(candidates.map(productSize).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es", { numeric: true }));
    populateSelect(sizeSelect, sizes.length ? "Selecciona una talla" : "Este artículo no tiene talla", sizes.map((size) => [size, size]));
    sizeSelect.disabled = sizes.length === 0;
    sizeSelect.hidden = sizes.length === 0;
    sizeSelect.required = sizes.length > 0;
    sizeStatus.textContent = sizes.length ? `${sizes.length} talla${sizes.length === 1 ? "" : "s"} disponible${sizes.length === 1 ? "" : "s"}.` : "Este artículo no tiene tallas; no es necesario seleccionar una.";
    const preferred = candidates.find((item) => String(item.id) === preferredId)
      || candidates.find((item) => productSize(item) === oldSize && item.warehouse === oldWarehouse)
      || candidates.find((item) => productSize(item) === oldSize) || candidates[0];
    if (preferred && sizes.length) sizeSelect.value = productSize(preferred);
    const variantItems = candidates.filter((item) => !sizes.length || productSize(item) === sizeSelect.value);
    const warehouses = [...new Set(variantItems.map((item) => item.warehouse))];
    const warehouse = preferred?.warehouse || (warehouses.includes(oldWarehouse) ? oldWarehouse : null);
    populateSelect(warehouseSelect, "Selecciona un almacén", warehouses.map((value) => [value, value]), warehouse);
    warehouseSelect.disabled = warehouses.length === 0;
    warehouseSelect.required = warehouses.length > 0;
    updateStock();
  }
  function populateProducts(items, requestedId) {
    products = items;
    const requestedProduct = products.find((item) => String(item.id) === requestedId);
    const articles = [...new Map(products.map((item) => [articleKey(item), item])).entries()];
    populateSelect(articleSelect, "Selecciona un artículo", articles.map(([key, item]) => [articleName(item), key]), requestedProduct ? articleKey(requestedProduct) : null);
    articleSelect.disabled = products.length === 0;
    submitButton.disabled = products.length === 0;
    status.textContent = products.length ? `${products.length} SKU disponibles.` : "No hay SKUs disponibles para registrar una salida.";
    if (requestedProduct) updateVariants(String(requestedProduct.id));
    else updateStock();
  }

  configureTracking();
  api.listProducts().then((items) => populateProducts(items, new URLSearchParams(window.location.search).get("sku_id"))).catch((error) => {
    status.className = "inventory-message error";
    status.textContent = error.message || "No se pudieron cargar los SKUs. Inténtalo de nuevo.";
  });
  articleSelect.addEventListener("change", () => { setQuantityError(""); updateVariants(null); });
  sizeSelect.addEventListener("change", () => { setQuantityError(""); updateVariants(null); });
  warehouseSelect.addEventListener("change", () => { setQuantityError(""); updateStock(); });
  quantity.addEventListener("input", () => { setQuantityError(""); updateWarning(); });
  exitType.addEventListener("change", configureTracking);
  documentFile.addEventListener("change", () => {
    documentName.textContent = documentFile.files?.[0]?.name || "No hay archivo adjunto.";
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.hidden = true;
    setQuantityError("");
    if (!form.reportValidity()) return;
    const product = selectedSku();
    if (!product) { setMessage("Selecciona un SKU válido.", "error"); return; }
    const amount = Number(quantity.value);
    if (!Number.isInteger(amount) || amount <= 0) {
      setQuantityError("Introduce una cantidad entera mayor que cero.");
      quantity.focus();
      return;
    }
    const trackingNumber = tracking.value.trim();
    if (exitType.value === "dispatch" && !trackingNumber) {
      tracking.setCustomValidity("El número de seguimiento es obligatorio para un despacho.");
      tracking.reportValidity();
      return;
    }
    tracking.setCustomValidity("");
    submitButton.disabled = true;
    submitButton.textContent = "Registrando…";
    try {
      const payload = { sku_id: product.id, quantity: amount, exit_type: exitType.value,
        tracking_number: exitType.value === "dispatch" ? trackingNumber : null, warehouse: product.warehouse };
      await api.createOutboundOrder(payload);
      orderSubmitted = true;
      setMessage(`Salida registrada: ${amount} unidades de ${product.sku} en ${product.warehouse}.`, "success");
      form.reset();
      documentName.textContent = "No hay archivo adjunto.";
      configureTracking();
      setQuantityError("");
      try { populateProducts(await api.listProducts(), null); } catch { updateStock(); }
    } catch (error) {
      if (error.status === 400) setQuantityError(error.message);
      else setMessage(error.message || "No se pudo registrar la salida. Inténtalo de nuevo.", "error");
    } finally {
      submitButton.disabled = products.length === 0;
      submitButton.textContent = "Registrar salida";
    }
  });
})();
