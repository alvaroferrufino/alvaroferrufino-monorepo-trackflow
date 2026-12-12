# Company Selection & Initial Problem Analysis — TrackFlow (Coursework / Conceptual Ideas)

> _Note: This document records the initial company selection and conceptual automation/AI ideas explored at the start of the course. These items represent ideation/proposals rather than production systems._

---

## English

### Which company did you choose and why?

I chose **TrackFlow** for the following reasons:

1. I have experience in the logistics sector and want to focus on process automation to improve efficiency by reducing costs and time.
2. Improve infrastructure and data handling.

### Departments with the most interesting problems

#### 1. Warehouse Operations

- **Idea 1: Order Ingestion and Parsing Pipeline with LLMs (AI)**
  - _Problem solved:_ Clients send orders via email in very different formats and operators transcribe them manually, wasting time and making mistakes.
  - _Solution:_ Implement an AI agent that automatically reads the inbox, extracts key information from any email format or attachment (PDF, Excel, plain text) using a Large Language Model (LLM), and structures it to inject directly into the Warehouse Management Systems (WMS / SGA).
- **Idea 2: Voice or Terminal Picking System with AI for Inventory Unification (Automation / AI)**
  - _Problem solved:_ Picking is done with paper lists and the two warehouses (Zaragoza and Los Angeles) do not share visibility, causing frequent discrepancies.
  - _Solution:_ Digitize paper lists through a mobile app that uses AI to trace the optimal picking route inside the warehouse. Each time an operator scans or confirms an item, the system deducts stock in real time and feeds the unified API, preventing nonexistent inventory from being sold.
- **Idea 3: Predictive Low-Stock Alert System (AI)**
  - _Problem solved:_ Discrepancies and stockouts are detected too late.
  - _Solution:_ A Machine Learning model that analyzes historical outbound movements for each SKU and sales velocity. The AI will automatically calculate the "reorder point" and trigger proactive alerts to both the e-commerce client and the purchasing team before stock hits zero.

#### 2. Technology

- **Idea 1: Centralized Monitoring with Smart Alerts (Automation / AI)**
  - _Problem solved:_ The architecture is a "patchwork" without telemetry and the technical team finds out about system outages via WhatsApp messages from Los Angeles.
  - _Solution:_ Configure a centralized telemetry system (such as Datadog or Grafana) with an integrated AI bot. When an endpoint or script fails, the AI will analyze the error flow and send an automatic alert to the technical channel with the exact failure context and affected systems, reducing diagnostic time.
