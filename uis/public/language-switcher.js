(function () {
  const STORAGE_KEY = "trackflow-lang";
  const SUPPORTED_LANGS = ["es", "en"];

  const i18n = {
    es: {
      home: {
        title: "TrackFlow | Logística para e-commerce en EE. UU. y España",
        skip: "Saltar al contenido principal",
        menuButton: "Menú",
        menuButtonAria: "Abrir menú principal",
        nav: ["Inicio", "Servicios", "Cobertura", "Contacto"],
        cta: "Solicitar información",
        heroBadge: "Operación binacional 3PL",
        heroTitle: "Logística que escala con tu e-commerce",
        heroSubtitle:
          "Gestión de almacenes, entregas de última milla y logística inversa en Estados Unidos y España. Más de 15 años ayudando a marcas de moda, electrónica y cosmética a crecer sin preocuparse por la operación.",
        metrics: [
          ["15+ años", "de experiencia logística"],
          ["2 mercados", "internacionales operativos"],
          ["130+ profesionales", "en operación y tecnología"],
          ["9M€", "de facturacion anual"]
        ],
        servicesBadge: "Servicios integrados",
        servicesTitle: "Servicios",
        services: [
          ["Gestión de Almacenes", ["Almacenamiento, picking y packing", "Inventario en tiempo real", "Operamos almacenes en Los Ángeles y Zaragoza"]],
          ["Entregas de Última Milla", ["Red de carriers certificados en ambos países", "Seguimiento unificado de envíos", "Gestión de incidencias y devoluciones"]],
          ["Logística Inversa", ["Gestión completa de devoluciones", "Inspección y reacondicionamiento", "Integración con tu plataforma de ventas"]]
        ],
        coverageBadge: "Cobertura",
        coverageTitle: "Cobertura binacional",
        coverage: [
          ["Estados Unidos", ["Almacén en Los Ángeles", "Cobertura nacional", "Carriers: UPS, FedEx, DHL"]],
          ["España", ["Almacén en Zaragoza", "Cobertura peninsular e islas", "Carriers: MRW, SEUR, DHL"]]
        ],
        benefitsBadge: "Por qué TrackFlow",
        benefitsTitle: "Beneficios",
        benefits: [
          ["Operación binacional", "Único operador con infraestructura propia en EE. UU. y España."],
          ["+130 profesionales", "Equipo dedicado a tu operación logística de forma continua."],
          ["Tecnología propia", "Visibilidad total de inventario y trazabilidad de pedidos."],
          ["Especialización e-commerce", "Experiencia en moda, electrónica y cosmética."]
        ],
        techBadge: "Tecnología para la gestión de envíos",
        techTitle: "Control total de inventario y entregas",
        techText:
          "Nuestra plataforma conecta almacenes, carriers y devoluciones en un solo flujo operativo con visibilidad en tiempo real para equipos de operaciones y atención al cliente.",
        techBullets: [
          "Panel unificado de pedidos e incidencias",
          "Trazabilidad por evento desde picking hasta entrega",
          "Alertas operativas para incidencias de última milla"
        ],
        clientsBadge: "Nuestros clientes",
        clientsTitle: "Sectores con los que trabajamos",
        clients: [
          ["Moda", "Operaciones con alta rotación y gestión de devoluciones estacionales."],
          ["Electrónica", "Control de inventario preciso y trazabilidad para productos sensibles."],
          ["Cosmética", "Preparación de pedidos multi-SKU con cumplimiento de tiempos exigentes."]
        ],
        esgBadge: "Criterios ESG",
        esgTitle: "Operación responsable y eficiente",
        esg: [
          ["Optimización de rutas", "Reducción de kilómetros improductivos y mejor ocupación de flota."],
          ["Empaques eficientes", "Mejoras continuas para minimizar material y volumen de envío."],
          ["Gobernanza operativa", "KPI compartidos, trazabilidad y auditoria de procesos criticos."]
        ],
        footerCols: ["Empresas", "Sobre nosotros", "Pedidos", "Contacta"],
        footerLinks: [
          "Envíos de paquetería",
          "Envíos para eCommerce",
          "Tecnología para gestión de envíos",
          "Conócenos",
          "Dónde estamos",
          "Criterios ESG",
          "Nuestros clientes",
          "Hazte cliente",
          "Trabaja con nosotros",
          "Quiero ser punto de recogida"
        ],
        contactTitle: "Contacto",
        contactLabels: ["Email", "Los Angeles", "Zaragoza"],
        footerCopy: "© 2025 TrackFlow. Todos los derechos reservados."
      },
      careers: {
        title: "Trabaja con nosotros | TrackFlow",
        skip: "Saltar al contenido principal",
        back: "Volver al sitio",
        badge: "Talento TrackFlow",
        heading: "Construye la logística del e-commerce con nosotros",
        subtitle:
          "Buscamos perfiles con mentalidad operativa y obsesión por la experiencia del cliente para nuestras operaciones en Los Ángeles y Zaragoza.",
        areas: [
          ["Operaciones", "Planificación de turnos, control de KPIs y coordinación de almacén y transporte."],
          ["Tecnología", "Automatización de procesos y visibilidad en tiempo real para la red logística."],
          ["Customer Success", "Acompañamiento a marcas para escalar operaciones sin fricción."]
        ],
        openRoles: "Vacantes abiertas",
        roles: [
          "Coordinador/a de operaciones de última milla - Los Ángeles",
          "Especialista en mejora continua de fulfillment - Zaragoza",
          "Analista de datos logísticos - Híbrido"
        ],
        formTitle: "Enviar candidatura",
        formSubtitle: "Completa tus datos y te contactaremos si encajas con alguna posición abierta.",
        formLabels: [
          "Nombre completo *",
          "Email *",
          "Teléfono *",
          "Área de interés *",
          "LinkedIn o portafolio",
          "Mensaje"
        ],
        formAreaPlaceholder: "Selecciona una opción",
        formAreaOptions: ["Operaciones", "Tecnología", "Customer Success"],
        formPrivacy: "Acepto la política de privacidad *",
        ctaPrimary: "Enviar candidatura",
        ctaSecondary: "Hablar con el equipo comercial"
      },
      pickup: {
        title: "Quiero ser punto de recogida | TrackFlow",
        skip: "Saltar al contenido principal",
        back: "Volver al sitio",
        badge: "Red de conveniencia",
        heading: "Quiero ser punto de recogida",
        subtitle:
          "Si tienes un negocio local, puedes formar parte de nuestra red de última milla y ofrecer recogida y devolución de paquetes a tus clientes.",
        blocks: [
          {
            title: "Qué necesitas",
            bullets: [
              "Local comercial activo con horario estable",
              "Espacio seguro para custodiar paquetes",
              "Conectividad para gestión básica de escaneos"
            ]
          },
          {
            title: "Qué ofrecemos",
            bullets: [
              "Formación operativa y soporte continuo",
              "Flujo de trabajo simple con trazabilidad",
              "Mayor afluencia de clientes al punto fisico"
            ]
          },
          {
            title: "Cómo empezar",
            bullets: [
              "Comparte datos de tu local y ubicación",
              "Validamos encaje operativo de zona",
              "Activación y onboarding en pocos días"
            ]
          }
        ],
        formTitle: "Solicitar alta de punto",
        formSubtitle: "Envíanos los datos de tu local y revisaremos la viabilidad operativa en tu zona.",
        formLabels: [
          "Nombre del negocio *",
          "Persona de contacto *",
          "Email *",
          "Teléfono *",
          "Ciudad *",
          "Horario de apertura *",
          "Direccion *",
          "Volumen estimado de paquetes al dia *"
        ],
        formHoursPlaceholder: "L-V 09:00-20:00",
        formVolumePlaceholder: "Selecciona una opción",
        formVolumeOptions: ["1-20", "21-50", "51-100", "100+"],
        formPrivacy: "Acepto la política de privacidad *",
        ctaPrimary: "Enviar solicitud",
        ctaSecondary: "Hablar con el equipo comercial"
      },
      application: {
        title: "Solicitud B2B | TrackFlow",
        skip: "Saltar al formulario",
        back: "Volver al sitio",
        heading: "Solicitud de información",
        subtitle:
          "Completa este formulario para que nuestro equipo comercial analice tu operación y te contacte en 24-48 horas.",
        warning:
          "Para volúmenes menores a 100 envíos mensuales, nuestros servicios podrían no ser la solución más eficiente. ¿Seguro que quieres continuar?",
        legends: ["Datos de empresa", "Perfil operativo", "Intereses", "Privacidad"],
        labels: {
          empresa: "Nombre de la empresa *",
          contacto: "Persona de contacto *",
          email: "Email corporativo *",
          telefono: "Teléfono *",
          sitio_web: "Sitio web de la empresa",
          pais: "País de operación principal *",
          producto: "Tipo de producto *",
          volumen: "Volumen mensual estimado de envíos *",
          servicios: "Servicios de interés *",
          trabaja_3pl: "¿Actualmente trabajas con otro 3PL? *",
          comentarios: "Comentarios o necesidades específicas",
          privacidad: "Acepto política de privacidad *"
        },
        options: {
          placeholder: "Selecciona una opción",
          pais: ["Estados Unidos", "España", "Ambos", "Otro"],
          producto: ["Moda", "Electrónica", "Cosmética", "Alimentación", "Otro"],
          volumen: ["0-100", "101-500", "501-2000", "2000+", "No estoy seguro"],
          servicios: ["Almacenaje", "Última milla", "Logística inversa"],
          trabaja_3pl: ["Sí", "No", "Estoy evaluando opciones"]
        },
        submit: "Enviar Solicitud",
        reset: "Limpiar formulario",
        successTitle: "¡Gracias por tu interés en TrackFlow!",
        successText1:
          "Hemos recibido tu solicitud. Nuestro equipo comercial revisará tu información y te contactará en las próximas 24-48 horas para agendar una llamada y conocer tus necesidades logísticas en detalle.",
        successText2: "Si tienes alguna consulta urgente, escríbenos directamente a comercial@trackflow.com"
      }
    },
    en: {
      home: {
        title: "TrackFlow | E-commerce logistics in the US and Spain",
        skip: "Skip to main content",
        menuButton: "Menu",
        menuButtonAria: "Open main menu",
        nav: ["Home", "Services", "Coverage", "Contact"],
        cta: "Request information",
        heroBadge: "Binational 3PL operation",
        heroTitle: "Logistics that scale with your e-commerce",
        heroSubtitle:
          "Warehouse management, last-mile deliveries, and reverse logistics in the United States and Spain. More than 15 years helping fashion, electronics, and beauty brands grow without worrying about operations.",
        metrics: [
          ["15+ years", "of logistics experience"],
          ["2 markets", "international operations"],
          ["130+ professionals", "in operations and technology"],
          ["EUR 9M", "annual revenue"]
        ],
        servicesBadge: "Integrated services",
        servicesTitle: "Services",
        services: [
          ["Warehouse Management", ["Storage, picking, and packing", "Real-time inventory", "Warehouses in Los Angeles and Zaragoza"]],
          ["Last-Mile Deliveries", ["Certified carrier network in both countries", "Unified shipment tracking", "Incident and return management"]],
          ["Reverse Logistics", ["End-to-end returns management", "Inspection and reconditioning", "Integration with your sales platform"]]
        ],
        coverageBadge: "Coverage",
        coverageTitle: "Binational coverage",
        coverage: [
          ["United States", ["Warehouse in Los Angeles", "Nationwide coverage", "Carriers: UPS, FedEx, DHL"]],
          ["Spain", ["Warehouse in Zaragoza", "Peninsular and islands coverage", "Carriers: MRW, SEUR, DHL"]]
        ],
        benefitsBadge: "Why TrackFlow",
        benefitsTitle: "Benefits",
        benefits: [
          ["Binational operation", "Only operator with own infrastructure in the US and Spain."],
          ["130+ professionals", "Team fully dedicated to your logistics operation."],
          ["Proprietary technology", "Full visibility of inventory and order traceability."],
          ["E-commerce specialization", "Experience in fashion, electronics, and beauty."]
        ],
        techBadge: "Shipping technology",
        techTitle: "Total control of inventory and deliveries",
        techText:
          "Our platform connects warehouses, carriers, and returns in a single operational flow with real-time visibility for operations and customer teams.",
        techBullets: [
          "Unified dashboard for orders and incidents",
          "Event-based traceability from picking to delivery",
          "Operational alerts for last-mile incidents"
        ],
        clientsBadge: "Our clients",
        clientsTitle: "Sectors we support",
        clients: [
          ["Fashion", "Operations with high turnover and seasonal return management."],
          ["Electronics", "Accurate inventory control and traceability for sensitive products."],
          ["Beauty", "Multi-SKU order preparation with strict delivery timelines."]
        ],
        esgBadge: "ESG criteria",
        esgTitle: "Responsible and efficient operations",
        esg: [
          ["Route optimization", "Reduced unproductive mileage and better fleet occupancy."],
          ["Efficient packaging", "Continuous improvements to reduce material usage and parcel volume."],
          ["Operational governance", "Shared KPIs, traceability, and audits for critical processes."]
        ],
        footerCols: ["Business", "About us", "Orders", "Contact"],
        footerLinks: [
          "Parcel shipping",
          "eCommerce deliveries",
          "Shipping management technology",
          "About us",
          "Where we operate",
          "ESG criteria",
          "Our clients",
          "Become a client",
          "Work with us",
          "Become a pickup point"
        ],
        contactTitle: "Contact",
        contactLabels: ["Email", "Los Angeles", "Zaragoza"],
        footerCopy: "© 2025 TrackFlow. All rights reserved."
      },
      careers: {
        title: "Work with us | TrackFlow",
        skip: "Skip to main content",
        back: "Back to website",
        badge: "TrackFlow talent",
        heading: "Build e-commerce logistics with us",
        subtitle:
          "We are looking for profiles with an operational mindset and customer experience focus for our Los Angeles and Zaragoza operations.",
        areas: [
          ["Operations", "Shift planning, KPI control, and warehouse and transport coordination."],
          ["Technology", "Process automation and real-time visibility across the logistics network."],
          ["Customer Success", "Guiding brands to scale operations without friction."]
        ],
        openRoles: "Open positions",
        roles: [
          "Last-mile operations coordinator - Los Angeles",
          "Fulfillment continuous improvement specialist - Zaragoza",
          "Logistics data analyst - Hybrid"
        ],
        formTitle: "Submit application",
        formSubtitle: "Complete your details and we will contact you if your profile matches any open role.",
        formLabels: [
          "Full name *",
          "Email *",
          "Phone *",
          "Area of interest *",
          "LinkedIn or portfolio",
          "Message"
        ],
        formAreaPlaceholder: "Select an option",
        formAreaOptions: ["Operations", "Technology", "Customer Success"],
        formPrivacy: "I accept the privacy policy *",
        ctaPrimary: "Submit application",
        ctaSecondary: "Talk to the sales team"
      },
      pickup: {
        title: "Become a pickup point | TrackFlow",
        skip: "Skip to main content",
        back: "Back to website",
        badge: "Convenience network",
        heading: "Become a pickup point",
        subtitle:
          "If you run a local business, you can join our last-mile network and offer package pickup and returns to your customers.",
        blocks: [
          {
            title: "What you need",
            bullets: [
              "An active retail location with stable opening hours",
              "A secure area to store parcels",
              "Connectivity for basic scanning operations"
            ]
          },
          {
            title: "What we offer",
            bullets: [
              "Operational training and ongoing support",
              "Simple workflow with traceability",
              "Higher customer foot traffic to your store"
            ]
          },
          {
            title: "How to start",
            bullets: [
              "Share your store details and location",
              "We validate operational fit in your area",
              "Activation and onboarding in a few days"
            ]
          }
        ],
        formTitle: "Request pickup point onboarding",
        formSubtitle: "Send your store details and we will review operational fit in your area.",
        formLabels: [
          "Business name *",
          "Contact person *",
          "Email *",
          "Phone *",
          "City *",
          "Opening hours *",
          "Address *",
          "Estimated parcels per day *"
        ],
        formHoursPlaceholder: "Mon-Fri 09:00-20:00",
        formVolumePlaceholder: "Select an option",
        formVolumeOptions: ["1-20", "21-50", "51-100", "100+"],
        formPrivacy: "I accept the privacy policy *",
        ctaPrimary: "Submit request",
        ctaSecondary: "Talk to the sales team"
      },
      application: {
        title: "B2B Request | TrackFlow",
        skip: "Skip to form",
        back: "Back to website",
        heading: "Information request",
        subtitle:
          "Complete this form so our sales team can review your operation and contact you within 24-48 hours.",
        warning:
          "For volumes below 100 monthly shipments, our services may not be the most efficient solution. Are you sure you want to continue?",
        legends: ["Company details", "Operational profile", "Interests", "Privacy"],
        labels: {
          empresa: "Company name *",
          contacto: "Contact person *",
          email: "Corporate email *",
          telefono: "Phone *",
          sitio_web: "Company website",
          pais: "Main country of operation *",
          producto: "Product type *",
          volumen: "Estimated monthly shipment volume *",
          servicios: "Services of interest *",
          trabaja_3pl: "Are you currently working with another 3PL? *",
          comentarios: "Comments or specific needs",
          privacidad: "I accept the privacy policy *"
        },
        options: {
          placeholder: "Select an option",
          pais: ["United States", "Spain", "Both", "Other"],
          producto: ["Fashion", "Electronics", "Beauty", "Food", "Other"],
          volumen: ["0-100", "101-500", "501-2000", "2000+", "I am not sure"],
          servicios: ["Warehousing", "Last mile", "Reverse logistics"],
          trabaja_3pl: ["Yes", "No", "I am evaluating options"]
        },
        submit: "Submit Request",
        reset: "Clear form",
        successTitle: "Thank you for your interest in TrackFlow!",
        successText1:
          "We have received your request. Our sales team will review your information and contact you within the next 24-48 hours to schedule a call and understand your logistics needs in detail.",
        successText2: "If you have any urgent inquiry, write to us directly at comercial@trackflow.com"
      }
    }
  };

  const getLang = () => {
    const stored = localStorage.getItem(STORAGE_KEY);
    return SUPPORTED_LANGS.includes(stored) ? stored : "es";
  };

  const setLangButtons = (lang) => {
    document.querySelectorAll("[data-lang-switch]").forEach((btn) => {
      const active = btn.dataset.langSwitch === lang;
      btn.classList.toggle("bg-slate-800", active);
      btn.classList.toggle("text-white", active);
      btn.classList.toggle("text-slate-300", !active);
      btn.classList.toggle("font-bold", active);
      btn.classList.toggle("font-semibold", !active);
    });
  };

  const setText = (selector, text) => {
    const node = document.querySelector(selector);
    if (node && typeof text === "string") {
      node.textContent = text;
    }
  };

  const setListTexts = (selector, values) => {
    const nodes = document.querySelectorAll(selector);
    values.forEach((value, idx) => {
      if (nodes[idx]) {
        nodes[idx].textContent = value;
      }
    });
  };

  const updateInputLabelTexts = (selector, values) => {
    const labels = document.querySelectorAll(selector);
    values.forEach((value, idx) => {
      const label = labels[idx];
      if (!label) {
        return;
      }
      const textNode = Array.from(label.childNodes).find(
        (n) => n.nodeType === Node.TEXT_NODE && n.nodeValue.trim() !== ""
      );
      if (textNode) {
        textNode.nodeValue = ` ${value}`;
      } else {
        label.append(document.createTextNode(` ${value}`));
      }
    });
  };

  const applyHome = (lang) => {
    const t = i18n[lang].home;
    document.documentElement.lang = lang;
    document.title = t.title;

    setText('a[href="#contenido-principal"]', t.skip);
    setText("#menu-toggle", t.menuButton);
    const menuBtn = document.getElementById("menu-toggle");
    if (menuBtn) {
      menuBtn.setAttribute("aria-label", t.menuButtonAria);
    }

    setListTexts("nav[aria-label='Navegación principal'] a", t.nav);
    setListTexts("#menu-movil a[href^='#']", t.nav);

    setText("header a[href='application.html']", t.cta);
    setText("#menu-movil a[href='application.html']", t.cta);

    setText("#hero p", t.heroBadge);
    setText("#hero h1", t.heroTitle);
    setText("#hero p.mt-5", t.heroSubtitle);
    setText("#hero a[href='application.html']", t.cta);

    const metricCards = document.querySelectorAll("section[aria-label] article");
    t.metrics.forEach((metric, idx) => {
      const card = metricCards[idx];
      if (!card) {
        return;
      }
      const ps = card.querySelectorAll("p");
      if (ps[0]) {
        ps[0].textContent = metric[0];
      }
      if (ps[1]) {
        ps[1].textContent = metric[1];
      }
    });

    setText("#servicios .mb-3", t.servicesBadge);
    setText("#servicios h2", t.servicesTitle);
    const serviceCards = document.querySelectorAll("#servicios article");
    t.services.forEach((service, idx) => {
      const card = serviceCards[idx];
      if (!card) {
        return;
      }
      const title = card.querySelector("h3");
      const bullets = card.querySelectorAll("ul li");
      if (title) {
        title.textContent = service[0];
      }
      service[1].forEach((bullet, bIdx) => {
        if (bullets[bIdx]) {
          bullets[bIdx].textContent = bullet;
        }
      });
    });

    setText("#cobertura .mb-3", t.coverageBadge);
    setText("#cobertura h2", t.coverageTitle);
    const coverageCards = document.querySelectorAll("#cobertura article");
    t.coverage.forEach((item, idx) => {
      const card = coverageCards[idx];
      if (!card) {
        return;
      }
      const h3 = card.querySelector("h3");
      const bullets = card.querySelectorAll("ul li");
      if (h3) {
        h3.textContent = item[0];
      }
      item[1].forEach((bullet, bIdx) => {
        if (bullets[bIdx]) {
          bullets[bIdx].textContent = bullet;
        }
      });
    });

    setText("#beneficios .mb-3", t.benefitsBadge);
    setText("#beneficios h2", t.benefitsTitle);
    const benefitCards = document.querySelectorAll("#beneficios article");
    t.benefits.forEach((item, idx) => {
      const card = benefitCards[idx];
      if (!card) {
        return;
      }
      const h3 = card.querySelector("h3");
      const p = card.querySelector("p");
      if (h3) {
        h3.textContent = item[0];
      }
      if (p) {
        p.textContent = item[1];
      }
    });

    setText("#contacto h2", t.contactTitle);
    setListTexts("#contacto h3", t.contactLabels);

    setText("#tecnologia .mb-3", t.techBadge);
    setText("#tecnologia h2", t.techTitle);
    setText("#tecnologia p.mt-4", t.techText);
    setListTexts("#tecnologia ul li", t.techBullets);

    setText("#clientes .mb-3", t.clientsBadge);
    setText("#clientes h2", t.clientsTitle);
    const clientCards = document.querySelectorAll("#clientes article");
    t.clients.forEach((item, idx) => {
      const card = clientCards[idx];
      if (!card) {
        return;
      }
      const h3 = card.querySelector("h3");
      const p = card.querySelector("p");
      if (h3) {
        h3.textContent = item[0];
      }
      if (p) {
        p.textContent = item[1];
      }
    });

    setText("#esg .mb-3", t.esgBadge);
    setText("#esg h2", t.esgTitle);
    const esgCards = document.querySelectorAll("#esg article");
    t.esg.forEach((item, idx) => {
      const card = esgCards[idx];
      if (!card) {
        return;
      }
      const h3 = card.querySelector("h3");
      const p = card.querySelector("p");
      if (h3) {
        h3.textContent = item[0];
      }
      if (p) {
        p.textContent = item[1];
      }
    });

    setListTexts("footer section h3", t.footerCols);

    const footerLinks = document.querySelectorAll("footer section a[href]");
    t.footerLinks.forEach((text, idx) => {
      if (footerLinks[idx]) {
        footerLinks[idx].textContent = text;
      }
    });

    setText("footer p", t.footerCopy);
  };

  const applyApplication = (lang) => {
    const t = i18n[lang].application;
    document.documentElement.lang = lang;
    document.title = t.title;

    setText('a[href="#formulario"]', t.skip);
    setText("header a[href='index.html']:last-child", t.back);
    setText("main h1", t.heading);
    setText("main h1 + p", t.subtitle);
    setText("#warning-volumen", t.warning);

    setListTexts("fieldset legend", t.legends);

    setText('label[for="empresa"]', t.labels.empresa);
    setText('label[for="contacto"]', t.labels.contacto);
    setText('label[for="email"]', t.labels.email);
    setText('label[for="telefono"]', t.labels.telefono);
    setText('label[for="sitio_web"]', t.labels.sitio_web);
    setText('label[for="pais"]', t.labels.pais);
    setText('label[for="producto"]', t.labels.producto);
    setText('label[for="volumen"]', t.labels.volumen);
    setText('label[for="comentarios"]', t.labels.comentarios);
    setText('label[for="privacidad"] span', t.labels.privacidad);

    const serviciosTitle = document.querySelector("#servicios-group")?.previousElementSibling;
    if (serviciosTitle) {
      serviciosTitle.textContent = t.labels.servicios;
    }
    const trabajaTitle = document.querySelector("#trabaja_3pl-group")?.previousElementSibling;
    if (trabajaTitle) {
      trabajaTitle.textContent = t.labels.trabaja_3pl;
    }

    const webInput = document.getElementById("sitio_web");
    if (webInput) {
      webInput.placeholder = lang === "en" ? "https://www.company.com" : "https://www.empresa.com";
    }

    const paisOptions = document.querySelectorAll("#pais option");
    if (paisOptions.length >= 5) {
      paisOptions[0].textContent = t.options.placeholder;
      t.options.pais.forEach((opt, idx) => {
        paisOptions[idx + 1].textContent = opt;
      });
    }

    const productoOptions = document.querySelectorAll("#producto option");
    if (productoOptions.length >= 6) {
      productoOptions[0].textContent = t.options.placeholder;
      t.options.producto.forEach((opt, idx) => {
        productoOptions[idx + 1].textContent = opt;
      });
    }

    const volumenOptions = document.querySelectorAll("#volumen option");
    if (volumenOptions.length >= 6) {
      volumenOptions[0].textContent = t.options.placeholder;
      t.options.volumen.forEach((opt, idx) => {
        volumenOptions[idx + 1].textContent = opt;
      });
    }

    updateInputLabelTexts("#servicios-group label", t.options.servicios);
    updateInputLabelTexts("#trabaja_3pl-group label", t.options.trabaja_3pl);

    setText("button[type='submit']", t.submit);
    setText("button[type='reset']", t.reset);
    setText("#success-message h2", t.successTitle);
    const successParagraphs = document.querySelectorAll("#success-message p");
    if (successParagraphs[0]) {
      successParagraphs[0].textContent = t.successText1;
    }
    if (successParagraphs[1]) {
      successParagraphs[1].textContent = t.successText2;
    }
  };

  const applyCareers = (lang) => {
    const t = i18n[lang].careers;
    document.documentElement.lang = lang;
    document.title = t.title;

    setText('a[href="#contenido"]', t.skip);
    setText("header a[href='index.html']:last-child", t.back);
    setText("main section > p", t.badge);
    setText("main h1", t.heading);
    setText("main h1 + p", t.subtitle);

    const areaCards = document.querySelectorAll("main .md\\:grid-cols-3 article");
    t.areas.forEach((area, idx) => {
      const card = areaCards[idx];
      if (!card) {
        return;
      }
      const h2 = card.querySelector("h2");
      const p = card.querySelector("p");
      if (h2) {
        h2.textContent = area[0];
      }
      if (p) {
        p.textContent = area[1];
      }
    });

    const rolesSection = document.querySelector("main section .mt-8.rounded-xl");
    if (rolesSection) {
      const h2 = rolesSection.querySelector("h2");
      if (h2) {
        h2.textContent = t.openRoles;
      }
      setListTexts("main section .mt-8.rounded-xl li", t.roles);
    }

    setText("#careers-form-title", t.formTitle);
    setText("#careers-form-subtitle", t.formSubtitle);
    setListTexts("#careers-form label[for]", t.formLabels);
    const areaOptions = document.querySelectorAll("#careers-area option");
    if (areaOptions.length >= 4) {
      areaOptions[0].textContent = t.formAreaPlaceholder;
      t.formAreaOptions.forEach((opt, idx) => {
        areaOptions[idx + 1].textContent = opt;
      });
    }
    setText("label[for='careers-privacy'] span", t.formPrivacy);
    setText("#careers-form button[type='submit']", t.ctaPrimary);
    setText("#careers-form a[href='application.html']", t.ctaSecondary);
  };

  const applyPickup = (lang) => {
    const t = i18n[lang].pickup;
    document.documentElement.lang = lang;
    document.title = t.title;

    setText('a[href="#contenido"]', t.skip);
    setText("header a[href='index.html']:last-child", t.back);
    setText("main section > p", t.badge);
    setText("main h1", t.heading);
    setText("main h1 + p", t.subtitle);

    const blocks = document.querySelectorAll("main .md\\:grid-cols-3 article");
    t.blocks.forEach((block, idx) => {
      const card = blocks[idx];
      if (!card) {
        return;
      }
      const h2 = card.querySelector("h2");
      if (h2) {
        h2.textContent = block.title;
      }
      const lis = card.querySelectorAll("li");
      block.bullets.forEach((bullet, bIdx) => {
        if (lis[bIdx]) {
          lis[bIdx].textContent = bullet;
        }
      });
    });

    setText("#pickup-form-title", t.formTitle);
    setText("#pickup-form-subtitle", t.formSubtitle);
    setListTexts("#pickup-form label[for]", t.formLabels);
    const pickupHours = document.getElementById("pickup-hours");
    if (pickupHours) {
      pickupHours.placeholder = t.formHoursPlaceholder;
    }
    const pickupOptions = document.querySelectorAll("#pickup-volume option");
    if (pickupOptions.length >= 5) {
      pickupOptions[0].textContent = t.formVolumePlaceholder;
      t.formVolumeOptions.forEach((opt, idx) => {
        pickupOptions[idx + 1].textContent = opt;
      });
    }
    setText("label[for='pickup-privacy'] span", t.formPrivacy);
    setText("#pickup-form button[type='submit']", t.ctaPrimary);
    setText("#pickup-form a[href='application.html']", t.ctaSecondary);
  };

  const apply = (lang) => {
    localStorage.setItem(STORAGE_KEY, lang);
    setLangButtons(lang);

    if (document.getElementById("lead-form")) {
      applyApplication(lang);
    } else if (window.location.pathname.endsWith("/careers.html") || window.location.pathname.endsWith("careers.html")) {
      applyCareers(lang);
    } else if (window.location.pathname.endsWith("/pickup-point.html") || window.location.pathname.endsWith("pickup-point.html")) {
      applyPickup(lang);
    } else {
      applyHome(lang);
    }

    document.dispatchEvent(new CustomEvent("trackflow:langchange", { detail: { lang } }));
  };

  const initial = getLang();
  apply(initial);

  document.querySelectorAll("[data-lang-switch]").forEach((btn) => {
    btn.addEventListener("click", () => {
      apply(btn.dataset.langSwitch);
    });
  });
})();
