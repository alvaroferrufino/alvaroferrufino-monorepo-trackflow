const configuredApiBase = window.TRACKFLOW_API_BASE_URL || window.TRACKFLOW_API_URL || document.querySelector('meta[name="trackflow-api-base-url"]')?.content || document.querySelector('meta[name="api-base-url"]')?.content || localStorage.getItem("trackflow-api-base-url");
const apiOrigin = configuredApiBase ? new URL(configuredApiBase, window.location.origin) : new URL(window.location.origin);
if (!configuredApiBase) {
  if (["localhost", "127.0.0.1"].includes(apiOrigin.hostname)) {
    apiOrigin.protocol = "http:"; apiOrigin.hostname = "localhost"; apiOrigin.port = "8000";
  } else if (apiOrigin.hostname.endsWith(".app.github.dev")) {
    apiOrigin.hostname = apiOrigin.hostname.replace(/-\d+(?=\.app\.github\.dev$)/, "-8000");
  } else apiOrigin.port = "8000";
}
const apiBasePath = apiOrigin.pathname.replace(/\/$/, "");
const API_URL = /\/api\/incidents$/.test(apiBasePath) ? `${apiOrigin.origin}${apiBasePath}` : `${apiOrigin.origin}${apiBasePath}/api/incidents`;
const $ = (id) => document.getElementById(id);
const branches = ["central", "la_warehouse", "la_office", "zaragoza_warehouse", "zaragoza_office"];
const categories = ["lost_parcel", "delivery_failure", "inventory_discrepancy", "carrier_issue", "returns_issue", "warehouse_incident", "system_failure", "client_complaint", "other"];
const statuses = ["open", "in_progress", "resolved", "discarded"];
const origins = ["customer", "branch", "internal"];
const labels = {
  es: {
    title: "Gestor de Incidencias", subtitle: "Registra, consulta y prioriza incidencias de TrackFlow.", refresh: "Actualizar datos", tabRegister: "Registrar", tabIncidents: "Incidencias", tabSummary: "Resumen",
    errorTitle: "No se ha podido completar la solicitud", workspace: "ESPACIO DE TRABAJO", tools: "HERRAMIENTAS", analyzer: "Analizador de Incidencias", supplierDirectory: "Directorio de Proveedores", manager: "Gestor de Incidencias", operations: "Operaciones", registerTitle: "Registrar una incidencia", requiredNote: "CAMPOS OBLIGATORIOS *", titleLabel: "Título breve *", originLabel: "Origen *", chooseOrigin: "Selecciona el origen", branchLabel: "Sede *", chooseBranch: "Selecciona una sede", branchHelp: "Elige dónde se ha reportado la incidencia.", categoryLabel: "Categoría *", chooseCategory: "Selecciona una categoría", statusLabel: "Estado inicial *", descriptionLabel: "Descripción *", submit: "Registrar incidencia", submitting: "Enviando…", listTitle: "Incidencias registradas", filterStatus: "Estado", allStatuses: "Todos los estados", filterOrigin: "Origen", allOrigins: "Todos los orígenes", filterBranch: "Sede", allBranches: "Todas las sedes", filterCategory: "Categoría", allCategories: "Todas las categorías", retry: "Reintentar", loading: "Cargando incidencias…", loadingSummary: "Cargando resumen…", summaryTitle: "Resumen operativo", retryList: "No se pudo cargar la lista.", retrySummary: "No se pudo cargar el resumen.", noIncidents: "Aún no hay incidencias registradas.", noResults: "No hay incidencias que coincidan con estos filtros.", fetchError: "No se pudieron cargar los datos. Comprueba la URL de la API, que el servicio esté iniciado y que CORS permita el origen de esta página.", submitSuccess: "La incidencia se ha registrado correctamente.", submitError: "No se ha podido registrar la incidencia. Revisa los datos e inténtalo de nuevo.", statusError: "No se ha podido actualizar el estado. Se ha restaurado el valor anterior.", total: "Total de incidencias", byStatus: "Por estado", byCategory: "Por categoría", byOrigin: "Por origen", byBranch: "Por sede", saving: "Actualizando…", titleRequired: "Introduce un título.", descriptionRequired: "Añade una descripción.", originRequired: "Selecciona un origen.", branchRequired: "Selecciona una sede.", categoryRequired: "Selecciona una categoría.", statusRequired: "Selecciona un estado.", loadList: "Actualizar lista", loadSummary: "Actualizar resumen",
    branches: {central:"Central",la_warehouse:"Los Ángeles — Almacén",la_office:"Los Ángeles — Oficina",zaragoza_warehouse:"Zaragoza — Almacén",zaragoza_office:"Zaragoza — Oficina"}, categories:{lost_parcel:"Paquete extraviado",delivery_failure:"Fallo de entrega",inventory_discrepancy:"Discrepancia de inventario",carrier_issue:"Problema de carrier",returns_issue:"Incidencia de devolución",warehouse_incident:"Incidente de almacén",system_failure:"Fallo de sistema",client_complaint:"Queja de cliente",other:"Otro"}, statuses:{open:"Abierta",in_progress:"En curso",resolved:"Resuelta",discarded:"Descartada"}, origins:{customer:"Cliente",branch:"Sede",internal:"Interno"}
  },
  en: {
    title: "Incident Manager", subtitle: "Register, track and prioritize incidents across TrackFlow.", refresh: "Refresh data", tabRegister: "Register", tabIncidents: "Incidents", tabSummary: "Summary",
    errorTitle: "Could not complete the request", workspace: "WORKSPACE", tools: "TOOLS", analyzer: "Incident Analyzer", supplierDirectory: "Supplier Directory", manager: "Incident Manager", operations: "Operations", registerTitle: "Register an incident", requiredNote: "REQUIRED FIELDS *", titleLabel: "Short title *", originLabel: "Origin *", chooseOrigin: "Choose origin", branchLabel: "Branch *", chooseBranch: "Choose a branch", branchHelp: "Select the location where this incident was reported.", categoryLabel: "Category *", chooseCategory: "Choose a category", statusLabel: "Initial status *", descriptionLabel: "Description *", submit: "Register incident", submitting: "Submitting…", listTitle: "Registered incidents", filterStatus: "Status", allStatuses: "All statuses", filterOrigin: "Origin", allOrigins: "All origins", filterBranch: "Branch", allBranches: "All branches", filterCategory: "Category", allCategories: "All categories", retry: "Retry", loading: "Loading incidents…", loadingSummary: "Loading summary…", summaryTitle: "Operational summary", retryList: "Could not load the list.", retrySummary: "Could not load the summary.", noIncidents: "No incidents have been registered yet.", noResults: "No incidents match these filters.", fetchError: "Data could not be loaded. Check the API URL, that the service is running, and that CORS allows this page's origin.", submitSuccess: "The incident was registered successfully.", submitError: "The incident could not be registered. Check the details and try again.", statusError: "The status could not be updated. The previous value has been restored.", total: "Total incidents", byStatus: "By status", byCategory: "By category", byOrigin: "By origin", byBranch: "By branch", saving: "Updating…", titleRequired: "Enter a title.", descriptionRequired: "Add a description.", originRequired: "Choose an origin.", branchRequired: "Choose a branch.", categoryRequired: "Choose a category.", statusRequired: "Choose a status.", loadList: "Refresh list", loadSummary: "Refresh summary",
    branches: {central:"Central",la_warehouse:"Los Angeles — Warehouse",la_office:"Los Angeles — Office",zaragoza_warehouse:"Zaragoza — Warehouse",zaragoza_office:"Zaragoza — Office"}, categories:{lost_parcel:"Lost parcel",delivery_failure:"Delivery failure",inventory_discrepancy:"Inventory discrepancy",carrier_issue:"Carrier issue",returns_issue:"Returns issue",warehouse_incident:"Warehouse incident",system_failure:"System failure",client_complaint:"Client complaint",other:"Other"}, statuses:{open:"Open",in_progress:"In progress",resolved:"Resolved",discarded:"Discarded"}, origins:{customer:"Customer",branch:"Branch",internal:"Internal"}
  }
};
// Exact translations for seeded/historical incident copy. Free-form text entered
// by users is intentionally left untouched rather than translated speculatively.
const incidentTextTranslations = {
  "Return requested within 14-day window, awaiting approval": "Devolución solicitada dentro del plazo de 14 días, pendiente de aprobación",
  "Outer box crushed, inner product compromised": "Caja exterior aplastada; producto interior dañado",
  "Package held at sorting facility for unknown reason": "Paquete retenido en el centro de clasificación por un motivo desconocido",
  "Carrier attempted delivery but customer was not notified": "El transportista intentó entregar el paquete, pero no avisó al cliente",
  "Customer address was truncated in carrier system": "La dirección del cliente apareció incompleta en el sistema del transportista",
  "Estimated delivery date changed three times by carrier": "El transportista cambió tres veces la fecha estimada de entrega",
  "Customer reports delivery window passed with no contact": "El cliente indica que pasó la franja de entrega sin recibir noticias",
  "Delivery attempted at old address not updated in system": "Se intentó entregar en una dirección antigua que no se actualizó en el sistema",
  "Shipment marked delivered but customer has not received it": "El envío figura como entregado, pero el cliente no lo ha recibido",
  "Wrong postcode assigned during label generation": "Se asignó un código postal incorrecto al generar la etiqueta",
  "Delivery delayed due to weather conditions per carrier": "El transportista atribuye el retraso de la entrega a las condiciones meteorológicas",
  "Parcel not delivered and carrier shows no tracking updates": "El paquete no se ha entregado y el transportista no muestra actualizaciones de seguimiento",
  "Client initiating bulk return of unsold season stock": "El cliente inicia la devolución en bloque del inventario de temporada no vendido",
  "Return label sent but customer has not dropped off yet": "Se envió la etiqueta de devolución, pero el cliente aún no ha entregado el paquete",
  "Parcel delivered to wrong address, neighbour received it": "El paquete se entregó en una dirección incorrecta y lo recibió un vecino",
  "Customer wants exchange but return not yet processed": "El cliente quiere un cambio, pero la devolución aún no se ha tramitado",
  "Shipment stuck in customs clearance longer than expected": "El envío lleva más de lo previsto en el despacho de aduanas",
  "Liquid product leaked during transit, contents damaged": "El producto líquido se derramó durante el transporte y dañó el contenido",
  "Product arrived with broken packaging and cracked screen": "El producto llegó con el embalaje roto y la pantalla agrietada",
  "Investigation opened with carrier for missing parcel": "Se abrió una investigación con el transportista por un paquete perdido",
  "Customer requesting return label for damaged product": "El cliente solicita una etiqueta de devolución para un producto dañado",
  "Customer confirms parcel never arrived, tracking stuck in transit": "El cliente confirma que el paquete nunca llegó y el seguimiento sigue en tránsito",
  "Parcel expected 3 days ago, no update from carrier": "El paquete debía llegar hace 3 días y el transportista no ha actualizado el seguimiento",
  "Customer sent photo evidence of damage on arrival": "El cliente envió fotos como prueba de los daños a la llegada",
  "Out of stock": "Falta de Stock",
};
const incidentTextTranslationLookup = new Map();
for (const [english, spanish] of Object.entries(incidentTextTranslations)) {
  incidentTextTranslationLookup.set(`en:${english}`, english);
  incidentTextTranslationLookup.set(`es:${english}`, spanish);
  incidentTextTranslationLookup.set(`es:${spanish}`, spanish);
  incidentTextTranslationLookup.set(`en:${spanish}`, english);
}
function localizedIncidentText(value) {
  return incidentTextTranslationLookup.get(`${language}:${value}`) || value;
}
let language = localStorage.getItem("trackflow-language") || (navigator.language?.toLowerCase().startsWith("es") ? "es" : "en");
let incidents = [];
let summaryData = null;
let submitting = false;
const t = (key) => labels[language][key] || labels.en[key] || key;

