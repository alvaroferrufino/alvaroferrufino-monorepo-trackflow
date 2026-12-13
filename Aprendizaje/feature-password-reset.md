# Recuperación y cambio de contraseña (AUTH-03)

**Nombre exacto de la rama:** `feature/password-reset`

## Resultado final concreto

El commit `e63968f` implementa el flujo AUTH-03 de recuperación y cambio de contraseña. El cambio abarca código del backend de autenticación, rutas, persistencia de solicitudes, pruebas y páginas del tracker para pedir recuperación, restablecer y cambiar la contraseña.

Una recuperación permite a una persona que no puede entrar iniciar un proceso de verificación y luego establecer una contraseña nueva. Un cambio de contraseña es una acción de una persona que ya está dentro de su cuenta. Son recorridos relacionados, pero no iguales: el primero necesita una forma de acreditar el control de la cuenta sin la contraseña actual; el segundo ocurre en el contexto de una sesión.

## Términos desde cero

- **Restablecer contraseña:** crear una contraseña nueva tras una verificación de recuperación.
- **Cambiar contraseña:** sustituir la contraseña desde una cuenta ya autenticada.
- **Token de recuperación:** credencial temporal asociada al proceso de restablecimiento; no es la contraseña nueva.
- **Persistencia:** conservar información para que siga disponible después de terminar una operación o reiniciar el proceso.
- **Expiración:** momento después del cual una credencial temporal deja de ser válida.
- **Consumo de un token:** marcarlo como usado para que no se pueda reutilizar; el detalle concreto debe confirmarse en código.
- **Hash:** representación irreversible usada para comprobar una contraseña sin guardar el texto original.
- **Endpoint:** dirección de API que recibe una operación, como iniciar un proceso o confirmar un cambio.
- **Interfaz de usuario:** páginas y controles que la persona utiliza en el navegador.
- **Prueba automatizada:** programa que repite un escenario para revisar el resultado esperado; existe solo como evidencia de ejecución si se corre y se conserva la salida.

## Piezas confirmadas por el commit

En backend, `services/api/password_reset_database.py` contiene la capa de almacenamiento del flujo. `services/api/password_reset_service.py` reúne la lógica de recuperación y cambio. `services/api/auth_models.py` se amplía con modelos necesarios para representar datos de autenticación.

`services/api/routes/auth.py` incorpora las operaciones HTTP relacionadas con autenticación. El nombre del archivo no significa que toda operación de autenticación esté descrita en esta nota.

En el cliente, `uis/talent-pipeline-tracker/app/forgot-password/page.tsx` corresponde a la entrada de recuperación. `app/reset-password/page.tsx` ofrece la pantalla de restablecimiento y `app/account/change-password/page.tsx` la de cambio dentro de la cuenta. `app/account/profile/page.tsx` también se ajusta; `app/login/page.tsx` integra el acceso al recorrido.

El commit añade `services/api/tests/test_password_reset_database.py` y `test_password_reset_endpoints.py`. Esos archivos muestran que se escribieron pruebas para persistencia y endpoints; no certifican que se hayan ejecutado.

Se modifican ejemplos de configuración (`services/api/.env.local.example` y `uis/talent-pipeline-tracker/.env.example`). Son plantillas, no deben copiarse aquí con valores privados; no se abre ni reproduce ningún archivo secreto.

**Servicio y puerto:** el flujo usa la API y el tracker ya existentes; el commit no crea una pieza de red separada identificada aquí. No se afirma un puerto específico ni un despliegue.

## Diagrama ASCII y cómo leerlo

```text
Persona sin acceso                     Persona con sesión
    |                                      |
    v                                      v
[forgot-password]                    [change-password]
    |                                      |
    +----------> [API de autenticación] <--+
                 |
                 v
         [password_reset_service]
                 |
                 v
         [registro de recuperación]
                 |
       verificación aceptada y vigente
                 |
                 v
           [nueva contraseña]
```

Lectura paso a paso: quien no puede entrar inicia el recorrido en la página de recuperación; quien ya tiene sesión usa la pantalla de cambio. Ambas páginas envían la operación al backend. El servicio aplica reglas y usa la capa de datos para manejar información del proceso. Solo tras la verificación que espera el flujo se debe permitir guardar una contraseña nueva.

