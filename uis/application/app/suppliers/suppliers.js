const apiOrigin = new URL(window.location.origin);
if (["localhost", "127.0.0.1"].includes(apiOrigin.hostname)) {
  apiOrigin.protocol = "http:";
  apiOrigin.hostname = "localhost";
  apiOrigin.port = "8000";
} else if (apiOrigin.hostname.endsWith(".app.github.dev")) {
  apiOrigin.hostname = apiOrigin.hostname.replace(/-3000(?=\.app\.github\.dev$)/, "-8000");
} else {
  apiOrigin.port = "8000";
}
const API_URL = `${apiOrigin.origin}/suppliers`;
const CATEGORIES = [
  "carrier_last_mile", "carrier_international", "warehouse_supplies",
  "packaging_materials", "reverse_logistics", "fleet_maintenance",
  "it_and_wms_software", "cleaning_and_facilities",
];
const categoryLabels = {
  carrier_last_mile: "Última milla",
  carrier_international: "Internacional",
  warehouse_supplies: "Suministros de almacén",
  packaging_materials: "Materiales de embalaje",
  reverse_logistics: "Logística inversa",
  fleet_maintenance: "Mantenimiento de flota",
  it_and_wms_software: "Software IT / WMS",
  cleaning_and_facilities: "Limpieza e instalaciones",
};
const $ = (id) => document.getElementById(id);
let suppliers = [];
let rateSupplierId = null;
let loading = false;

