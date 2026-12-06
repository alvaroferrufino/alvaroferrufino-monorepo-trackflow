const form = document.getElementById("lead-form");

if (form) {
  const getLang = () => {
    const stored = localStorage.getItem("trackflow-lang");
    return stored === "en" ? "en" : "es";
  };

  const copy = {
    es: {
      errors: {
        empresa: "El nombre de la empresa debe tener al menos 2 caracteres",
        contacto: "Ingresa nombre y apellido del contacto",
        email: "Ingresa un email corporativo válido (ejemplo: nombre@empresa.com)",
        telefono: "El teléfono debe incluir código de país (ejemplo: +1 213 555 0147)",
        sitio_web: "Si incluyes sitio web, debe ser una URL válida",
        pais: "Selecciona el país de operación principal",
        producto: "Selecciona el tipo de producto que manejas",
        volumen: "Selecciona el volumen mensual estimado",
        servicios: "Selecciona al menos un servicio de interés",
        trabaja_3pl: "Indica si actualmente trabajas con otro proveedor logístico",
        privacidad: "Debes aceptar la política de privacidad para continuar"
      },
      comments: "Quedan {remaining} caracteres",
      commentsExceeded: "Los comentarios no pueden exceder 500 caracteres (quedan {remaining})",
      warning:
        "Para volúmenes menores a 100 envíos mensuales, nuestros servicios podrían no ser la solución más eficiente. ¿Seguro que quieres continuar?"
    },
    en: {
      errors: {
        empresa: "Company name must be at least 2 characters long",
        contacto: "Enter first and last name of the contact person",
        email: "Enter a valid corporate email (example: name@company.com)",
        telefono: "Phone number must include country code (example: +1 213 555 0147)",
        sitio_web: "If you include a website, it must be a valid URL",
        pais: "Select the main country of operation",
        producto: "Select the type of product you handle",
        volumen: "Select the estimated monthly volume",
        servicios: "Select at least one service of interest",
        trabaja_3pl: "Indicate whether you currently work with another logistics provider",
        privacidad: "You must accept the privacy policy to continue"
      },
      comments: "{remaining} characters left",
      commentsExceeded: "Comments cannot exceed 500 characters ({remaining} left)",
      warning:
        "For volumes below 100 monthly shipments, our services may not be the most efficient solution. Are you sure you want to continue?"
    }
  };

  const t = () => copy[getLang()];

  const fields = {
    empresa: document.getElementById("empresa"),
    contacto: document.getElementById("contacto"),
    email: document.getElementById("email"),
    telefono: document.getElementById("telefono"),
    sitio_web: document.getElementById("sitio_web"),
    pais: document.getElementById("pais"),
    producto: document.getElementById("producto"),
    volumen: document.getElementById("volumen"),
    comentarios: document.getElementById("comentarios"),
    privacidad: document.getElementById("privacidad")
  };

  const groups = {
    servicios: Array.from(document.querySelectorAll('input[name="servicios"]')),
    trabaja_3pl: Array.from(document.querySelectorAll('input[name="trabaja_3pl"]'))
  };

  const warningVolumen = document.getElementById("warning-volumen");
  const successMessage = document.getElementById("success-message");
  const comentariosCounter = document.getElementById("comentarios-counter");
  const serviciosGroup = document.getElementById("servicios-group");
  const trabaja3plGroup = document.getElementById("trabaja_3pl-group");

  let hasInteracted = false;

  const setFieldErrorStyle = (field, hasError) => {
    if (!field || field.type === "checkbox" || field.type === "radio") {
      return;
    }

    field.classList.toggle("border-red-500", hasError);
    field.classList.toggle("shadow-[0_0_0_2px_rgba(239,68,68,0.15)]", hasError);
    field.classList.toggle("focus:border-red-500", hasError);
    field.classList.toggle("focus:ring-red-300", hasError);
    field.classList.toggle("border-slate-300", !hasError);
    field.classList.toggle("shadow-[0_0_0_2px_rgba(239,68,68,0.15)]", hasError);
    field.setAttribute("aria-invalid", hasError ? "true" : "false");
  };

  const setError = (name, message) => {
    const errorNode = document.getElementById(`${name}-error`);
    if (errorNode) {
      errorNode.textContent = message;
    }

    if (fields[name]) {
      setFieldErrorStyle(fields[name], Boolean(message));
    }
  };

  const clearGroupErrorStyle = (groupNode) => {
    if (!groupNode) {
      return;
    }
    groupNode.classList.remove("border-red-500", "shadow-[0_0_0_2px_rgba(239,68,68,0.15)]");
  };

  const applyGroupErrorStyle = (groupNode) => {
    if (!groupNode) {
      return;
    }
    groupNode.classList.add("border-red-500", "shadow-[0_0_0_2px_rgba(239,68,68,0.15)]");
  };

  const validateEmpresa = () => {
    const errors = t().errors;
    const value = fields.empresa.value.trim();
    if (value.length < 2) {
      setError("empresa", errors.empresa);
      return false;
    }
    setError("empresa", "");
    return true;
  };

  const validateContacto = () => {
    const errors = t().errors;
    const words = fields.contacto.value.trim().split(/\s+/).filter(Boolean);
    if (words.length < 2) {
      setError("contacto", errors.contacto);
      return false;
    }
    setError("contacto", "");
    return true;
  };

  const validateEmail = () => {
    const errors = t().errors;
    const value = fields.email.value.trim();
    const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!regex.test(value)) {
      setError("email", errors.email);
      return false;
    }
    setError("email", "");
    return true;
  };

  const validateTelefono = () => {
    const errors = t().errors;
    const value = fields.telefono.value.trim();
    const regex = /^\+\d{1,4}\s?[\d\s-]{6,}$/;
    if (!regex.test(value)) {
      setError("telefono", errors.telefono);
      return false;
    }
    setError("telefono", "");
    return true;
  };

  const validateSitioWeb = () => {
    const errors = t().errors;
    const value = fields.sitio_web.value.trim();
    if (!value) {
      setError("sitio_web", "");
      return true;
    }

    const regex = /^https?:\/\/[^\s/$.?#].[^\s]*$/i;
    if (!regex.test(value)) {
      setError("sitio_web", errors.sitio_web);
      return false;
    }

    try {
      new URL(value);
    } catch {
      setError("sitio_web", errors.sitio_web);
      return false;
    }

    setError("sitio_web", "");
    return true;
  };

  const validateSelect = (name) => {
    const errors = t().errors;
    if (!fields[name].value) {
      setError(name, errors[name]);
      return false;
    }
    setError(name, "");
    return true;
  };

  const validateServicios = () => {
    const errors = t().errors;
    const hasSelected = groups.servicios.some((checkbox) => checkbox.checked);
    const errorNode = document.getElementById("servicios-error");

    if (!hasSelected) {
      errorNode.textContent = errors.servicios;
      applyGroupErrorStyle(serviciosGroup);
      return false;
    }

    errorNode.textContent = "";
    clearGroupErrorStyle(serviciosGroup);
    return true;
  };

  const validateTrabaja3pl = () => {
    const errors = t().errors;
    const hasSelected = groups.trabaja_3pl.some((radio) => radio.checked);
    const errorNode = document.getElementById("trabaja_3pl-error");

    if (!hasSelected) {
      errorNode.textContent = errors.trabaja_3pl;
      applyGroupErrorStyle(trabaja3plGroup);
      return false;
    }

    errorNode.textContent = "";
    clearGroupErrorStyle(trabaja3plGroup);
    return true;
  };

  const validateComentarios = () => {
    const max = 500;
    const length = fields.comentarios.value.length;
    const remaining = max - length;

    comentariosCounter.textContent = t().comments.replace("{remaining}", String(remaining));

    if (length > max) {
      const message = t().commentsExceeded.replace("{remaining}", String(remaining));
      const errorNode = document.getElementById("comentarios-error");
      errorNode.textContent = message;
      setFieldErrorStyle(fields.comentarios, true);
      return false;
    }

    const errorNode = document.getElementById("comentarios-error");
    errorNode.textContent = "";
    setFieldErrorStyle(fields.comentarios, false);
    return true;
  };

  const validatePrivacidad = () => {
    const errors = t().errors;
    if (!fields.privacidad.checked) {
      setError("privacidad", errors.privacidad);
      return false;
    }
    setError("privacidad", "");
    return true;
  };

  const updateWarning = () => {
    const shouldShow = hasInteracted && fields.volumen.value === "0-100";
    warningVolumen.textContent = t().warning;
    warningVolumen.classList.toggle("hidden", !shouldShow);
  };

  const validateAll = () => {
    const validators = [
      validateEmpresa,
      validateContacto,
      validateEmail,
      validateTelefono,
      validateSitioWeb,
      () => validateSelect("pais"),
      () => validateSelect("producto"),
      () => validateSelect("volumen"),
      validateServicios,
      validateTrabaja3pl,
      validateComentarios,
      validatePrivacidad
    ];

    return validators.every((validator) => validator());
  };

  const markInteracted = () => {
    hasInteracted = true;
    updateWarning();
  };

  fields.empresa.addEventListener("input", () => {
    markInteracted();
    validateEmpresa();
  });
  fields.empresa.addEventListener("blur", validateEmpresa);

  fields.contacto.addEventListener("input", () => {
    markInteracted();
    validateContacto();
  });
  fields.contacto.addEventListener("blur", validateContacto);

  fields.email.addEventListener("input", () => {
    markInteracted();
    validateEmail();
  });
  fields.email.addEventListener("blur", validateEmail);

  fields.telefono.addEventListener("input", () => {
    markInteracted();
    validateTelefono();
  });
  fields.telefono.addEventListener("blur", validateTelefono);

  fields.sitio_web.addEventListener("input", () => {
    markInteracted();
    validateSitioWeb();
  });
  fields.sitio_web.addEventListener("blur", validateSitioWeb);

  fields.pais.addEventListener("change", () => {
    markInteracted();
    validateSelect("pais");
  });
  fields.pais.addEventListener("blur", () => validateSelect("pais"));

  fields.producto.addEventListener("change", () => {
    markInteracted();
    validateSelect("producto");
  });
  fields.producto.addEventListener("blur", () => validateSelect("producto"));

  fields.volumen.addEventListener("change", () => {
    markInteracted();
    validateSelect("volumen");
    updateWarning();
  });
  fields.volumen.addEventListener("blur", () => validateSelect("volumen"));

  groups.servicios.forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      markInteracted();
      validateServicios();
    });
  });

  groups.trabaja_3pl.forEach((radio) => {
    radio.addEventListener("change", () => {
      markInteracted();
      validateTrabaja3pl();
    });
  });

  fields.comentarios.addEventListener("input", () => {
    markInteracted();
    validateComentarios();
  });
  fields.comentarios.addEventListener("blur", validateComentarios);

  fields.privacidad.addEventListener("change", () => {
    markInteracted();
    validatePrivacidad();
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    hasInteracted = true;
    updateWarning();

    const isValid = validateAll();
    if (!isValid) {
      const firstError = form.querySelector('[aria-invalid="true"]');
      if (firstError) {
        firstError.focus();
      } else if (!validateServicios() && groups.servicios[0]) {
        groups.servicios[0].focus();
      } else if (!validateTrabaja3pl() && groups.trabaja_3pl[0]) {
        groups.trabaja_3pl[0].focus();
      }
      return;
    }

    form.classList.add("hidden");
    successMessage.classList.remove("hidden");
    successMessage.focus();
  });

  form.addEventListener("reset", () => {
    setTimeout(() => {
      Object.keys(fields).forEach((name) => {
        const errorNode = document.getElementById(`${name}-error`);
        if (errorNode) {
          errorNode.textContent = "";
        }

        if (fields[name]) {
          fields[name].removeAttribute("aria-invalid");
          setFieldErrorStyle(fields[name], false);
        }
      });

      document.getElementById("servicios-error").textContent = "";
      document.getElementById("trabaja_3pl-error").textContent = "";
      document.getElementById("comentarios-error").textContent = "";
      clearGroupErrorStyle(serviciosGroup);
      clearGroupErrorStyle(trabaja3plGroup);
      comentariosCounter.textContent = t().comments.replace("{remaining}", "500");

      warningVolumen.classList.add("hidden");
      successMessage.classList.add("hidden");
      form.classList.remove("hidden");
      hasInteracted = false;
    }, 0);
  });

  validateComentarios();

  document.addEventListener("trackflow:langchange", () => {
    updateWarning();
    validateComentarios();

    if (document.getElementById("empresa-error").textContent) {
      validateEmpresa();
    }
    if (document.getElementById("contacto-error").textContent) {
      validateContacto();
    }
    if (document.getElementById("email-error").textContent) {
      validateEmail();
    }
    if (document.getElementById("telefono-error").textContent) {
      validateTelefono();
    }
    if (document.getElementById("sitio_web-error").textContent) {
      validateSitioWeb();
    }
    if (document.getElementById("pais-error").textContent) {
      validateSelect("pais");
    }
    if (document.getElementById("producto-error").textContent) {
      validateSelect("producto");
    }
    if (document.getElementById("volumen-error").textContent) {
      validateSelect("volumen");
    }
    if (document.getElementById("servicios-error").textContent) {
      validateServicios();
    }
    if (document.getElementById("trabaja_3pl-error").textContent) {
      validateTrabaja3pl();
    }
    if (document.getElementById("privacidad-error").textContent) {
      validatePrivacidad();
    }
  });
}
