# Ticket #infra-40 — Infraestructura Docker para Trackflow

**Nombre de la rama:** `feat/infra-40-docker-monorepo`

> Rama documentada: `feat/infra-40-docker-monorepo`  
> Propósito: explicar desde cero lo que quedó construido en el ticket y cómo se conectan sus piezas. El tracker se describe como un servicio Compose independiente, aunque sus cambios de aplicación se mantienen separados del alcance principal del ticket.

## Qué se hizo al final

Se preparó Trackflow para arrancar en el equipo local con varias piezas coordinadas: el sitio web, la oficina administrativa, la API y, por separado, el tracker. Es como un edificio con ventanillas distintas: cada una atiende una tarea, pero todas están conectadas. El sitio y la oficina administrativa pueden pedir información a la API pasando por una persona de recepción; así, el navegador no necesita saber dónde está la API por dentro. El tracker tiene su propio botón de encendido y no detiene ni inicia las otras dos pantallas.

Para lograrlo se usó Docker, que prepara una caja aislada con lo necesario para ejecutar un programa, y Docker Compose, que funciona como el encargado de abrir y conectar todas esas cajas. Cada caja ofrece una tarea concreta: mostrar el sitio, mostrar la oficina administrativa, enseñar el tracker o entregar información.

El resultado separa las responsabilidades:

- El sitio público y el backoffice muestran sus páginas y, cuando necesitan información, hacen la petición a través de un intermediario incluido en la misma dirección web.
- La API FastAPI es la ventanilla que recibe esas peticiones y entrega información; también comprueba la identidad cuando una función requiere iniciar sesión.
- El tracker conserva su propio proceso y proxy; no forma parte del arranque de las dos interfaces principales.

Al comprobarlo, las 31 pruebas de la oficina administrativa pasaron, el plano de arranque fue aceptado y las páginas respondieron correctamente por las ventanillas 3000, 3001 y 3002. Al tocar la puerta de los registros sin iniciar sesión, la API indicó que primero hacía falta identificarse: es como llegar a una oficina con llave sin mostrar el pase. Eso confirma que la protección está delante de esa información, pero no demuestra el acceso de una persona ya identificada.

## Cada pieza, archivo, servicio y puerto

### Conceptos básicos

- **Docker** prepara una caja aislada para ejecutar un programa, con sus herramientas básicas.
- **Imagen** es el molde de la caja; **contenedor** es la caja encendida. Como un molde de galleta y la galleta ya hecha.
- **Docker Compose** es el plano que dice qué cajas encender, a qué puerta conectarlas y cómo pueden hablar entre sí.
- **Puerto** es una puerta numerada por la que entra una petición. El 3001, por ejemplo, es la puerta de la oficina administrativa.
- **API** es una ventanilla que recibe preguntas de otros programas y les devuelve información.
- **Proxy** es una persona de recepción que toma la petición y la lleva a la oficina correcta.
- **Red Docker** es un pasillo privado que conecta las cajas. Allí, decir `api:8000` equivale a llamar a la oficina API por su nombre y número de ventanilla, sin memorizar su dirección física.
- **Carpeta compartida/volumen** es como una puerta entre el ordenador y una caja: permite que ambos vean ciertos archivos o que la caja conserve sus elementos de trabajo.

## Gráfico visual y cómo leerlo

Diagrama de texto: el rectángulo exterior representa el entorno Docker en esta configuración local. El navegador del equipo entra por las puertas publicadas; la API y el tracker se comunican por la red privada. VPS (servidor virtual privado) queda fuera: no se desplegó ni validó allí.

```text
                   EQUIPO / NAVEGADOR
        ┌───────────────────────────────────────┐
        │                                       │
        │  http://localhost:3000                │
        │       │                               │
        │       v                               │
        │  [uis: sitio público] ───────┐         │
        │                              │ /api/*  │
        │  http://localhost:3001       │         │
        │       │                      │         │
        │       v                      v         │
        │  [uis: backoffice] ─────> [API :8000] │
        │                              ^         │
        │  http://localhost:3002       │ /api/*  │
        │       │                      │         │
        │       v                      │         │
        │  [proxy tracker] ────────────┘         │
        │       │                                 │
        │       └──> [Next.js :3003, interno]    │
        │                                       │
        └──── Servicios conectados por Docker ──┘

          [VPS / servidor remoto: FUERA DEL ALCANCE]
```

