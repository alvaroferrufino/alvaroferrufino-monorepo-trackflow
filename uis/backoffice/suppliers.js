const API_URL = `${window.location.origin}/api/suppliers`;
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
const phoneCodes = { USA: "+1", Spain: "+34" };
const currencies = [...new Set([
  ...(typeof Intl.supportedValuesOf === "function" ? Intl.supportedValuesOf("currency") : []),
  ..."AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN BZD CAD CDF CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GNF GTQ GYD HKD HNL HRK HTG HUF IDR ILS INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SBD SCR SDG SEK SGD SHP SLE SLL SOS SRD SSP STN SVC SYP SZL THB TJS TMT TND TOP TRY TTD TWD TZS UAH UGX USD UYU UZS VES VND VUV WST XAF XCD XOF XPF YER ZAR ZMW ZWL".split(" "),
].filter((code) => /^[A-Z]{3}$/.test(code)))].sort();
const $ = (id) => document.getElementById(id);
let suppliers = [];
let rateSupplierId = null;
let loading = false;
let statusFilter = "";

function authHeaders(json = true) {
  return window.TrackFlowAuth?.authHeaders(json ? { "Content-Type": "application/json" } : {}) || {};
}
async function request(url, options = {}) {
  const response = await fetch(url, { ...options, headers: { ...authHeaders(options.body !== undefined), ...(options.headers || {}) } });
  if (response.status === 401) {
    window.TrackFlowAuth?.clearToken();
    window.location.replace(window.TrackFlowAuth?.loginUrl() || "login.html");
    throw new Error("La sesión ha caducado. Inicia sesión de nuevo.");
  }
  return response;
}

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
  const visible = suppliers.filter((supplier) => (!country || supplier.country === country) && (!category || supplier.categories.includes(category)) && (!statusFilter || supplier.status === statusFilter));
  const rows = $("supplier-rows");
  rows.replaceChildren();
  if (!visible.length) {
    const row = document.createElement("tr");
    row.className = "empty-row";
    const cell = makeCell(loading && suppliers.length === 0 ? "Cargando proveedores…" : "No hay proveedores para los filtros seleccionados.");
    cell.colSpan = 7;
    row.append(cell);
    rows.append(row);
  }
  for (const supplier of visible) {
    const row = document.createElement("tr");
    if (supplier.status === "suspended") row.classList.add("supplier-suspended-row");
    const nameCell = document.createElement("td");
    nameCell.className = "supplier-name-cell";
    const name = document.createElement("button");
    name.type = "button";
    name.className = "supplier-profile-link";
    name.textContent = supplier.name;
    name.addEventListener("click", () => openProfile(supplier));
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
    const editDetails = document.createElement("button");
    editDetails.type = "button";
    editDetails.className = "table-action";
    editDetails.textContent = "Editar";
    editDetails.setAttribute("aria-label", `Editar ${supplier.name}`);
    editDetails.addEventListener("click", () => openEditDialog(supplier));
    actions.append(editRate, editDetails, toggleStatus);
    row.append(actions);
    rows.append(row);
  }
  const byDirectoryFilters = suppliers.filter((supplier) => (!country || supplier.country === country) && (!category || supplier.categories.includes(category)));
  $("supplier-count").textContent = String(byDirectoryFilters.length);
  $("active-count").textContent = String(byDirectoryFilters.filter((item) => item.status === "active").length);
  $("suspended-count").textContent = String(byDirectoryFilters.filter((item) => item.status === "suspended").length);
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
    const response = await request(`${API_URL}${params.size ? `?${params}` : ""}`, { headers: { "X-Read-Only": "1" } });
    if (!response.ok) throw new Error(await responseError(response));
    suppliers = await response.json();
    render();
  } catch (error) {
    showError(error instanceof TypeError ? "No se puede conectar con la API. Comprueba que el servicio esté disponible." : error.message);
  } finally {
    loading = false;
    $("refresh-button").disabled = false;
    render();
  }
}
function openProfile(supplier) {
  $("supplier-dialog-title").textContent = supplier.name;
  const details = [["País", supplier.country], ["Categorías", supplier.categories.map((c) => categoryLabels[c] || c).join(", ")], ["Tarifa", `${Number(supplier.rate_per_shipment).toLocaleString("es-ES", { minimumFractionDigits: 2 })} ${supplier.currency}`], ["Moneda", supplier.currency], ["Estado", supplier.status === "active" ? "Activo" : "Suspendido"], ["Zona de servicio", supplier.service_zone], ["Email", supplier.contact_email], ["Dirección", supplier.address], ["Teléfono", supplier.phone], ["Notas", supplier.notes]];
  const list = $("supplier-details"); list.replaceChildren();
  for (const [label, value] of details) { const wrapper = document.createElement("div"); const term = document.createElement("dt"); const description = document.createElement("dd"); term.textContent = label; description.textContent = value || "—"; wrapper.append(term, description); list.append(wrapper); }
  const edit = document.createElement("button"); edit.type = "button"; edit.className = "button button-primary supplier-profile-edit"; edit.textContent = "Editar proveedor";
  edit.addEventListener("click", () => { $("supplier-dialog").close(); openEditDialog(supplier); });
  list.append(edit);
  $("supplier-dialog").showModal();
}
function openEditDialog(supplier) {
  const form = $("supplier-edit-form"); form.elements.supplier_id.value = supplier.id;
  ensurePhoneControls(form);
  // Provide a visible required-field legend in the edit dialog as well.
  if (!form.querySelector(".required-legend")) {
    const legend = document.createElement("p"); legend.className = "required-legend";
    legend.innerHTML = '<span aria-hidden="true">*</span> Campos obligatorios';
    form.querySelector(".dialog-heading").after(legend);
  }
  for (const field of ["name", "country", "rate_per_shipment", "status", "service_zone", "contact_email", "address", "notes"]) form.elements[field].value = supplier[field] ?? "";
  for (const label of form.querySelectorAll(".supplier-form-grid label")) {
    if (!label.querySelector("[required]")) continue;
    const text = Array.from(label.childNodes).find((node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim());
    if (text && !label.querySelector(".required-mark")) {
      const caption = document.createElement("span"); caption.className = "supplier-field-label"; caption.textContent = text.textContent.trim();
      const marker = document.createElement("span"); marker.className = "required-mark"; marker.setAttribute("aria-hidden", "true"); marker.textContent = "*";
      caption.append(" ", marker); text.replaceWith(caption);
    }
  }
  const phone = splitPhone(supplier.phone, supplier.country);
  if (![...form.elements.phone_code.options].some((option) => option.value === phone.code)) {
    const option = document.createElement("option"); option.value = phone.code; option.textContent = `${supplier.country} ${phone.code}`; form.elements.phone_code.append(option);
  }
  form.elements.phone_code.value = phone.code;
  form.elements.phone_number.value = phone.number;
  syncCurrency(form, supplier.currency);
  for (const option of form.elements.categories.options) option.selected = supplier.categories.includes(option.value);
  $("edit-supplier-error").hidden = true; $("supplier-edit-dialog").showModal();
}
function ensurePhoneControls(form) {
  if (form.elements.phone_code && form.elements.phone_number) return;
  const legacy = form.elements.phone;
  if (!legacy) throw new Error("No se encontró el campo de teléfono del proveedor.");
  const wrapper = document.createElement("span"); wrapper.className = "phone-input";
  const code = document.createElement("select"); code.name = "phone_code"; code.setAttribute("aria-label", "Código de país");
  for (const [country, value] of [["USA", "+1"], ["España", "+34"]]) {
    const option = document.createElement("option"); option.value = value; option.textContent = `${country} ${value}`; code.append(option);
  }
  const number = document.createElement("input"); number.name = "phone_number"; number.type = "tel"; number.required = true; number.setAttribute("aria-label", "Número de teléfono"); number.setAttribute("inputmode", "tel");
  legacy.replaceWith(wrapper); wrapper.append(code, number);
  code.value = phoneCodes[form.elements.country?.value] || "+1";
}
function splitPhone(value, country) {
  const digits = String(value || "").trim().replace(/[^\d+]/g, "");
  const code = phoneCodes[country] || "+1";
  if (digits.startsWith(code)) return { code, number: digits.slice(code.length).trim() };
  if (digits.startsWith("+")) return { code: digits.match(/^\+\d{1,3}/)?.[0] || code, number: digits.replace(/^\+\d{1,3}/, "") };
  return { code, number: digits.replace(/^\+/, "") };
}
function syncCurrency(form, preferredCurrency = "") {
  const currency = form.elements.currency;
  const current = preferredCurrency || currency.value;
  currency.replaceChildren();
  const placeholder = document.createElement("option");
  placeholder.value = ""; placeholder.textContent = "Selecciona moneda";
  currency.append(placeholder);
  for (const code of currencies) {
    const option = document.createElement("option"); option.value = code; option.textContent = `${code} — ${currencyName(code)}`; currency.append(option);
  }
  currency.disabled = false;
  currency.value = currencies.includes(current) ? current : (form.elements.country.value === "USA" ? "USD" : form.elements.country.value === "Spain" ? "EUR" : "");
}
function currencyName(code) {
  try { return new Intl.DisplayNames(["es"], { type: "currency" }).of(code) || code; }
  catch { return code; }
}
function getPhone(form) {
  return `${form.elements.phone_code.value} ${String(form.elements.phone_number.value || "").trim()}`.trim();
}
function validateContact(email, address, phoneNumber) {
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return "Introduce un email válido (ejemplo@dominio.com).";
  if (!address.trim()) return "Introduce la dirección del proveedor.";
  if (!/^[\d\s().-]{6,}$/.test(phoneNumber.trim())) return "Introduce un teléfono válido con al menos 6 dígitos.";
  return "";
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
    const response = await request(`${API_URL}/${supplier.id}/status`, {
      method: "PATCH", body: JSON.stringify({ status }),
    });
    if (!response.ok) throw new Error(await responseError(response));
    const updated = await response.json();
    suppliers = suppliers.map((item) => item.id === updated.id ? updated : item);
    render();
    showSuccess(`${updated.name}: estado ${status === "active" ? "activo" : "suspendido"}.`);
  } catch (error) {
    showError(error instanceof TypeError ? "No se puede conectar con la API." : error.message);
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
  if (!name || !country || !categories.length || !Number.isFinite(rate) || rate <= 0 || !currency) {
    error.textContent = "Completa nombre, país, al menos una categoría, tarifa positiva y moneda.";
    error.hidden = false;
    return;
  }
  const email = String(data.get("contact_email") || "").trim();
  const phone = getPhone(form);
  const contactError = validateContact(email, String(data.get("address") || ""), form.elements.phone_number.value);
  if (contactError) {
    error.textContent = contactError;
    error.hidden = false;
    return;
  }
  if (!form.reportValidity()) return;
  const payload = {
    name, country, categories, rate_per_shipment: rate, currency,
    status: data.get("status"),
    service_zone: String(data.get("service_zone") || "").trim() || null,
    contact_email: String(data.get("contact_email") || "").trim(),
    address: String(data.get("address") || "").trim(),
    phone,
    notes: String(data.get("notes") || "").trim() || null,
  };
  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const response = await request(API_URL, { method: "POST", body: JSON.stringify(payload) });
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
    const message = requestError instanceof TypeError ? "No se puede conectar con la API." : requestError.message;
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
    const response = await request(`${API_URL}/${rateSupplierId}/rate`, { method: "PATCH", body: JSON.stringify({ rate_per_shipment: rate }) });
    if (!response.ok) throw new Error(await responseError(response));
    const updated = await response.json();
    suppliers = suppliers.map((item) => item.id === updated.id ? updated : item);
    render();
    $("rate-dialog").close();
    showSuccess(`Tarifa de ${updated.name} actualizada.`);
  } catch (requestError) {
    error.textContent = requestError instanceof TypeError ? "No se puede conectar con la API." : requestError.message;
    error.hidden = false;
  } finally {
    submit.disabled = false;
  }
});
function closeRateDialog() { $("rate-dialog").close(); }
$("close-rate-dialog").addEventListener("click", closeRateDialog);
$("cancel-rate").addEventListener("click", closeRateDialog);
$("rate-dialog").addEventListener("click", (event) => { if (event.target === $("rate-dialog")) closeRateDialog(); });
$("supplier-edit-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const country = data.get("country");
  const currency = data.get("currency");
  const error = $("edit-supplier-error");
  error.hidden = true;
  const payload = { name: String(data.get("name")).trim(), country, categories: Array.from(form.elements.categories.selectedOptions, (option) => option.value), rate_per_shipment: Number(data.get("rate_per_shipment")), currency, status: data.get("status"), service_zone: String(data.get("service_zone") || "").trim() || null, contact_email: String(data.get("contact_email") || "").trim(), address: String(data.get("address") || "").trim(), phone: getPhone(form), notes: String(data.get("notes") || "").trim() || null };
  const contactError = validateContact(payload.contact_email, payload.address, form.elements.phone_number.value);
  if (contactError) { error.textContent = contactError; error.hidden = false; return; }
  const button = form.querySelector('[type="submit"]'); button.disabled = true;
  try {
    const response = await request(`${API_URL}/${data.get("supplier_id")}`, { method: "PUT", body: JSON.stringify(payload) });
    if (!response.ok) throw new Error(await responseError(response));
    const updated = await response.json(); suppliers = suppliers.map((item) => item.id === updated.id ? updated : item); render(); $("supplier-edit-dialog").close(); showSuccess(`${updated.name} se ha actualizado correctamente.`);
  } catch (requestError) { error.textContent = requestError instanceof TypeError ? "No se puede conectar con la API." : requestError.message; error.hidden = false; }
  finally { button.disabled = false; }
});
$("supplier-dialog-close").addEventListener("click", () => $("supplier-dialog").close());
$("supplier-edit-close").addEventListener("click", () => $("supplier-edit-dialog").close());
$("supplier-edit-cancel").addEventListener("click", () => $("supplier-edit-dialog").close());
for (const [cardId, status] of [["supplier-all-card", ""], ["supplier-active-card", "active"], ["supplier-suspended-card", "suspended"]]) {
  $(cardId).addEventListener("click", () => {
    statusFilter = statusFilter === status ? "" : status;
    for (const id of ["supplier-all-card", "supplier-active-card", "supplier-suspended-card"]) $(id).setAttribute("aria-pressed", String($(id).dataset.status === statusFilter));
    render();
  });
}
for (const formId of ["supplier-form", "supplier-edit-form"]) {
  const form = $(formId);
  ensurePhoneControls(form);
  form.elements.country.addEventListener("change", () => {
    syncCurrency(form);
    const code = phoneCodes[form.elements.country.value];
    if (code) {
      if (![...form.elements.phone_code.options].some((option) => option.value === code)) {
        const option = document.createElement("option"); option.value = code; option.textContent = `${form.elements.country.value} ${code}`; form.elements.phone_code.append(option);
      }
      form.elements.phone_code.value = code;
    }
  });
  syncCurrency(form);
}
$("country-filter").addEventListener("change", loadSuppliers);
$("category-filter").addEventListener("change", loadSuppliers);
$("refresh-button").addEventListener("click", loadSuppliers);
$("dismiss-error").addEventListener("click", clearError);
window.lucide?.createIcons();
loadSuppliers();
