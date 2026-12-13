# Resumen presentación final — Monorepo TrackFlow

> Guion ejecutivo para presentar la arquitectura, el diseño de telemetría, la gobernanza de datos y el flujo de trabajo. Las afirmaciones de pruebas o despliegue se limitan a la evidencia disponible; un diseño no se presenta como una función activa.

## Mapa general del monorepo

```text
Personas usuarias / operadores / clientes
        |                                |
        v                                v
 [uis/ interfaces]                [scripts / agentes]
        |                                |
        +---------------+----------------+
                        v
                [services/api]
          FastAPI: autenticación, inventario,
          incidencias, proveedores y perfiles
                        |
                        v
         [persistencia y datos configurados]

 [packages/ y shared/] ---- modelos, esquemas,
                            analizadores y utilidades
        ^                         |
        +---- reutilizados por servicios e interfaces

 [data/] fuentes → pipelines → process → consumidores
 [infra/ y docker-compose.yml] entorno local y conexiones
 [docs/, tests/, memory-bank/, .agents/] decisiones,
                        reglas, evidencia y continuidad
```

**Cómo leerlo:** `uis/` contiene interfaces humanas; `services/` centraliza la API; `packages/` y `shared/` alojan lógica reutilizable; `data/` organiza conjuntos y transformaciones. `infra/` ayuda a configurar entornos y la documentación, pruebas, memoria y reglas de agentes guían el trabajo. Es un mapa conceptual del repositorio, no una afirmación de que todos los componentes estén desplegados juntos.

## Arquitectura del monorepo

El repositorio organiza aplicaciones y responsabilidades por carpetas para evitar que todo el proyecto dependa de una sola interfaz o módulo. El backend principal usa FastAPI y agrupa áreas como autenticación, inventario, incidencias, proveedores y perfiles. Las interfaces se encuentran bajo `uis/`; entre ellas están el backoffice y el tracker de talento.

Los paquetes compartidos permiten reutilizar modelos y lógica; `packages/incident_analyzer/` es un ejemplo de análisis que puede consumirse desde distintas entradas. Los datos y procesos se separan en `data/raw/`, `data/pipelines/`, `data/process/` y `data/eval/`. `docker-compose.yml` conecta servicios locales cuando se necesita un entorno coordinado, pero no sustituye las instrucciones de cada componente.

La regla de organización es que la interfaz viva en `uis/`, las APIs/procesos servidor en `services/`, los conjuntos y transformaciones en `data/`, y la lógica reutilizable en paquetes. Esta separación facilita localizar cambios y revisar límites; no garantiza por sí sola aislamiento perfecto ni despliegue independiente.

## Diseño de telemetría completado

La documentación de telemetría quedó integrada en `main` por PR #22 (`ea4fdf6`). El diseño define un catálogo de **21 eventos**, dividido en seis categorías: inventario/operaciones (9), autenticación/acceso (3), rendimiento/fiabilidad (2), errores/validación (2), navegación/flujos (2) y otros módulos de backoffice (3). Cinco eventos son `mandatory` y dieciséis `identified_opportunity`.

El plan humano está en `docs/telemetry/telemetry-plan.md`; `docs/telemetry/event-schemas.json` formaliza los contratos con JSON Schema Draft-07. Todos los eventos comparten Event Envelope con identificador, tiempo UTC, tipo, versión, correlación y propiedades específicas. Los contratos aplican allowlists cerradas y separan eventos de negocio, eventos de interfaz y señales de middleware.

La gobernanza limita los campos y excluye PII, credenciales, contenido de formularios/CSV y datos de transporte o entrega. La geografía también conserva su significado: proveedor usa `USA`/`Spain`; el inventario identifica los almacenes `los_angeles`/`zaragoza` y deriva país de ellos. Es un diseño para orientar instrumentación futura; **no se modificó código de aplicación para emitir los eventos** ni se afirma que exista transporte analítico activo.

**Nota didáctica:** [plan-diseno-telemetria-trackflow.md](plan-diseno-telemetria-trackflow.md)

## Gobernanza de datos

Gobernar datos significa decidir qué se recoge, para qué, con qué forma, quién puede verlo y cuánto tiempo se conserva. En este monorepo esa responsabilidad aparece en contratos de API, esquemas, documentación de dominio, pruebas y decisiones de privacidad; no es una función de una sola herramienta.

Principios presentables:

