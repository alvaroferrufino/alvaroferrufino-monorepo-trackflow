# Propuesta de arquitectura backend

**Nombre de la rama:** `feat/backend-architecture-proposal`

> Esta rama documenta una dirección propuesta, no un backend construido.
> La fuente funcional es el documento que realmente añadió el commit.

## 1. Propósito en lenguaje cotidiano

Una arquitectura es un plano que explica cómo repartir responsabilidades.
Como el plano de una cocina, ayuda a saber dónde recibir pedidos y preparar platos.
Una propuesta permite debatir el plano antes de comprometerse a construirlo.
No implica que las habitaciones o los servicios ya existan.

## 2. Cambio registrado

El commit `26cf3d6` se titula “docs: add backend architecture proposal”.
El commit añadió `docs/ARCHITECTURE_PROPOSAL.md` con 158 líneas.
También actualizó `memory-bank/progress.md` en dos líneas.
El historial confirma una propuesta de arquitectura en documentos.
No confirma que el backend propuesto se haya implementado.

## 3. Qué propone el documento

La propuesta recomienda capas con módulos separados por dominio de negocio.
Plantea una capa HTTP con routers y esquemas Pydantic.
Pydantic es una herramienta que comprueba y estructura los datos recibidos.
Una capa de servicios concentraría reglas operativas sin depender de HTTP.
Repositorios y adaptadores encapsularían persistencia e integraciones externas.

Un adaptador funciona como un enchufe intermedio entre dos sistemas distintos.
Un puerto es el contrato que indica qué se puede pedir a ese enchufe.
La propuesta reserva este patrón especialmente para fronteras externas.
El documento argumenta que CRUD sencillo no necesita capas ceremoniales innecesarias.

## 4. Organización funcional propuesta

El documento propone situar el servicio principal bajo `services/trackflow-api`.
Dentro de `src/trackflow_api` aparecen `main.py`, `core`, `domains` y `shared`.
Los dominios de ejemplo son inventario, transportistas, devoluciones y experiencia de cliente.
El documento menciona que otros dominios podrían añadirse más adelante.
Esta es estructura propuesta en el documento, no inventario actual de carpetas.

También propone FastAPI como aplicación y `APIRouter` para agrupar rutas.
REST significa organizar las rutas alrededor de recursos identificables.
Pydantic se plantea para validar entradas y salidas.
Los códigos HTTP deberían distinguir éxito, recurso ausente y datos inválidos.
Los ejemplos de rutas que aparecen son ilustrativos de diseño, no endpoints verificados.

## 5. Diagrama ASCII de la propuesta

```text
Cliente (web, backoffice o agente)
                 |
                 v
       Router HTTP / validación
                 |
                 v
       Servicio de dominio
          /          \
         v            v
 Repositorio      Puerto externo
         |            |
         v            v
      Datos       Adaptador concreto
```

### Lectura paso a paso

1. Un cliente pide una operación al router HTTP.
2. El router valida el formato de la petición y delega el trabajo.
3. El servicio aplica reglas del negocio, como decidir una operación.
4. Si necesita datos, usa el repositorio en lugar de mezclar SQL en la ruta.
5. Si habla con un sistema externo, llama a un contrato o puerto.
6. Un adaptador concreto traduce ese contrato al sistema externo.
7. El dibujo describe una idea del documento; no demuestra código en producción.

## 6. Decisiones explicadas sin jerga

El documento contrasta capas modulares con MVC tradicional.
MVC separa modelo, vista y controlador; puede ser familiar en aplicaciones web.
La propuesta señala que una API con varios clientes requiere cuidar el acoplamiento.
Serverless ejecuta funciones administradas bajo demanda por una plataforma.
La propuesta menciona posibles arranques fríos y dependencia de proveedor.
Arquitectura hexagonal estricta aplica contratos y adaptadores en todas partes.
El documento prefiere usar esa complejidad solo donde aporta desacoplamiento externo.

## 7. Comunicación y configuración propuestas

Los frontends consumirían HTTP/JSON en lugar de acceder directamente a bases de datos.
JSON es un formato de texto estructurado para intercambiar información.
Las variables de entorno separarían configuración de código.
CORS es una regla del navegador para permitir llamadas entre orígenes web distintos.
El texto propone declarar orígenes permitidos explícitamente.
Estas son recomendaciones del documento, no prueba de configuración presente.

## 8. Decisiones y fuera de alcance

- Se añadió una propuesta escrita y se actualizó el seguimiento del proyecto.
- El patrón sugerido combina capas, dominios y adaptadores en integraciones externas.
- La estructura de directorios es ejemplo de organización futura.
- No se implementó por este commit un servicio `trackflow-api`.
- No se crean ni confirman endpoints ejecutables por los ejemplos REST.
- No se atribuyen puertos, despliegue, credenciales ni resultados de pruebas.
- No debe confundirse una recomendación técnica con una decisión ya desplegada.

## 9. Evidencia y límites

El historial local conserva el commit `26cf3d6` y el diff de dos rutas.
El documento fuente está disponible en `docs/ARCHITECTURE_PROPOSAL.md`.
Su alcance declara explícitamente que es previo a implementar servicios.
Eso verifica la existencia y el contenido de la propuesta.
No prueba aceptación formal de cada recomendación por el equipo.
No se consultó una prueba de ejecución para este cambio documental.
No sería significativo afirmar que el servicio funciona basándose solo en el plano.

## 10. Aprendizajes

- La arquitectura ayuda a conversar sobre límites antes de escribir código.
- Los nombres de carpetas en un ejemplo no garantizan que existan en el repositorio.
- Los ejemplos de endpoints no son un contrato API vigente por sí solos.
- Cada capa debe tener un motivo, no añadirse por moda.
- Los adaptadores reducen el efecto de cambios en sistemas externos.
- Las decisiones necesitan validación con el tamaño y las necesidades del equipo.

## 11. Preguntas de entrevista

**¿Qué diferencia hay entre propuesta e implementación?**

**Respuesta sencilla**
El plano explica lo que se quiere construir; no significa que ya esté construido.

**Respuesta profesional**
Una propuesta documenta principios, alternativas y estructura prevista.
La implementación requiere código, integración y verificación; el commit aquí
solo prueba que se añadió documentación de arquitectura.

**¿Por qué separar routers y servicios?**

**Respuesta sencilla**
La ruta recibe el pedido y el servicio aplica las reglas para resolverlo.

**Respuesta profesional**
Separar transporte HTTP de lógica de aplicación limita el acoplamiento y permite
probar reglas de negocio sin depender de detalles de las solicitudes web.
Es una recomendación contenida en el documento, no una afirmación sobre todo el código actual.

**¿Para qué sirven puertos y adaptadores?**

**Respuesta sencilla**
Son un enchufe estándar y la pieza que lo conecta a cada aparato diferente.

**Respuesta profesional**
El puerto define un contrato de interacción y el adaptador implementa ese contrato
para una integración concreta. La propuesta los prioriza en fronteras externas,
evitando complejidad innecesaria en operaciones simples.

## 12. Resumen final

`feat/backend-architecture-proposal` documenta una arquitectura backend futura.
El commit `26cf3d6` añadió el documento y tocó el seguimiento del proyecto.
La evidencia no permite afirmar que exista un servicio desplegado según ese plano.