Cómo leerlo desde cero: imagina que cada número es una puerta. Entras al sitio por 3000, a la oficina administrativa por 3001 y al tracker por 3002. En el tracker, la recepción de 3002 entrega las páginas a su servidor interno de 3003 y las preguntas de datos a la API, en 8000. VPS significa servidor virtual privado: es un ordenador alquilado en otro lugar, conectado por Internet. No instalamos ni comprobamos Trackflow en uno; esa parte quedó fuera del trabajo.

```mermaid
flowchart LR
  Navegador -->|3000| UIS[uis: sitio público]
  Navegador -->|3001| UIB[uis: backoffice]
  Navegador -->|3002| TP[proxy del tracker]
  TP -->|3003 interno| Next[Next.js tracker]
  UIS -->|/api/...| API[API FastAPI :8000]
  UIB -->|/api/...| API
  TP -->|/api/...| API
  API -->|red Docker trackflow_net| UIS
  API -->|red Docker trackflow_net| TP
```

Cómo leerlo: las flechas representan solicitudes. El navegador entra por los puertos publicados; los proxies reenvían `/api/...` hacia la API. El puerto 3003 solo sirve al proceso del tracker dentro de su contenedor y no se publica al host.

| Pieza                                                 | Qué hace en palabras sencillas                                                                                                                                                                         |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `docker-compose.yml`                                  | Es el plano: lista las cajas del sitio (`uis`), tracker y API, las puertas, sus pasillos y las carpetas compartidas. Toma algunos ajustes del archivo local `.env`; sus valores no se reproducen aquí. |
| `uis/Dockerfile`                                      | Prepara la caja del sitio y la oficina administrativa, con sus archivos y el programa de recepción.                                                                                                    |
| `uis/start.sh`                                        | Enciende la recepción del sitio y la oficina; no enciende el tracker.                                                                                                                                  |
| `uis/proxy-server.js`                                 | Entrega las páginas por 3000 y 3001. Si una página pide datos, hace de recepción y lleva la pregunta a la API.                                                                                         |
| `services/Dockerfile`                                 | Prepara la caja de la API y la deja atendiendo por la puerta 8000.                                                                                                                                     |
| `services/api/requirements.txt`                       | Lista las herramientas adicionales que necesita la API, como una lista de materiales.                                                                                                                  |
| `uis/tracker.Dockerfile`                              | Prepara una caja propia para el tracker.                                                                                                                                                               |
| `uis/talent-pipeline-tracker/tracker-start.sh`        | Enciende el sitio del tracker en su puerta interna 3003 y la recepción pública del tracker en 3002.                                                                                                    |
| `uis/talent-pipeline-tracker/tracker-proxy-server.js` | Recibe visitantes en 3002 y los conduce a las páginas del tracker o a la API, según lo que pidan.                                                                                                      |
| Archivos `.dockerignore`                              | Son listas de cosas que no hace falta meter en las cajas al prepararlas; así se envía menos equipaje.                                                                                                  |
| `uis/public/`                                         | Contiene las páginas y scripts que ve quien visita el sitio público.                                                                                                                                   |
| `uis/backoffice/`                                     | Contiene las pantallas de trabajo del equipo y las pruebas que revisan parte de su comportamiento.                                                                                                     |

### Puertos

- **3000**: sitio web público.
- **3001**: backoffice.
- **3002**: entrada publicada del tracker; es el proxy frontal de ese servicio.
- **3003**: servidor Next.js del tracker dentro del contenedor, no publicado directamente al host.
- **8000**: API FastAPI.

El proxy permite usar `/api/...` en el mismo origen que la página. El navegador habla con su propia puerta web; el servidor proxy, que está en la red Docker, se ocupa de contactar a `api:8000`. Esto evita depender de llamadas directas del navegador entre distintos orígenes.

## Decisiones y qué quedó fuera