Este dibujo es conceptual. No especifica si la verificación se entrega por correo, qué contiene un enlace, cuánto dura un token ni dónde se almacena: esos detalles requieren comprobar la implementación y no se inventan a partir del nombre de la función.

## Decisiones y límites

- Se separa lógica de servicio y persistencia para que el flujo de negocio no dependa directamente de cada operación de almacenamiento.
- Se incluyen recorridos de interfaz distintos para solicitar recuperación, confirmar el restablecimiento y cambiar desde la cuenta.
- Las rutas HTTP viven en el router de autenticación del backend.
- Se añadieron pruebas de base de datos y endpoints; la presencia de pruebas no es resultado de ejecución.
- Los ejemplos de entorno son plantillas; no se documenta contenido ni valor secreto alguno.
- No se afirma el uso de un proveedor de correo ni que se haya enviado un mensaje real.
- No se afirma mecanismo exacto de generación, almacenamiento, caducidad o consumo de token sin revisión específica del código.
- No se afirma una política de contraseñas concreta que no se haya contrastado.
- No se afirma que el flujo se desplegara o que una cuenta real cambiara su contraseña.
- No se afirma puerto nuevo: el cambio extiende servicios existentes.

## Evidencia y límites de verificación

El historial identifica el commit `e63968f` con el mensaje de implementación de password reset and change (AUTH-03). El diff registra 13 archivos: servicio, persistencia, rutas, modelos, pruebas y páginas del frontend citadas arriba. Esta es evidencia de que el código y las pruebas se añadieron al repositorio.

En esta documentación no se ejecutó el backend ni la suite. No se afirma que los tests hayan pasado ni que el sistema funcione hoy. Tampoco se presenta una prueba de correo, uso de token o actualización de una cuenta real. Para verificarlo de nuevo habría que seguir las instrucciones del proyecto y ejecutar pruebas aisladas de la API en un entorno controlado, observando solo estados/resultados y sin imprimir configuración.

## Nota operativa: login local en Docker Compose

**Verificado el 2026-12-06 en este workspace; válido solo para el entorno local/de desarrollo.** El login del backoffice (`http://localhost:3001/login.html`) y del Tracker (`http://localhost:3002/login`) usa el backend existente, no una credencial específica por frontend. Inicia los servicios con `docker compose up --build -d api uis tracker`. El `api` escucha internamente en 8000; los proxies reciben `POST /api/auth/login` en 3001 y 3002 y reenvían a `/auth/login`.

La imagen API debe arrancar Uvicorn sin `--reload` para este modo de producción. Compose comparte `services/api/data/` como directorio persistente TinyDB, mediante `TRACKFLOW_AUTH_DB`, `TRACKFLOW_PASSWORD_RESET_DB` y `TRACKFLOW_SUPPLIERS_DB`; así se usa el mismo conjunto local de usuarios que el workspace. En la verificación, `POST /api/auth/login` por 3001 y 3002 devolvió `401 Incorrect email or password` al enviar una contraseña deliberadamente inválida para `alvaroferrufino@msn.com`; esto confirma el enrutamiento, **no** una contraseña válida. No se verificó ni se publica aquí una contraseña de esa cuenta.

Para entrar, usa una cuenta/contraseña de prueba que conozcas o registra una cuenta local nueva con `POST /api/users` (el endpoint asigna el rol `user`) usando una contraseña propia que no reutilices. Luego envía el mismo email y contraseña a `POST /api/auth/login`; conserva el token únicamente en el navegador/cliente local y no lo pegues en documentos ni logs. No cambies a ciegas el password de `alvaroferrufino@msn.com`: es una cuenta nominativa y aquí no se pudo autenticar ni verificar titularidad. Nunca documentar contraseñas, tokens ni valores de `.env` en `Aprendizaje/`.

## Aprendizajes prácticos

- La recuperación no debe convertirse en un atajo que permita cambiar la contraseña sin verificar el control de la cuenta.
- Una credencial temporal debe tener límites de validez y uso; la política exacta se documenta solo tras verificar el código.
- El cambio autenticado y la recuperación de una cuenta requieren controles y experiencias distintos.
- El servicio de dominio y la capa de almacenamiento tienen responsabilidades diferentes.
- La interfaz guía el proceso, pero el backend es quien debe autorizar la modificación.
- Los errores deben ser útiles sin revelar información sobre cuentas de otras personas.
- Las pruebas pueden cubrir de forma separada almacenamiento y endpoints; aun así es necesaria una ejecución registrada.
- Los archivos de ejemplo ayudan a preparar un entorno, pero nunca justifican compartir valores secretos.
- Al revisar seguridad conviene pensar en reutilización, expiración, intentos repetidos y exposición de información, no solo en que la página cargue.

