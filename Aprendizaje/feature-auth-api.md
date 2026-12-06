# Autenticación y protección de rutas en la API (AUTH-01)

**Nombre exacto de la rama:** `feature/auth-api`

## Resultado final concreto

El commit `9f719ef` incorpora autenticación basada en JWT y protección de rutas al backend FastAPI. Autenticación responde a «¿quién presenta la solicitud?»; autorización responde a «¿puede esa persona hacer esta operación?». La API recibe una credencial, comprueba su validez y usa la identidad obtenida para permitir o rechazar funciones protegidas.

JWT significa JSON Web Token. Es un formato compacto para transportar afirmaciones firmadas, como una identidad y datos de expiración. Puede compararse con un pase que lleva una firma verificable: la firma ayuda a detectar alteraciones, pero el pase no debe confundirse con cifrado ni con una contraseña. La API debe validar el token en el servidor.

El commit es parte de AUTH-01. Después hubo el commit `a990740` de auditoría y ajustes, y la documentación debe distinguir el alcance inicial del estado posterior si se habla de toda la rama o del repositorio actual.

## Piezas de código confirmadas

- `services/api/auth.py`: lógica común de autenticación y dependencia `get_current_user`, usada por rutas para obtener al usuario autenticado.
- `services/api/auth_models.py`: modelos de los datos relacionados con autenticación.
- `services/api/auth_database.py`: acceso/almacenamiento relacionado con usuarios de autenticación.
- `services/api/auth_service.py`: operaciones de servicio que separan parte de la lógica de negocio del manejador HTTP.
- `services/api/routes/auth.py`: rutas de autenticación conectadas a FastAPI.
- `services/api/routes/profiles.py`: operaciones de perfil asociadas a la identidad.
- `services/api/routes/users.py`: operaciones de usuarios; el commit también las incluye entre las rutas modificadas.
- `services/api/routes/suppliers.py`: se ajustó dentro de la integración de autenticación.
- `services/api/main.py`: integra las rutas en la aplicación.
- `services/api/tests/test_auth.py`: contiene casos de prueba de autenticación; el archivo por sí solo no certifica una ejecución.
- `services/api/README.md`, `requirements.txt`, `pyproject.toml` y `uv.lock`: documentación o dependencias tocadas por el cambio.

El historial muestra 16 archivos en el commit, con cambios adicionales a pruebas de incidentes y proveedores. No atribuyo cada cambio lateral a una funcionalidad que no esté descrita por el código.

**Servicio y puerto:** se trata de la API FastAPI existente; el commit no crea un servidor separado. Un puerto es la puerta numerada de red por la que escucha un servicio. No fijo un número aquí porque no es necesario para explicar este cambio y no se verificó una ejecución actual.

## Conceptos desde cero

- **Token:** una cadena que representa una credencial que el cliente presenta a la API.
- **Firma:** comprobación criptográfica de que el contenido no se alteró y fue firmado con una clave autorizada.
- **Claim:** dato incluido en el token, por ejemplo una identidad o fecha límite.
- **Dependencia FastAPI:** función que FastAPI ejecuta antes o durante una ruta para proporcionar algo, como el usuario actual.
- **Ruta protegida:** operación que exige identidad válida antes de ejecutarse.
- **Hash de contraseña:** representación de una contraseña calculada de forma que no conviene guardar la contraseña original. No equivale a cifrarla para recuperarla.
- **401:** respuesta HTTP que indica que falta autenticación válida.
- **403:** respuesta HTTP que indica que la identidad no tiene permiso para una acción; son situaciones distintas.
- **Secreto de firma:** valor privado usado para firmar/verificar credenciales; nunca se reproduce en esta nota.

## Diagrama ASCII y lectura paso a paso

```text
Cliente
      | solicitud a ruta protegida + token
      v
┌────────────────────────────┐
│ FastAPI / ruta             │
│ Depends(get_current_user)  │
└─────────────┬──────────────┘
                                          | entrega token
                                          v
┌────────────────────────────┐
│ auth.py valida credencial  │
│ firma / vigencia / datos   │
└─────────────┬──────────────┘
                                          | identidad válida
                                          v
┌────────────────────────────┐
│ servicio y operación       │
│ perfil / usuarios / recurso│
└─────────────┬──────────────┘
                                          v
                              Respuesta API

Sin credencial válida ──────> rechazo de autenticación
```

Cómo leerlo: la solicitud llega a una ruta; antes de ejecutar la operación protegida, FastAPI resuelve la dependencia de identidad. La función de autenticación comprueba el pase y, si es válido, entrega información de usuario a la ruta. Si no lo es, la petición se detiene. La ruta puede además aplicar permisos de negocio; validar un token no implica que cualquier usuario pueda hacer cualquier cosa.

## Decisiones y qué quedó fuera

- La lógica común de usuario actual se centraliza para que varias rutas puedan exigir autenticación sin repetir toda la comprobación.
- La API es responsable de autorizar datos, aunque una interfaz esconda pantallas.
- Se evita documentar claves, tokens reales, contraseñas o valores de entorno.
- Una firma válida no significa que la información del token esté cifrada; no se debe poner información sensible allí suponiendo que nadie podrá leerla.
- La existencia de rutas y modelos no demuestra que cada política de permisos sea exhaustiva.
- El commit inicial y el posterior ajuste de auditoría son eventos diferentes del historial; no se atribuyen aquí cambios de la auditoría como si estuvieran en el commit inicial.
- No se documenta un puerto, despliegue ni una sesión real aceptada en esta nota.
- No se comunica un resultado de pruebas sin salida de ejecución verificable.