- La caja del sitio y la oficina administrativa se limita a esas dos pantallas; su botón de encendido no compila ni arranca el tracker.
- El tracker continúa en el conjunto Compose, pero tiene Dockerfile, proceso de inicio y proxy separados. Así puede operar en 3002/3003 sin mezclar el arranque de las interfaces 3000/3001.
- La API es una caja separada, compartida por las pantallas llamándola por su nombre `api` en el pasillo privado.
- El puerto 3003 no se expone al host; solo el proxy de 3002 recibe tráfico externo destinado al tracker.
- Los cambios propios de páginas de login, perfil, guardas de autenticación y errores globales del tracker se mantienen aparte del alcance principal de infraestructura.
- El archivo `.env` aporta ajustes a Compose, pero sus contenidos y claves privadas quedan fuera de esta explicación y no se deben incluir en Git.
- Esta documentación refleja el estado verificado en la sesión. Si la rama cambia después, hay que volver a validar Compose y los servicios antes de afirmar que el resultado continúa funcionando.
- El despliegue en un VPS (servidor remoto) quedó fuera de alcance; la verificación descrita corresponde al entorno disponible durante el trabajo, no a una instalación en producción.

## Cómo se comprueba que está funcionando

En lenguaje cotidiano, que la preparación termine bien significa que Docker pudo dejar las cajas listas; que aparezcan activas significa que están encendidas; y que una página cargue y conteste «todo bien» confirma que esa puerta atendió esa visita. No prueba por sí solo todas las acciones posibles del sistema.

Comprobaciones ejecutadas:

1. `docker compose config --quiet`: Compose aceptó el plano y sus conexiones.
2. `docker compose up -d --build`: se construyeron imágenes y se arrancaron los servicios.
3. `docker compose ps`: API, interfaces principales y tracker aparecieron activos.
4. Abrir `/` en 3000, 3001 y 3002: cada puerta mostró que podía atender la visita.
5. Tocar `/api/records` desde 3002 sin iniciar sesión: el guardia pidió identificarse antes de dejar ver los registros; es una comprobación de protección, no de acceso con sesión válida.
6. `cd uis/backoffice && node --test tests/*.test.cjs`: 31 pruebas pasaron, ninguna falló.
7. `git diff --check`: no encontró errores de espacios o formato en el diff.