- **Minimización:** guardar y transmitir solo lo necesario para una decisión concreta.
- **Contratos explícitos:** validar tipos, enums, valores nulos y campos permitidos; evitar payloads abiertos.
- **Separación de dominios:** diferenciar personas, clientes, proveedores, almacenes e incidencias aunque algunos códigos se parezcan.
- **Identificadores controlados:** usar IDs opacos donde el análisis necesita correlación y no convertir nombres o contactos en dimensiones.
- **Privacidad antes del transporte:** filtrar y redactar en el productor; no confiar en que la cola, dashboard o analista descarte lo sensible más tarde.
- **Evidencia y límites:** distinguir archivos escritos, pruebas añadidas, pruebas ejecutadas y resultados observados.

## Flujo de trabajo en Git

El trabajo se organiza en ramas para que cada cambio tenga propósito y revisión identificables. Un flujo habitual es:

```text
main actualizado
      |
      v
rama de trabajo específica
      |
      +--> cambio acotado + pruebas/documentación
      |
      +--> revisión del diff y estado del repositorio
      v
commit descriptivo
      |
      v
push de la rama y Pull Request
      |
      v
revisión, checks y merge a main
```

La rama `docs/telemetry-design-plan` reunió la especificación y su revisión; el PR #22 se fusionó a `main`. Los commits registrados incluyen `0be60af` para el plan inicial y `d3ca285` para alinear convenciones del esquema; el merge observado es `ea4fdf6`.

Antes de un commit se revisa `git status` y el diff para evitar incluir trabajo ajeno o secretos. Después se verifica el estado de la rama y del remoto. Un commit demuestra que un cambio se registró; el merge demuestra integración; ninguno demuestra por sí mismo un despliegue o que un sistema de telemetría ya esté enviando eventos.

## Guion de presentación

- **Problema:** el monorepo reúne varios dominios y aplicaciones; sin organización, contratos y reglas de datos, se duplica lógica y se vuelve difícil medir operaciones de forma segura.
- **Construcción:** arquitectura por responsabilidades, API compartida y paquetes reutilizables; se completó además un diseño de telemetría con 21 eventos, esquemas cerrados, ubicación futura de productores y criterios de entrega.
- **Resultado:** la documentación de diseño está integrada en `main` y ofrece un contrato revisable para una implementación posterior. No se atribuye instrumentación desplegada ni una plataforma analítica activa.
- **Aprendizaje:** separar arquitectura, contrato y ejecución permite presentar con precisión qué está construido, qué está especificado y qué debe validarse después.

## Aprendizajes concretos

- La estructura de carpetas explica responsabilidades, pero las dependencias reales se confirman en código y configuración.
- Un monorepo facilita compartir contratos y cambios coordinados, pero requiere ownership y revisiones claras.
- La telemetría es un producto de datos: necesita catálogo, esquema, semántica y gobernanza antes de recolectar.
- Los códigos de país, locales e identificadores de almacén no son intercambiables solo porque compartan letras.
- La privacidad se protege en el origen con minimización y allowlists, no únicamente en el dashboard.
- Git deja trazabilidad de decisiones; un PR fusionado no es lo mismo que una prueba funcional o despliegue.
- Una presentación técnica fiable incluye límites y evidencia junto con resultados.

## Preguntas de entrevista

**¿Qué aporta un monorepo?**

**Respuesta sencilla:** mantiene varios proyectos de una empresa en una casa común, con habitaciones para cada responsabilidad.

**Respuesta profesional:** permite versionar conjuntamente interfaces, API, paquetes y contratos, facilitando cambios transversales; exige límites modulares, ownership y CI adecuados para evitar acoplamiento accidental.

**¿La telemetría ya está activa?**

**Respuesta sencilla:** no; está diseñado qué medir y cómo hacerlo, pero no se añadieron emisores.

**Respuesta profesional:** PR #22 integra el catálogo y esquemas en `main`; instrumentación, ingestión, almacenamiento, retención y visualización no forman parte de ese cambio documental.

**¿Cómo se reduce el riesgo de recopilar datos personales?**

**Respuesta sencilla:** decidir antes qué campos se permiten y no enviar los demás.

**Respuesta profesional:** minimizar y redactar en los productores, validar con esquemas de allowlist cerrada, usar identificadores opacos y restringir acceso/retención en los sistemas consumidores.

**¿Qué demuestra un merge en Git?**

**Respuesta sencilla:** que el cambio fue integrado en la rama principal, no necesariamente que se desplegó.

**Respuesta profesional:** acredita integración versionada en `main`; ejecución, pruebas, publicación y comportamiento de producción requieren evidencias independientes.
