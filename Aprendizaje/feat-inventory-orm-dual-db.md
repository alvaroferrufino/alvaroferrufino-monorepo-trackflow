# Inventario respaldado por SQLModel

**Nombre exacto de la rama:** `feat/inventory-orm-dual-db`

## Resultado final concreto

El commit `7ed4c0f` añadió una API de inventario al backend FastAPI. FastAPI es la herramienta que recibe solicitudes web y las dirige a funciones del programa. La API permite consultar productos, registrar productos, y registrar entradas y salidas de existencias. También devuelve movimientos y calcula las existencias actuales a partir de entradas y salidas.

SQLModel representa en Python las fichas que se guardan en la base. Es un ORM: una herramienta que traduce entre objetos del programa y tablas, como una persona que convierte una ficha de almacén en una fila de un libro contable. Pydantic valida los datos recibidos antes de usarlos: funciona como un formulario que no deja pasar campos incompletos o valores fuera de las reglas.

El nombre de rama contiene `dual-db`, pero no lo trato como prueba de dos motores operativos. El cambio ajustó configuración y base de datos además de crear modelos, servicio, rutas y pruebas; sin ejecutar ni inspeccionar una matriz de pruebas no aseguro que ambos motores se probaran correctamente.

## Conceptos desde cero

- **Endpoint o ruta:** una dirección de la API con una operación concreta; es una ventanilla identificada por un letrero.
- **HTTP:** reglas comunes para pedir y entregar información por la red.
- **SKU:** código que identifica un producto del inventario; se parece a la referencia impresa en una etiqueta.
- **Movimiento:** registro de una entrada o salida; el saldo se deriva de sumar entradas y restar salidas.
- **Sesión de base de datos:** una conversación temporal entre el programa y el almacenamiento, usada para consultar o guardar cambios.
- **Clave primaria:** identificador único de una fila; equivale al número de expediente.
- **Clave foránea:** campo que enlaza una fila con otra; por ejemplo, un movimiento apunta al SKU al que afecta.
- **Validación:** comprobación de que la solicitud cumple las reglas antes de modificar datos.
- **Dependencia de autenticación:** verificación de identidad que FastAPI ejecuta antes de permitir ciertas operaciones.

## Piezas reales y responsabilidades

- `services/api/inventory_models.py`: define `SKU`, `StockEntry` y `StockExit`. SKU incluye nombre, código, cliente, categoría y almacén; entradas y salidas mantienen cantidad, fecha, almacén y usuario.
- `services/api/inventory_schemas.py`: define qué campos se aceptan y devuelven. Restringe almacenes a `LA`/`ZGZ`, categorías a valores definidos, y exige cantidad positiva.
- `services/api/inventory_service.py`: contiene operaciones de consulta y lógica para crear productos y movimientos, y calcular existencias.
- `services/api/routes/inventory.py`: conecta direcciones HTTP con la lógica y aplica autenticación en las operaciones de escritura.
- `services/api/database.py` y `config.py`: forman parte de la configuración/conexión existente que el commit modificó; no se documentan aquí valores de configuración.
- `services/api/seed_inventory.py`: prepara datos de inventario de ejemplo; su presencia no demuestra que se haya ejecutado.
- `services/api/tests/test_inventory_api.py`: contiene pruebas de la API; su existencia no equivale a una ejecución aprobada.
- `services/api/main.py`: registra la funcionalidad dentro de la aplicación FastAPI.
- `pyproject.toml` y `uv.lock`: reflejan dependencias/configuración del proyecto modificadas para el cambio.

**Puerto:** esta rama no añade un servicio independiente ni un puerto propio según el diff. La API forma parte del backend existente. No atribuyo aquí un número de puerto; depende de cómo se arranque el servicio en el entorno.

## Diagrama ASCII y lectura paso a paso

```text
Pantalla / programa cliente
        | solicitud HTTP con datos
        v
┌───────────────────────────────┐
│ FastAPI: ruta de inventario   │
│ valida entrada y autenticación│
└───────────────┬───────────────┘
                | llama a
                v
┌───────────────────────────────┐
│ inventory_service.py          │
│ reglas y cálculo de existencias│
└───────────────┬───────────────┘
                | sesión / SQLModel
                v
┌───────────────────────────────┐
│ SKU + entradas + salidas      │
│ almacenamiento configurado    │
└───────────────────────────────┘
```

Cómo leerlo, desde arriba: el cliente envía una solicitud a una ruta. FastAPI valida el formulario y, en operaciones protegidas, exige el usuario actual. La ruta delega el trabajo a `inventory_service.py`; esa separación evita mezclar recepción web con reglas de inventario. El servicio usa una sesión SQLModel para acceder a productos y movimientos. El dibujo muestra responsabilidades del código, no un servidor desplegado ni una base concreta.

## Operaciones y reglas visibles en el código

Las rutas se agrupan bajo el prefijo `/inventory`. El código consultado define una lista de productos, la creación y consulta individual de SKU, la entrada de mercancía, la salida y la lista de movimientos. Se evita presentar esta enumeración como un contrato exhaustivo externo; el contrato vigente es el código y sus esquemas.

La respuesta del producto incluye `current_stock`, calculado por el servicio a partir de movimientos asociados al SKU y almacén. Las entradas y salidas requieren cantidad mayor que cero. Una salida de tipo despacho requiere número de seguimiento; una salida por pérdida no admite ese número. Si se pide una salida superior a lo disponible, la ruta devuelve un error de solicitud en vez de registrar una salida aceptada.