## Evidencia y comprobación

La evidencia revisada es el historial Git: `9f719ef` tiene el mensaje de implementación AUTH-01 y su diff lista los módulos de autenticación, rutas y `test_auth.py`. También se consultó la existencia de un commit posterior `a990740` con ajustes de auditoría y documentación/pruebas.

Esto permite describir el cambio registrado. No demuestra por sí solo que las pruebas se hayan ejecutado, que una solicitud de hoy pase o que el sistema esté desplegado. Aunque el repositorio incluye pruebas, aquí no se ejecutaron. Para comprobarlo en otra sesión se deben seguir las instrucciones del proyecto, ejecutar las pruebas de auth y registrar la salida, sin imprimir configuraciones secretas.

## Aprendizajes prácticos

- El cliente puede presentar el pase, pero la API debe verificarlo: no se debe confiar en la afirmación del navegador.
- Autenticación y autorización se complementan, pero no son sinónimos.
- Un JWT firmado no es necesariamente secreto; firma e información cifrada resuelven problemas distintos.
- Las dependencias compartidas de FastAPI hacen visible qué rutas exigen identidad.
- El vencimiento limita el tiempo de uso de una credencial, pero los detalles deben validarse contra la implementación vigente.
- Guardar hashes en vez de contraseñas en texto claro reduce exposición si los datos se filtran; aun así, hay que proteger claves y almacenamiento.
- Las respuestas de error también forman parte del contrato de seguridad y experiencia de una API.
- El historial muestra intención y archivos; las pruebas ejecutadas aportan evidencia distinta.

## Preguntas de entrevista

**¿Qué es un JWT y qué aporta?**

**Respuesta sencilla**
Es un pase digital firmado que la API puede revisar para saber quién hace la solicitud.

**Respuesta profesional**
Es un formato de token que transporta claims protegidos por una firma. El servidor valida firma y condiciones relevantes antes de aceptar la identidad. La firma aporta integridad, no confidencialidad.

**¿Cuál es la diferencia entre autenticación y autorización?**

**Respuesta sencilla**
Autenticación comprueba quién eres; autorización decide qué puedes hacer.

**Respuesta profesional**
La autenticación establece una identidad válida; la autorización evalúa permisos sobre una acción o recurso. Una ruta puede requerir ambas comprobaciones.

**¿Por qué proteger la ruta en el servidor si ya hay una pantalla de acceso?**

**Respuesta sencilla**
Porque alguien puede saltarse la pantalla y llamar a la API directamente; el guardia debe estar en la puerta de los datos.

**Respuesta profesional**
La interfaz controla navegación y presentación, no es una frontera de seguridad confiable. La API valida credenciales y autorización en cada operación protegida.

**¿Qué demuestra el commit `9f719ef`?**

**Respuesta sencilla**
Demuestra que el cambio quedó guardado en Git, no que se haya probado o desplegado.

**Respuesta profesional**
El commit y su diff respaldan que se añadieron módulos, rutas y pruebas para AUTH-01. No son sustituto de una ejecución registrada ni de una verificación de producción.

## Recorrido de revisión y cuidado de seguridad

Una revisión de autenticación puede avanzar desde la puerta HTTP hasta la decisión de acceso:

1. Localizar la ruta y comprobar si declara una dependencia de usuario actual.
2. Seguir esa dependencia hasta la función que valida la credencial.
3. Comprobar qué ocurre cuando falta el token, está mal formado o no es válido.
4. Revisar que los datos del usuario provengan de una identidad verificada y no de un campo enviado libremente por el cliente.
5. Separar la autenticación inicial de los permisos concretos sobre cada acción.
6. Verificar en pruebas tanto respuestas aceptadas como rechazos esperados.
7. Evitar imprimir el token o el secreto de firma al depurar; basta registrar el tipo de fallo y un identificador no sensible.

Los archivos confirmados por el commit permiten localizar esta cadena (`routes`, `auth.py`, servicio y pruebas). En esta tarea no se recorrió con una ejecución actual, así que los pasos son una guía de revisión y no el resultado de un test.

El secreto que firma tokens debe protegerse como una llave de oficina: si se filtra, alguien podría intentar fabricar credenciales válidas. La nota y los comandos de verificación no deben mostrar su valor. Rotar una clave también puede invalidar tokens existentes, por lo que es una operación de mantenimiento que debe planificarse, no improvisarse durante una prueba.

Cuando se añada una ruta nueva, conviene decidir explícitamente si es pública o protegida. Dejar esa decisión implícita suele crear errores: o se bloquea una operación pública o se deja accesible información que debía requerir identidad.

También conviene limitar los datos que se incluyen dentro de un token. En muchos formatos firmados el contenido puede leerse aunque no pueda alterarse sin invalidar la firma. Por eso una firma demuestra integridad, mientras que cifrar busca confidencialidad; no son protecciones intercambiables.