function showError(message) {
  $("error-text").textContent = message;
  $("error-banner").hidden = false;
}
function clearError() {
  $("error-banner").hidden = true;
  $("error-text").textContent = "";
}
function showSuccess(message) {
  $("success-message").textContent = message;
  $("success-message").hidden = false;
  window.clearTimeout(showSuccess.timer);
  showSuccess.timer = window.setTimeout(() => { $("success-message").hidden = true; }, 4500);
}
async function responseError(response) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((item) => `${item.loc?.slice(1).join(" → ") || "Dato"}: ${item.msg}`).join(". ");
    }
  } catch {
    console.warn("La API devolvió un error que no se pudo interpretar (proveedores).");
  }
  return `La operación no se pudo completar (HTTP ${response.status}).`;
}
function makeCell(text, className) {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = text;
  return cell;
}
function formatUpdated(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : new Intl.DateTimeFormat("es-ES", { dateStyle: "medium", timeStyle: "short" }).format(date);
}
function render() {
  const country = $("country-filter").value;
  const category = $("category-filter").value;
  const visible = suppliers.filter((supplier) => (!country || supplier.country === country) && (!category || supplier.categories.includes(category)));
  const rows = $("supplier-rows");
  rows.replaceChildren();
  if (!visible.length) {
    const row = document.createElement("tr");
    row.className = "empty-row";
    const cell = makeCell(loading ? "Cargando proveedores…" : "No hay proveedores para los filtros seleccionados.");
    cell.colSpan = 7;
    row.append(cell);
    rows.append(row);
  }
  for (const supplier of visible) {
    const row = document.createElement("tr");
    if (supplier.status === "suspended") row.classList.add("supplier-suspended-row");
    const nameCell = document.createElement("td");
    nameCell.className = "supplier-name-cell";
    const name = document.createElement("strong");
    name.textContent = supplier.name;
    nameCell.append(name);
    row.append(nameCell, makeCell(supplier.country, "country-cell"));
    const categoryCell = document.createElement("td");
    const chips = document.createElement("div");
    chips.className = "category-chips";
    supplier.categories.forEach((item) => {
      const chip = document.createElement("span");
      chip.className = "category-chip";
      chip.textContent = categoryLabels[item] || item;
      chips.append(chip);
    });
    categoryCell.append(chips);
    row.append(categoryCell);
    const rateCell = makeCell(`${Number(supplier.rate_per_shipment).toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${supplier.currency}`, "rate-cell");
    row.append(rateCell, makeCell(formatUpdated(supplier.updated_at), "updated-cell"));
    const statusCell = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `supplier-badge ${supplier.status === "active" ? "badge-active" : "badge-suspended"}`;
    badge.textContent = supplier.status === "active" ? "Activo" : "Suspendido";
    statusCell.append(badge);
    row.append(statusCell);
    const actions = document.createElement("td");
    actions.className = "supplier-actions";
    const editRate = document.createElement("button");
    editRate.type = "button";
    editRate.className = "table-action";
    editRate.textContent = "Tarifa";
    editRate.setAttribute("aria-label", `Actualizar tarifa de ${supplier.name}`);
    editRate.addEventListener("click", () => openRateDialog(supplier));
    const toggleStatus = document.createElement("button");
    toggleStatus.type = "button";
    toggleStatus.className = "table-action status-action";
    toggleStatus.textContent = supplier.status === "active" ? "Suspender" : "Reactivar";
    toggleStatus.setAttribute("aria-label", `${supplier.status === "active" ? "Suspender" : "Reactivar"} ${supplier.name}`);
    toggleStatus.addEventListener("click", () => updateStatus(supplier));
    actions.append(editRate, toggleStatus);
    row.append(actions);
    rows.append(row);
  }
  $("supplier-count").textContent = String(visible.length);
  $("active-count").textContent = String(visible.filter((item) => item.status === "active").length);
  $("suspended-count").textContent = String(visible.filter((item) => item.status === "suspended").length);
  $("list-status").textContent = `${visible.length} ${visible.length === 1 ? "proveedor" : "proveedores"}`;
}
async function loadSuppliers() {
  loading = true;
  clearError();
  $("refresh-button").disabled = true;
  render();
  try {
    const params = new URLSearchParams();
    if ($("country-filter").value) params.set("country", $("country-filter").value);
    if ($("category-filter").value) params.set("category", $("category-filter").value);
    const response = await fetch(`${API_URL}${params.size ? `?${params}` : ""}`);
    if (!response.ok) throw new Error(await responseError(response));
    suppliers = await response.json();
    render();
  } catch (error) {
    showError(error instanceof TypeError ? `No se puede conectar con la API. Comprueba que esté disponible en ${apiOrigin.origin}.` : error.message);
  } finally {
    loading = false;
    $("refresh-button").disabled = false;
  }
}
function openRateDialog(supplier) {
  rateSupplierId = supplier.id;
  $("rate-title").textContent = supplier.name;
  $("rate-currency").textContent = supplier.currency;
  const input = $("rate-form").elements.rate_per_shipment;
  input.value = String(supplier.rate_per_shipment);
  $("rate-error").hidden = true;
  $("rate-dialog").showModal();
  input.focus();
  input.select();
}
async function updateStatus(supplier) {
  clearError();
  const status = supplier.status === "active" ? "suspended" : "active";
  const button = document.querySelector(`[aria-label="${status === "suspended" ? "Suspender" : "Reactivar"} ${CSS.escape(supplier.name)}"]`);
  if (button) button.disabled = true;
  try {
    const response = await fetch(`${API_URL}/${supplier.id}/status`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }),
    });
    if (!response.ok) throw new Error(await responseError(response));
    const updated = await response.json();
    suppliers = suppliers.map((item) => item.id === updated.id ? updated : item);
    render();
    showSuccess(`${updated.name}: estado ${status === "active" ? "activo" : "suspendido"}.`);
  } catch (error) {
    showError(error instanceof TypeError ? `No se puede conectar con la API en ${apiOrigin.origin}.` : error.message);
    if (button) button.disabled = false;
  }
}
$("supplier-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const error = $("form-error");
  error.hidden = true;
  const data = new FormData(form);
  const name = String(data.get("name") || "").trim();
  const country = data.get("country");
  const categories = Array.from(form.elements.categories.selectedOptions, (option) => option.value);
  const rate = Number(data.get("rate_per_shipment"));
  const currency = data.get("currency");
  const expectedCurrency = country === "USA" ? "USD" : "EUR";
  if (!name || !country || !categories.length || !Number.isFinite(rate) || rate <= 0 || !currency) {
    error.textContent = "Completa nombre, país, al menos una categoría, tarifa positiva y moneda.";
    error.hidden = false;
    return;
  }
  if (currency !== expectedCurrency) {
    error.textContent = `La moneda debe ser ${expectedCurrency} para ${country}.`;
    error.hidden = false;
    return;
  }
  if (!form.reportValidity()) return;
  const payload = {
    name, country, categories, rate_per_shipment: rate, currency,
    status: data.get("status"),
    service_zone: String(data.get("service_zone") || "").trim() || null,
    contact_email: String(data.get("contact_email") || "").trim() || null,
    notes: String(data.get("notes") || "").trim() || null,
  };
  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const response = await fetch(API_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    if (!response.ok) throw new Error(await responseError(response));
    const created = await response.json();
    suppliers = [created, ...suppliers];
    form.reset();
    $("country-filter").value = "";
    $("category-filter").value = "";
    render();
    showSuccess(`${created.name} se ha registrado correctamente.`);
    clearError();
  } catch (requestError) {
    const message = requestError instanceof TypeError ? `No se puede conectar con la API en ${apiOrigin.origin}.` : requestError.message;
    error.textContent = message;
    error.hidden = false;
  } finally {
    submit.disabled = false;
  }
});
$("rate-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const rate = Number(new FormData(form).get("rate_per_shipment"));
  const error = $("rate-error");
  error.hidden = true;
  if (!Number.isFinite(rate) || rate <= 0) {
    error.textContent = "Introduce una tarifa mayor que cero.";
    error.hidden = false;
    return;
  }
  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const response = await fetch(`${API_URL}/${rateSupplierId}/rate`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rate_per_shipment: rate }) });
    if (!response.ok) throw new Error(await responseError(response));
    const updated = await response.json();
    suppliers = suppliers.map((item) => item.id === updated.id ? updated : item);
    render();
    $("rate-dialog").close();
    showSuccess(`Tarifa de ${updated.name} actualizada.`);
  } catch (requestError) {
    error.textContent = requestError instanceof TypeError ? `No se puede conectar con la API en ${apiOrigin.origin}.` : requestError.message;
    error.hidden = false;
  } finally {
    submit.disabled = false;
  }
});
function closeRateDialog() { $("rate-dialog").close(); }
$("close-rate-dialog").addEventListener("click", closeRateDialog);
$("cancel-rate").addEventListener("click", closeRateDialog);
$("rate-dialog").addEventListener("click", (event) => { if (event.target === $("rate-dialog")) closeRateDialog(); });
$("country-filter").addEventListener("change", loadSuppliers);
$("category-filter").addEventListener("change", loadSuppliers);
$("refresh-button").addEventListener("click", loadSuppliers);
$("dismiss-error").addEventListener("click", clearError);
window.lucide?.createIcons();
loadSuppliers();