- **Idea 2: Legacy Code Technical Documentation Agent (Generative AI)**
  - _Problem solved:_ There are point-to-point Python scripts and legacy connections that are not documented, making changes or fixes take weeks.
  - _Solution:_ Implement a generative AI assistant (Copilot-style adapted to TrackFlow's private environment) trained on the current repository. This agent can "read" the undocumented ERP code and legacy scripts to generate automatic technical documentation and explain to engineers how systems interact with one another.
- **Idea 3: Maintenance Task Orchestration and Automation (Automation)**
  - _Problem solved:_ The 7-person team spends time on manual system tasks and slow deployments (1 to 2 weeks).
  - _Solution:_ Create automated CI/CD pipelines along with scheduled scripts for automated backups and recurring health checks. This will free up the technical team to focus on building the unified API.

#### 3. Last Mile and Carrier Management (Bonus Track)

- **Idea 1: Routing Engine and Optimal Carrier Selection (AI)**
  - _Problem solved:_ Deciding which of the 8 carriers (UPS, SEUR, etc.) handles each shipment is done manually and inefficiently.
  - _Solution:_ Develop an optimization algorithm that evaluates each order's variables in milliseconds (destination address, package weight, dimensions, and urgency level) against carrier rates and constraints to automatically assign the cheapest and fastest option.
- **Idea 2: Unified Tracking Endpoint and Normalizer (Automation)**
  - _Problem solved:_ Coordinators and clients have to log into each of the 8 carriers' web portals separately to see where packages are.
  - _Solution:_ Build a pipeline that connects via API to all 8 carriers. The system will ingest each company's different delivery statuses (e.g., "En tránsito", "En reparto", "Out for delivery") and translate them into a single standard TrackFlow format to power the public end-user portal.
- **Idea 3: Predictive Performance and Incident Dashboard (AI)**
  - _Problem solved:_ There is no structured data on which routes fail most often, what real costs are incurred, or which carrier meets delivery times best.
  - _Solution:_ An advanced analytics panel that aggregates history from the unified tracking endpoint. Using predictive models, AI can identify patterns (for example: "SEUR is delayed 40% on Fridays on the Madrid route") to emit alerts and help Carlos Vega negotiate better contracts or penalties based on real data.

---

## Español

### Qué empresa elegiste y por qué

Elegí **Trackflow** por los siguientes motivos:

1. Tengo experiencia en el sector logístico y quiero enfocarme en la automatización de procesos para mejorar la eficiencia reduciendo costos y tiempo.
2. Mejorar la infraestructura y manejo de datos.

### Los departamentos con problemas más interesantes

#### 1. Operaciones de Almacén

- **Idea 1: Pipeline de Ingesta y Parseo de Pedidos con LLMs (IA)**
  - _Problema que resuelve:_ Los clientes envían los pedidos por email en formatos muy distintos y los operarios los transcriben a mano, perdiendo tiempo y cometiendo errores.
  - _Solución:_ Implementar un agente de IA que lea automáticamente la bandeja de entrada, extraiga la información clave de cualquier formato de correo o archivo adjunto (PDF, Excel, texto plano) utilizando un Modelo de Lenguaje (LLM) y la estructure para inyectarla directamente en los sistemas de gestión de almacén (SGA).
- **Idea 2: Sistema de Picking por Voz o Terminal con IA para unificación de Inventario (Automatización/IA)**
  - _Problema que resuelve:_ El picking se hace con listas en papel y los dos almacenes (Zaragoza y Los Ángeles) no comparten visibilidad, lo que genera discrepancias frecuentes.
  - _Solución:_ Digitalizar las listas de papel mediante una aplicación móvil que use IA para trazar la ruta óptima de recolección dentro del almacén. Cada vez que el operario escanea o confirma un artículo, el sistema descuenta el stock en tiempo real y alimenta la API unificada, evitando que se venda mercancía inexistente.
- **Idea 3: Sistema Predictivo de Alertas de Stock Bajo (IA)**
  - _Problema que resuelve:_ Las discrepancias y faltas de stock se detectan demasiado tarde.
  - _Solución:_ Un modelo de Machine Learning que analice el histórico de salidas de cada SKU y la velocidad de venta. La IA calculará automáticamente el "punto de pedido" y disparará alertas proactivas tanto al cliente de e-commerce como al equipo de compras antes de que se queden a cero.

#### 2. Tecnología

- **Idea 1: Monitoreo Centralizado con Alertas Inteligentes (Automatización/IA)**
  - _Problema que resuelve:_ La arquitectura es un "patchwork" sin telemetría y el equipo técnico se entera de las caídas de los sistemas por mensajes de WhatsApp desde Los Ángeles.
  - _Solución:_ Configurar un sistema de telemetría centralizado (como Datadog o Grafana) con un bot de IA integrado. Cuando un endpoint o script falle, la IA analizará el flujo del error y enviará una alerta automática al canal técnico con el contexto exacto del fallo y los sistemas afectados, reduciendo el tiempo de diagnóstico.
- **Idea 2: Agente de Documentación Técnica de Código Antiguo (IA Generativa)**
  - _Problema que resuelve:_ Existen scripts de Python punto a punto y conexiones antiguas que no están documentadas, lo que hace que cambiar o arreglar algo tome semanas.
  - _Solución:_ Implementar un asistente de IA generativa (estilo Copilot adaptado al entorno privado de TrackFlow) entrenado con el repositorio actual. Este agente puede "leer" el código no documentado del ERP y los scripts antiguos para generar documentación técnica automática y explicar a los ingenieros cómo interactúan los sistemas entre sí.
- **Idea 3: Orquestación y Automatización de Tareas de Mantenimiento (Automatización)**
  - _Problema que resuelve:_ El equipo de 7 personas gasta tiempo en tareas manuales de sistemas y despliegues lentos (1 a 2 semanas).
  - _Solución:_ Crear pipelines de integración y despliegue continuo (CI/CD) automatizados junto con scripts programados para backups automáticos y health checks (revisiones de salud del sistema) recurrentes. Esto liberará al equipo técnico para que se enfoque en desarrollar la API unificada.

#### 3. Última milla y gestión de transportistas (bonus track)

- **Idea 1: Motor de Enrutamiento y Selección Óptima de Transportista (IA)**
  - _Problema que resuelve:_ La asignación de cuál de los 8 transportistas (UPS, SEUR, etc.) lleva cada envío se decide a mano y de forma ineficiente.
  - _Solución:_ Desarrollar un algoritmo de optimización que evalúe en milisegundos las variables de cada pedido (dirección de destino, peso del paquete, dimensiones y nivel de urgencia) contra las tarifas y restricciones de los transportistas para asignar automáticamente la opción más barata y rápida.
- **Idea 2: Endpoint Unificado y Normalizador de Tracking (Automatización)**
  - _Problema que resuelve:_ Los coordinadores y clientes tienen que entrar a los portales web de cada uno los 8 transportistas por separado para ver dónde están los paquetes.
  - _Solución:_ Construir un pipeline que conecte por API con los 8 transportistas. El sistema absorberá los diferentes estados de entrega de cada empresa (ej. "En tránsito", "En reparto", "Out for delivery") y los traducirá a un único formato estándar de TrackFlow para alimentar el portal público de cara al usuario final.
- **Idea 3: Dashboard Predictivo de Rendimiento e Incidencias (IA)**
  - _Problema que resuelve:_ No existen datos estructurados sobre qué rutas fallan más, qué costes reales se manejan ni qué transportista cumple mejor los tiempos.
  - _Solución:_ Un panel de analítica avanzada que recopile el histórico del endpoint unificado de tracking. Utilizando modelos predictivos, la IA podrá identificar patrones (por ejemplo: "SEUR se retrasa un 40% los viernes en la ruta de Madrid") para emitir alertas y ayudar a Carlos Vega a negociar mejores contratos o penalizaciones basadas en datos reales.