function authHeaders(json = false) {
  const headers = json ? {"Content-Type":"application/json"} : {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}
function getToken() {
  return localStorage.getItem("access_token") || sessionStorage.getItem("access_token") || localStorage.getItem("trackflow_access_token");
}
async function api(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {...options, headers:{...authHeaders(Boolean(options.body)), ...(options.headers || {})}});
  if (!response.ok) {
    const error = new Error(`HTTP ${response.status}`);
    try { error.payload = await response.json(); } catch {
      console.warn("La API devolvió un error que no se pudo interpretar (incidencias).");
    }
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}
function safeError(error, fallback = t("fetchError")) {
  if (error instanceof TypeError || error.name === "NetworkError") return language === "es" ? `Error de red/CORS al contactar ${API_URL}. Verifica que la API esté disponible y que permita el origen ${window.location.origin}.` : `Network/CORS error contacting ${API_URL}. Verify the API is available and allows origin ${window.location.origin}.`;
  if (error.status === 401) return language === "es" ? "Autenticación fallida (401): no hay una sesión válida. Inicia sesión y vuelve a intentarlo." : "Authentication failed (401): no valid session. Sign in and try again.";
  if (error.status === 403) return language === "es" ? "Autorización denegada (403): tu cuenta no tiene permiso para esta operación." : "Authorization denied (403): your account is not allowed to perform this operation.";
  if (error.status === 400) return language === "es" ? `Solicitud rechazada (400): ${error.payload?.detail?.message || error.payload?.detail || "revisa los campos enviados"}.` : `Request rejected (400): ${error.payload?.detail?.message || error.payload?.detail || "check the submitted fields"}.`;
  if (error.status === 422) return language === "es" ? "Validación fallida (422): revisa los campos y sus valores permitidos." : "Validation failed (422): check the fields and their allowed values.";
  if (error.status) return language === "es" ? `La API respondió con HTTP ${error.status}. ${fallback}` : `The API returned HTTP ${error.status}. ${fallback}`;
  const detail = error.payload?.detail;
  if (detail && typeof detail === "object" && typeof detail.field === "string") return detail.message || fallback;
  return fallback;
}
function showGlobalError(message) { $("global-error-text").textContent = message; $("global-error").hidden = false; }
function clearGlobalError() { $("global-error").hidden = true; $("global-error-text").textContent = ""; }
function clearFieldErrors() { for (const field of ["title","description","origin","branch","category","status"]) { const error = $(`field-${field}-error`); error.hidden = true; error.textContent = ""; $("incident-form").elements[field].removeAttribute("aria-invalid"); } }
function fieldError(field, message) { const el = $(`field-${field}-error`); if (!el) { $("form-message").textContent = message; $("form-message").hidden = false; return; } el.textContent = message; el.hidden = false; $("incident-form").elements[field].setAttribute("aria-invalid", "true"); }
function translatePage() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach((node) => { const key = node.dataset.i18n; if (labels[language][key]) node.textContent = labels[language][key]; });
  document.querySelectorAll("[data-i18n-attr]").forEach((node) => { const [attribute,key] = node.dataset.i18nAttr.split(":"); if (labels[language][key]) node.setAttribute(attribute, labels[language][key]); });
  document.querySelectorAll("option[data-branch]").forEach((option) => { option.textContent = labels[language].branches[option.dataset.branch]; });
  const textByValue = {category:labels[language].categories,status:labels[language].statuses,origin:labels[language].origins};
  for (const [name, dictionary] of Object.entries(textByValue)) document.querySelectorAll(`select[name="${name}"],#filter-${name}`).forEach((select) => Array.from(select.options).forEach((option) => { if (dictionary[option.value]) option.textContent = dictionary[option.value]; }));
  $("refresh-all").setAttribute("aria-label", t("refresh"));
  renderIncidents();
  if (summaryData) renderSummary(summaryData);
}
function selectedFilters() { const params = new URLSearchParams(); for (const [id,key] of [["filter-status","status"],["filter-origin","origin"],["filter-branch","branch"],["filter-category","category"]]) if ($(id).value) params.set(key,$(id).value); return params.toString(); }
async function loadIncidents() {
  const list = $("incident-list"); list.replaceChildren(); const loading = document.createElement("p"); loading.className="list-state"; loading.textContent=t("loading"); list.append(loading); $("list-error").hidden=true;
  try { const query = selectedFilters(); const result = await api(`${query ? `?${query}` : ""}`); incidents = Array.isArray(result) ? result : []; renderIncidents(); $("list-count").textContent = `${incidents.length}`; }
  catch (error) { list.replaceChildren(); const state=document.createElement("p"); state.className="list-state"; state.textContent=t("fetchError"); list.append(state); $("list-error").textContent=safeError(error,t("retryList")); $("list-error").hidden=false; $("list-count").textContent="—"; }
}
function renderIncidents() {
  const list = $("incident-list"); if (!list) return; list.replaceChildren();
  if (!incidents.length) { const state=document.createElement("p"); state.className="list-state"; state.textContent=selectedFilters()?t("noResults"):t("noIncidents"); list.append(state); $("list-count").textContent="0"; return; }
  for (const item of incidents) {
    const card=document.createElement("article"); card.className="incident-card";
    const content=document.createElement("div"); const heading=document.createElement("h3"); heading.textContent=localizedIncidentText(item.title); const description=document.createElement("p"); description.textContent=localizedIncidentText(item.description); content.append(heading,description);
    const meta=document.createElement("div"); meta.className="incident-meta"; for (const value of [labels[language].categories[item.category]||item.category,labels[language].origins[item.origin]||item.origin,labels[language].branches[item.branch]||item.branch]) { const chip=document.createElement("span"); chip.className="incident-chip"; chip.textContent=value; meta.append(chip); } content.append(meta);
    const actions=document.createElement("div"); actions.className="incident-card-actions"; const label=document.createElement("label"); label.textContent=language==="es"?"Estado":"Status"; const select=document.createElement("select"); select.setAttribute("aria-label",`${label.textContent}: ${localizedIncidentText(item.title)}`); const allowed=allowedNext(item.status);
    const current=document.createElement("option"); current.value=item.status; current.textContent=labels[language].statuses[item.status]||item.status; current.selected=true; select.append(current);
    for (const next of allowed) { const option=document.createElement("option"); option.value=next; option.textContent=labels[language].statuses[next]; select.append(option); }
    select.disabled=!allowed.length; select.addEventListener("change",()=>changeStatus(item,select,select.value)); actions.append(label,select); card.append(content,actions); list.append(card);
  }
}
function allowedNext(status) { if (status==="open") return ["in_progress","discarded"]; if (status==="in_progress") return ["resolved","discarded"]; return []; }
async function changeStatus(item, select, target) {
  const previous=item.status; select.disabled=true; const next=allowedNext(previous); select.replaceChildren(); for (const status of [previous,...next]) { const option=document.createElement("option"); option.value=status; option.textContent=labels[language].statuses[status]||status; select.append(option); } select.value=target;
  try { const updated=await api(`/${encodeURIComponent(item.id)}/status`,{method:"PATCH",body:JSON.stringify({status:target})}); incidents=incidents.map((record)=>record.id===updated.id?updated:record); renderIncidents(); await loadSummary(); }
  catch (error) { item.status=previous; renderIncidents(); const box=$("list-error"); box.textContent=`${t("statusError")} ${safeError(error,t("statusError"))}`; box.hidden=false; }
}
function group(title, values, dictionary) { const section=document.createElement("section"); section.className="summary-group"; const heading=document.createElement("h3"); heading.textContent=title; section.append(heading); for (const [key,count] of Object.entries(values||{})) { const row=document.createElement("div"); row.className="summary-row"; const name=document.createElement("span"); name.textContent=dictionary[key]||key; const number=document.createElement("strong"); number.textContent=Number(count||0).toLocaleString(language==="es"?"es-ES":"en-US"); row.append(name,number); section.append(row); } return section; }
function renderSummary(data) {
  const content=$("summary-content"); if (!content) return; content.replaceChildren();
  const total=document.createElement("div"); total.className="summary-total-card"; const label=document.createElement("span"); label.textContent=t("total"); const value=document.createElement("strong"); value.textContent=Number(data.total||0).toLocaleString(language==="es"?"es-ES":"en-US"); total.append(label,value);
  content.append(total,group(t("byStatus"),data.status,labels[language].statuses),group(t("byCategory"),data.category,labels[language].categories),group(t("byOrigin"),data.origin,labels[language].origins),group(t("byBranch"),data.branch,labels[language].branches));
}
async function loadSummary() {
  const content=$("summary-content"); content.replaceChildren(); const loading=document.createElement("p"); loading.className="list-state"; loading.textContent=t("loadingSummary"); content.append(loading); $("summary-error").hidden=true;
  try { summaryData=await api("/summary"); renderSummary(summaryData); }
  catch(error) { content.replaceChildren(); const state=document.createElement("p"); state.className="list-state"; state.textContent=t("fetchError"); content.append(state); $("summary-error").textContent=safeError(error,t("retrySummary")); $("summary-error").hidden=false; }
}
$("incident-form").addEventListener("submit",async(event)=>{
  event.preventDefault(); if(submitting)return; clearFieldErrors(); $("form-message").hidden=true; $("global-success").hidden=true;
  const form=event.currentTarget; const data=new FormData(form); const payload=Object.fromEntries(["title","description","origin","branch","category","status"].map((key)=>[key,String(data.get(key)||"").trim()]));
  const required={title:t("titleRequired"),description:t("descriptionRequired"),origin:t("originRequired"),branch:t("branchRequired"),category:t("categoryRequired"),status:t("statusRequired")}; let invalid=false; for(const [field,message] of Object.entries(required)) if(!payload[field]){fieldError(field,message);invalid=true;} if(invalid){form.querySelector('[aria-invalid="true"]')?.focus();return;}
  submitting=true; const button=$("submit-incident"); button.disabled=true; button.querySelector("span").textContent=t("submitting");
  try { await api("",{method:"POST",body:JSON.stringify(payload)}); form.reset(); clearFieldErrors(); document.querySelector(".branch-field").classList.remove("branch-highlight"); $("branch-help").textContent=t("branchHelp"); $("global-success").textContent=t("submitSuccess"); $("global-success").hidden=false; clearGlobalError(); await Promise.all([loadIncidents(),loadSummary()]); }
  catch(error) { const detail=error.payload?.detail; if(detail&&typeof detail==="object"&&typeof detail.field==="string") fieldError(detail.field,detail.message||t("submitError")); else { $("form-message").textContent=safeError(error,t("submitError")); $("form-message").hidden=false; } }
  finally{submitting=false;button.disabled=false;button.querySelector("span").textContent=t("submit");}
});
$("incident-form").elements.origin.addEventListener("change",(event)=>{const highlight=event.target.value==="branch";document.querySelector(".branch-field").classList.toggle("branch-highlight",highlight);$("branch-help").textContent=highlight?(language==="es"?"Incidencia reportada desde una sede: selecciona la ubicación concreta.":"Reported by a branch team: select the specific location."):t("branchHelp");});
$("incident-form").elements.status.value="open";
for(const id of ["filter-status","filter-origin","filter-branch","filter-category"]) $(id).addEventListener("change",loadIncidents);
$("retry-list").addEventListener("click",loadIncidents); $("retry-summary").addEventListener("click",loadSummary); $("refresh-all").addEventListener("click",()=>{loadIncidents();loadSummary();});
$("language").value=language; $("language").addEventListener("change",(event)=>{language=event.target.value;localStorage.setItem("trackflow-language",language);translatePage();loadIncidents();loadSummary();});
translatePage(); loadIncidents(); loadSummary(); if(window.lucide)window.lucide.createIcons();
