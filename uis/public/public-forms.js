(function () {
  const STORAGE_KEY = "trackflow-lang";

  const copy = {
    es: {
      invalid: "Completa los campos obligatorios correctamente.",
      sending: "Enviando solicitud...",
      sent: "Solicitud enviada correctamente. Nuestro equipo te contactará pronto.",
      sentByEmail: "Abrimos tu cliente de correo para completar el envío.",
      sendError: "No se pudo enviar en este momento. Inténtalo de nuevo o escribe a"
    },
    en: {
      invalid: "Please complete required fields correctly.",
      sending: "Sending request...",
      sent: "Request sent successfully. Our team will contact you soon.",
      sentByEmail: "Your email app was opened to complete submission.",
      sendError: "Could not send right now. Please try again or write to"
    }
  };

  const getLang = () => (localStorage.getItem(STORAGE_KEY) === "en" ? "en" : "es");

  const setStatus = (node, message, type) => {
    if (!node) {
      return;
    }
    node.textContent = message;
    node.classList.remove("hidden", "border-emerald-300", "bg-emerald-50", "text-emerald-800", "border-amber-300", "bg-amber-50", "text-amber-800", "border-red-300", "bg-red-50", "text-red-800");

    if (type === "success") {
      node.classList.add("border-emerald-300", "bg-emerald-50", "text-emerald-800");
    } else if (type === "warning") {
      node.classList.add("border-amber-300", "bg-amber-50", "text-amber-800");
    } else {
      node.classList.add("border-red-300", "bg-red-50", "text-red-800");
    }
  };

  const buildMailtoBody = (formData) =>
    Array.from(formData.entries())
      .map(([key, value]) => `${key}: ${value}`)
      .join("\n");

  const submitWithFallback = async (form, statusNode) => {
    const t = copy[getLang()];
    const endpoint = (form.dataset.endpoint || "").trim();
    const fallbackEmail = (form.dataset.fallbackEmail || "comercial@trackflow.com").trim();
    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());

    if (endpoint) {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        throw new Error("request_failed");
      }

      setStatus(statusNode, t.sent, "success");
      form.reset();
      return;
    }

    const subject = encodeURIComponent("TrackFlow public form");
    const body = encodeURIComponent(buildMailtoBody(formData));
    window.location.href = `mailto:${fallbackEmail}?subject=${subject}&body=${body}`;
    setStatus(statusNode, t.sentByEmail, "warning");
    form.reset();
  };

  const wireForm = (formId, statusId) => {
    const form = document.getElementById(formId);
    const status = document.getElementById(statusId);

    if (!form || !status) {
      return;
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const t = copy[getLang()];

      if (!form.reportValidity()) {
        setStatus(status, t.invalid, "error");
        return;
      }

      setStatus(status, t.sending, "warning");

      try {
        await submitWithFallback(form, status);
      } catch {
        const email = form.dataset.fallbackEmail || "comercial@trackflow.com";
        setStatus(status, `${t.sendError} ${email}`, "error");
      }
    });

    document.addEventListener("trackflow:langchange", () => {
      if (status.classList.contains("hidden") || !status.textContent) {
        return;
      }
      status.classList.add("hidden");
      status.textContent = "";
    });
  };

  wireForm("careers-form", "careers-form-status");
  wireForm("pickup-form", "pickup-form-status");
})();
