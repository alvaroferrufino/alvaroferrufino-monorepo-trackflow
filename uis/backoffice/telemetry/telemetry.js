(() => {
  "use strict";

  const apiOrigin = window.TrackFlowApiConfig?.resolveApiOrigin?.() || window.location.origin;
  const reportStatus = document.getElementById("report-status");
  const errorBanner = document.getElementById("report-error");

  function setCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = value == null ? "—" : String(value);
    row.append(cell);
    return cell;
  }

  function setNumericCell(row, value) {
    const cell = setCell(row, value);
    cell.classList.add("telemetry-numeric");
    return cell;
  }

  function formatUtcPeriod(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    const year = date.getUTCFullYear();
    const month = String(date.getUTCMonth() + 1).padStart(2, "0");
    const day = String(date.getUTCDate()).padStart(2, "0");
    const hours = String(date.getUTCHours()).padStart(2, "0");
    const minutes = String(date.getUTCMinutes()).padStart(2, "0");
    return `${year}-${month}-${day} · ${hours}:${minutes} UTC`;
  }

  function setPeriodValue(id, isoValue) {
    const element = document.getElementById(id);
    element.textContent = formatUtcPeriod(isoValue);
    element.title = String(isoValue);
  }

  function renderRows(id, emptyId, entries, columns) {
    const body = document.getElementById(id);
    const empty = document.getElementById(emptyId);
    body.replaceChildren();
    for (const entry of entries) {
      const row = document.createElement("tr");
      for (const column of columns) column(row, entry);
      body.append(row);
    }
    empty.hidden = entries.length !== 0;
  }

  async function loadReport() {
    reportStatus.hidden = false;
    reportStatus.textContent = "Cargando reporte…";
    errorBanner.hidden = true;
    try {
      const response = await fetch(`${apiOrigin}/api/telemetry/report`, {
        headers: window.TrackFlowAuth?.authHeaders?.() || {},
        credentials: "same-origin",
      });
      if (!response.ok) {
        let detail = `Error HTTP ${response.status}`;
        try {
          const body = await response.json();
          if (typeof body.detail === "string") detail = body.detail;
        } catch {
          // Mantener el mensaje HTTP genérico si el cuerpo no es JSON.
        }
        throw new Error(detail);
      }
      const report = await response.json();
      setPeriodValue("period-from", report.period.from);
      setPeriodValue("period-to", report.period.to);
      const metrics = report.metrics;
      renderRows("events-per-day-rows", "events-per-day-empty", metrics.events_per_day, [
        (row, item) => setCell(row, item.date),
        (row, item) => setNumericCell(row, Number(item.event_count).toLocaleString("es-ES")),
      ]);
      renderRows("technical-events-rows", "technical-events-empty", metrics.technical_events_by_type, [
        (row, item) => setCell(row, item.date),
        (row, item) => setCell(row, item.event_type),
        (row, item) => setNumericCell(row, Number(item.event_count).toLocaleString("es-ES")),
        (row, item) => setNumericCell(row, `${(Number(item.proportion) * 100).toLocaleString("es-ES", { maximumFractionDigits: 1 })}%`),
      ]);
      renderRows("web-vitals-rows", "web-vitals-empty", metrics.web_vitals_summary_by_metric, [
        (row, item) => setCell(row, item.date),
        (row, item) => setCell(row, item.metric),
        (row, item) => setCell(row, item.route_family),
        (row, item) => setNumericCell(row, Number(item.sample_count).toLocaleString("es-ES")),
        (row, item) => setNumericCell(row, Number(item.mean_value).toLocaleString("es-ES", { maximumFractionDigits: 4 })),
      ]);
      const hasUnusualScale = metrics.web_vitals_summary_by_metric.some((item) =>
        (item.metric === "FCP" || item.metric === "INP" || item.metric === "TTFB") && Number(item.mean_value) > 10_000
      );
      document.getElementById("web-vitals-scale-note").hidden = !hasUnusualScale;
      reportStatus.hidden = true;
    } catch (error) {
      reportStatus.hidden = true;
      document.getElementById("report-error-text").textContent = error.message || "No se pudo cargar el reporte.";
      errorBanner.hidden = false;
    }
  }

  loadReport();
})();