La creación de SKU y el registro de movimientos dependen de `get_current_user`; las lecturas de productos y movimientos aparecen sin esa dependencia directa en las funciones examinadas. Esto describe el código actual, no una política completa para todos los datos del sistema.

## Decisiones y exclusiones

- Se separaron modelos de persistencia, esquemas de entrada/salida, lógica de negocio y rutas HTTP.
- Las cantidades positivas y valores limitados se expresan en los esquemas, cerca del límite de entrada.
- Las salidas no se aceptan si el stock disponible es insuficiente.
- El usuario autenticado queda asociado a movimientos de entrada y salida.
- No se afirma cuáles son los dos motores sugeridos por el nombre de rama ni compatibilidad total sin evidencia de ejecución de ambos.
- No se afirma migración de datos, despliegue, puerto nuevo ni ejecución exitosa de pruebas.
- El seeder está en el repositorio; ejecutarlo y cambiar una base son acciones distintas, no confirmadas en esta nota.
- No se exponen variables de entorno, credenciales, ni valores de configuración privados.

## Comprobaciones y límites de evidencia

Evidencia comprobada para redactar: historial Git que atribuye `7ed4c0f` a la rama y el diff lista los modelos, esquemas, servicio, rutas y pruebas. También se revisó el código no secreto de esos módulos para describir las reglas anteriores.

No se ejecutó una suite de pruebas durante esta documentación. Por tanto, la existencia de `test_inventory_api.py` no permite decir que pasó. El commit demuestra que los archivos se guardaron en el historial, no que la aplicación se haya desplegado o que una base de datos particular funcione hoy.

Para una verificación nueva y segura, primero se leerían instrucciones de `services/api/README.md` y `TESTING.md`, se seleccionaría el entorno de pruebas documentado y se ejecutarían solo las pruebas de inventario. Después se revisarían errores y se comprobarían las variantes de almacenamiento de manera explícita. No se deben imprimir configuraciones ni abrir archivos de entorno para hacer esta validación.

## Aprendizajes prácticos

- Un ORM ordena la traducción a tablas, pero no decide por sí mismo las reglas del negocio.
- Los esquemas permiten rechazar solicitudes incorrectas antes de tocar almacenamiento.
- Guardar movimientos y calcular el saldo desde ellos conserva una explicación de cómo se llegó a una cifra.
- Una ruta HTTP debe coordinar entrada y respuesta; el servicio debe concentrar las reglas que podrían reutilizarse.
- La autenticación de escritura y la validación de cantidades son controles distintos: hacen falta ambos.
- Un archivo de pruebas aporta evidencia potencial; solo una ejecución con salida registrada acredita el resultado de esa ejecución.
- El nombre de la rama es una pista para investigar, no un sustituto del código ni de una matriz de pruebas.

## Preguntas de entrevista

**¿Qué función cumple SQLModel en esta API?**

**Respuesta sencilla**
Es el traductor entre las fichas de productos y movimientos que maneja el programa y las filas que guarda la base de datos.

**Respuesta profesional**
SQLModel define entidades tipadas y permite consultarlas mediante sesiones. En esta implementación `SKU`, `StockEntry` y `StockExit` representan producto y movimientos; los esquemas de Pydantic validan los contratos HTTP por separado.

**¿Cómo se obtiene el stock actual?**

**Respuesta sencilla**
Se cuentan las entradas y se descuentan las salidas para el producto y almacén.

**Respuesta profesional**
`get_sku_stock` agrega cantidades de `StockEntry` y `StockExit` asociadas al SKU y al almacén, y deriva el saldo. Así se conserva la historia de movimientos en lugar de guardar únicamente una cifra opaca.

**¿Por qué no basta con que exista `test_inventory_api.py`?**

**Respuesta sencilla**
Tener el cuaderno de ejercicios no significa que alguien lo haya hecho y aprobado.

**Respuesta profesional**
El archivo prueba que se definieron casos automatizados. Para afirmar que pasaron necesito una ejecución reproducible y su salida, además del entorno y los motores probados.

**¿Qué significa `dual-db` en el nombre de la rama?**

**Respuesta sencilla**
Es una pista de que se pensó en dos bases, pero no demuestra cuáles son ni que ambas funcionen.

**Respuesta profesional**
El nombre de rama no es evidencia técnica suficiente. El commit toca configuración y la capa de datos, pero para declarar soporte dual verificaría el adaptador/configuración y ejecutaría las mismas pruebas con cada motor.

## Guía de revisión práctica

Al revisar esta funcionalidad, recorrería las capas en orden, como seguir una caja desde la recepción hasta el almacén:

1. Leer el esquema de entrada para conocer qué campos acepta la API.
2. Revisar que las rutas conviertan entradas inválidas o SKU ausentes en respuestas de error comprensibles.
3. Seguir la llamada hasta `inventory_service.py` para identificar dónde se calcula el stock.
4. Comprobar que entradas y salidas queden asociadas al SKU y almacén correctos.
5. Revisar que una salida no deje el stock negativo.
6. Confirmar en pruebas si se cubren las reglas positivas y los casos de error.
7. Ejecutar las pruebas con la guía documentada y anotar el resultado observado, sin asumirlo de antemano.

La inspección de código realizada aquí respalda los pasos 1 a 5 como explicación de la implementación; no se completaron los pasos 6 y 7 como ejecución en esta tarea. Ese límite evita convertir una lectura estática en una afirmación de calidad ya demostrada.

Una prueba útil debe poder repetirse y explicar el comportamiento que protege. Por ejemplo, una cantidad cero debería rechazarse por la validación, mientras una salida superior al stock debería rechazarse por la regla de negocio. Son expectativas derivadas del código revisado, no resultados de una nueva ejecución.