## Preguntas de entrevista

**¿Qué diferencia hay entre recuperar y cambiar una contraseña?**

**Respuesta sencilla**
Recuperar es para quien no puede entrar y debe demostrar que controla la cuenta; cambiar es para quien ya está dentro.

**Respuesta profesional**
El restablecimiento inicia una verificación alternativa a la contraseña vigente y luego permite establecer una nueva. El cambio autenticado ocurre bajo una sesión y puede validar el contexto de la cuenta. Ambos deben terminar autorizados en el servidor.

**¿Por qué no basta con una página de recuperación?**

**Respuesta sencilla**
La página es el formulario; el servidor debe comprobar que la solicitud es legítima antes de guardar la contraseña.

**Respuesta profesional**
El frontend es controlable por el usuario. La validación de identidad, vigencia del mecanismo y actualización de credenciales deben ocurrir en backend, con controles contra abuso y filtración de datos.

**¿Qué evidencia aporta `test_password_reset_endpoints.py`?**

**Respuesta sencilla**
Que se escribieron pruebas para esos endpoints; para decir que pasaron necesito ver una ejecución.

**Respuesta profesional**
El diff acredita que se añadieron casos automatizados de endpoints. La cobertura efectiva y el resultado requieren ejecutar la suite en el entorno apropiado y conservar la salida.

**¿Por qué evitar revelar si una cuenta existe?**

**Respuesta sencilla**
Para que alguien no pueda usar el formulario como una lista de cuentas válidas.

**Respuesta profesional**
Las respuestas y tiempos del flujo deben limitar la enumeración de usuarios. El comportamiento exacto debe revisarse en la implementación y validarse con pruebas de seguridad; no se presume aquí un resultado que no se haya medido.

## Recorrido de revisión recomendado

Una revisión completa debería seguir el trayecto desde la primera solicitud hasta el resultado, sin usar cuentas de personas reales:

1. Leer el formulario de recuperación y comprobar qué información pide.
2. Seguir la solicitud al router de autenticación y después al servicio.
3. Identificar qué registro temporal se crea y qué reglas de validez aplica el código.
4. Revisar cómo se rechaza una solicitud incompleta, caducada o ya utilizada, si esos estados existen en el diseño implementado.
5. Confirmar que el cambio de contraseña se guarda mediante la capa de autenticación esperada.
6. Revisar el recorrido diferente de cambio de contraseña desde una cuenta autenticada.
7. Ejecutar pruebas de base de datos y endpoint con el entorno aislado documentado.
8. Registrar únicamente el resultado y códigos de estado necesarios; nunca copiar tokens ni secretos en la salida compartida.

La lista es una guía para una verificación posterior, no una afirmación de que cada condición se ejecutó. Los tests presentes en el commit permiten empezar esa revisión, pero se necesita leer sus escenarios y correrlos para conocer cobertura y resultado.

En producción, el proceso también debe considerar límites de intentos, tiempos de respuesta y mensajes que no confirmen si un correo está registrado. Esas son recomendaciones de diseño seguro; no se presentan como características verificadas del commit sin confirmar su implementación.

Por último, las pantallas y el servicio deben evolucionar juntos: si cambia el contrato del backend, el formulario necesita seguir enviando los datos esperados y presentar errores comprensibles. Una prueba de endpoint no sustituye una comprobación de interfaz, y una página que se renderiza no prueba que la persistencia sea correcta.

La entrega de un mensaje y la emisión del token son etapas diferentes. Aunque un sistema tenga una pantalla para pedir recuperación, eso no demuestra que un proveedor de correo esté conectado ni que un mensaje haya llegado a destino. Para afirmar ese comportamiento hace falta evidencia separada del canal de notificación y de su configuración, que no se incluye en esta nota.

Conviene documentar por separado los límites que se midan, como intentos o duración, para que el equipo pueda revisarlos sin asumir que una recomendación general ya está implementada.