Ejemplos para repetir (desde la carpeta principal del proyecto):

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -I http://127.0.0.1:3000/
curl -I http://127.0.0.1:3001/
curl -I http://127.0.0.1:3002/
(cd uis/backoffice && node --test tests/*.test.cjs)
```

No se deben ejecutar comandos que impriman todos los ajustes del contenedor ni el contenido de `.env` durante estas comprobaciones.

## Qué se aprendió

- Una caja lista para ejecutar y el plano que dice cómo prepararla son cosas distintas.
- Las puertas que usan las visitas pueden ser distintas de las puertas que solo usan las piezas dentro del edificio.
- Llamar a una pieza por su nombre en el pasillo privado evita depender de una dirección que puede cambiar.
- La recepción deja que el navegador pida información sin conocer cómo está distribuida la trastienda.
- Al preparar una caja, solo se pueden tomar archivos del equipaje que se entregó para construirla.
- Si cada parte tiene su propio botón de encendido, se puede reiniciar una sin obligar a reiniciar las demás.
- Revisar el plano, encender las cajas, visitar las puertas y hacer pruebas son comprobaciones diferentes; juntas dan una imagen más fiable.
- Al guardar cambios con Git, hay que escoger con cuidado qué archivos guardar juntos; un mismo plano puede describir varias cajas.

## Posibles preguntas de entrevista

**¿Qué problema resuelve Docker Compose?**  
****Respuesta sencilla:**** es el plano que permite encender juntas varias cajas de trabajo y conectarlas por las puertas correctas.
**Respuesta profesional:** Docker Compose define varios servicios en un archivo YAML y permite construirlos, conectarlos a una red y arrancarlos como una aplicación. En este proyecto coordina `uis`, `api` y `tracker`, incluyendo sus puertos y volúmenes.

**¿Cuál es la diferencia entre una imagen y un contenedor?**  
**Respuesta sencilla:** la imagen es el molde preparado y el contenedor es la caja ya encendida a partir de ese molde.
**Respuesta profesional:** una imagen es una plantilla inmutable con el sistema y los archivos necesarios; un contenedor es una instancia de esa imagen en ejecución, con su propio proceso y configuración.

**¿Por qué la API se encuentra como `api:8000` dentro de Compose?**  
**Respuesta sencilla:** las cajas se encuentran por el nombre de la oficina dentro de su pasillo privado, así no hay que memorizar una dirección que podría cambiar.
**Respuesta profesional:** Compose proporciona DNS interno para los servicios de una misma red. Por eso los contenedores pueden resolver `api` por nombre y conectar al puerto 8000, sin fijar una IP que podría cambiar al recrear el contenedor.

**¿Qué hace un proxy de mismo origen?**  
**Respuesta sencilla:** la recepción recibe la pregunta junto con la visita a la página y la lleva a la oficina de datos. El navegador no necesita saber dónde está esa oficina por dentro.
**Respuesta profesional:** el servidor web recibe la ruta `/api/...` bajo el mismo origen de la interfaz y reenvía la solicitud a FastAPI. Así el navegador no se conecta directamente a la dirección interna de Docker y las llamadas no dependen de un origen API distinto.

**¿Por qué el tracker tiene su propio servicio?**  
**Respuesta sencilla:** el tracker tiene su propio programa y botón de encendido. Separarlo evita que iniciar el sitio u oficina tenga que iniciar también el tracker.
**Respuesta profesional:** el tracker usa Next.js y tiene un ciclo de construcción y arranque diferente. Mantenerlo como servicio independiente permite que `uis` sirva website y backoffice sin compilar ni administrar el proceso Next.js.

**¿Qué significa publicar 3002 pero no 3003?**  
**Respuesta sencilla:** las visitas de fuera llegan a recepción por 3002; la puerta 3003 queda dentro de la caja y solo la usa el tracker y su recepción.
**Respuesta profesional:** Compose publica el puerto 3002 del proxy en el host, mientras Next.js escucha en 3003 dentro del contenedor. El proxy reenvía el tráfico al servidor interno, así Next.js no queda directamente expuesto al host.

**¿Qué demuestra una respuesta 401?**  
**Respuesta sencilla:** es como tocar una puerta con llave sin enseñar el pase: el guardia te pide identificarte. No demuestra que ya hayas pasado con un pase válido.
**Respuesta profesional:** HTTP 401 indica que el recurso requiere autenticación y la solicitud no presentó credenciales válidas. En esta comprobación confirma que la petición llegó a una ruta protegida; no valida un flujo de inicio de sesión exitoso.

**¿Cómo validaste el cambio?**  
**Respuesta sencilla:** comprobé que el plano se entendía, que las cajas se encendían, que las puertas principales respondían y que pasaban las pruebas de la oficina administrativa. Cada paso revisa una parte distinta.
**Respuesta profesional:** validé la sintaxis efectiva con `docker compose config --quiet`, reconstruí y arranqué los servicios, revisé su estado con `docker compose ps`, hice solicitudes HTTP a los puertos publicados y ejecuté la suite Node del backoffice: 31 pruebas aprobadas. Cada comprobación cubre una capa distinta.

**¿Cómo separarías en Git el cambio principal del tracker?**  
**Respuesta sencilla:** escogería explícitamente qué archivos guardar juntos y revisaría esa selección antes de confirmar el cambio. Si un mismo plano describe sitio y tracker, aclararía que el plano compartido también entra, o lo separaría antes de prometer que cada cambio queda totalmente aislado.
**Respuesta profesional:** prepararía el área de staging con rutas explícitas mediante `git add` y revisaría el contenido con `git diff --cached` antes de confirmar. Como `docker-compose.yml` define también `tracker`, ese archivo introduce una dependencia compartida; para aislarlo por completo, separaría la configuración Compose o documentaría que la definición del servicio tracker forma parte del cambio de infraestructura.

## Resumen / ideas clave

- Compose arranca tres responsabilidades: `uis`, `api` y `tracker`.
- Sitio: 3000; backoffice: 3001; entrada del tracker: 3002; Next.js interno del tracker: 3003; API: 8000.
- Las interfaces usan proxies para llegar a FastAPI mediante la red Docker.
- El tracker tiene su propia imagen, script de inicio y proxy; no se integra al arranque principal de las interfaces.
- Estado comprobado en la sesión: configuración aceptada, servicios activos, frontends con HTTP 200 y 31 pruebas del backoffice aprobadas.
- 401 en una ruta protegida sin credenciales es una respuesta de autenticación esperable, no una prueba de sesión válida.
- Revisar el staging antes de confirmar; no incluir `.env` ni secretos en documentación o commits.
