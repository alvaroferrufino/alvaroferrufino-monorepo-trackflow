# Flujos de autenticación en el cliente (AUTH-02)

**Nombre exacto de la rama:** `feature/auth-frontend`

## Resultado final concreto

El commit `dc9ecaf` implementa flujos de autenticación en el frontend del tracker y vistas protegidas. La interfaz incluye páginas de acceso y registro, utilidades de autenticación, protección de vistas y una pantalla de perfil. También enlaza el acceso con áreas del tracker, como el listado y detalle de candidatos.

Frontend significa la parte visible e interactiva que se ejecuta en el navegador. Una vista protegida es una pantalla que el cliente solo presenta cuando detecta la condición de sesión esperada. Esto mejora la experiencia, pero no sustituye la comprobación del servidor: una persona puede intentar llamar a la API sin usar esa pantalla.

## Conceptos desde cero

- **Sesión:** el estado que permite que el sistema reconozca a una persona después de autenticarse.
- **Frontend:** pantallas y lógica que se muestran en el navegador.
- **Backend:** programa servidor que recibe solicitudes y aplica reglas sobre datos.
- **Guard o guardia de ruta:** componente que decide si se muestra o no una pantalla según el estado de autenticación.
- **Estado de carga:** señal visual de que la aplicación aún está comprobando algo; evita mostrar contenido protegido antes de saber qué hacer.
- **API:** ventanilla del servidor a la que el cliente solicita datos u operaciones.
- **Prerenderizado:** preparación de una página antes de que el navegador ejecute toda su lógica interactiva; puede requerir cuidados al usar datos disponibles solo en el navegador.
- **JWT:** token firmado que el servidor valida para establecer identidad; el frontend no debe tratar su mera presencia como autorización final.

## Archivos del cambio y su función

El diff de `dc9ecaf` enumera once archivos. `app/login/page.tsx` añade la página de acceso y `app/register/page.tsx` la de registro.

`app/lib/auth.ts` reúne lógica cliente relacionada con autenticación. `app/lib/auth-guard.tsx` contiene la protección reutilizable de vistas.

`app/account/profile/page.tsx` añade el espacio de perfil. `app/layout.tsx` conecta elementos comunes de la aplicación.

`app/page.tsx` ajusta la entrada principal. `app/candidates/[id]/page.tsx`, `candidate-detail.tsx` y `notes-panel.tsx` cambian páginas o componentes del área de candidatos para integrarlos con los flujos.

El diff también toca `app/lib/candidate-duplicates.ts`; el commit registra un ajuste de integración, pero no concluyo que la lógica de duplicados sea una función principal de autenticación.

La ruta `[id]` significa que un segmento de URL representa un identificador variable; no es un nombre literal de persona o candidato.

**Servicio y puertos:** esto es una aplicación web existente, no un servidor nuevo. El commit no establece un puerto independiente para AUTH-02. El número de puerto depende del modo de ejecución y no se documenta aquí como resultado verificado.

## Diagrama ASCII y lectura paso a paso

```text
Persona usuaria
      |
      v
┌─────────────────────┐
│ login / register    │
└──────────┬──────────┘
           | estado de autenticación
           v
┌─────────────────────┐
│ auth.ts             │
│ auth-guard.tsx      │
└──────────┬──────────┘
           | decide qué pantalla mostrar
           v
┌─────────────────────┐       petición de datos
│ perfil / candidatos │ --------------------------+
└─────────────────────┘                           v
                                      ┌─────────────────────┐
                                      │ API / servidor      │
                                      │ valida y autoriza   │
                                      └─────────────────────┘
```

Cómo leerlo: la persona llega a login o registro. La lógica de autenticación cliente mantiene o consulta el estado que el flujo usa; el guard decide si deja mostrar la vista protegida o presenta el camino de acceso. Una vista de perfil o candidatos puede pedir información al servidor. En ese punto, la API debe validar la credencial y los permisos otra vez. El diagrama no presupone una cookie, almacenamiento concreto ni un mecanismo de sesión que no se haya confirmado en esta nota.

## Decisiones y límites

- La protección de pantallas se centraliza en un componente reutilizable en lugar de repetir el mismo control en cada página.
- Las páginas de login y registro son tareas distintas aunque ambas formen parte del acceso a cuenta.
- Las vistas del tracker se integran con autenticación para evitar presentar contenido privado a una persona no autenticada.
- Los controles del navegador son de experiencia y navegación, no la frontera de seguridad definitiva.
- La API debe proteger recursos en el servidor; ocultar botones o páginas no basta.
- El cambio añade piezas de UI y utilidades. No se afirma aquí cómo se guardan credenciales en el navegador si no se verificó para esta nota.
- No se atribuye al commit inicial del frontend el flujo de recuperación de contraseña, que pertenece a AUTH-03 y tiene historial separado.
- No se afirma puerto, despliegue en producción ni resultado de pruebas sin evidencia de ejecución.
- Se mantienen fuera de la documentación tokens reales, cuentas y valores secretos.

## Evidencia y cómo interpretarla

El historial Git incluye el commit `dc9ecaf` con el mensaje de implementación de AUTH-02 y vistas protegidas. Su diff identifica los once archivos mencionados; esa es la base para describir la integración.

La evidencia confirma cambios de código, no el funcionamiento actual en un navegador ni un despliegue. En esta edición no se ejecutaron pruebas ni se completó un flujo manual de login/registro. Por ello no afirmo que una cuenta real se haya creado, que una sesión haya persistido o que la API aceptara una solicitud autenticada.

Una futura verificación debería seguir los pasos seguros del proyecto: revisar las pruebas disponibles, comprobar estados sin mostrar tokens y probar tanto visitante como persona autenticada. También conviene verificar que una llamada directa a una ruta protegida de API sea rechazada sin credenciales. Esa comprobación pertenece al backend y no se deduce solo del guard visual.

## Aprendizajes prácticos

- Una pantalla protegida mejora la navegación, pero la autorización real debe estar en el servidor.
- La lógica común en un guard evita que cada página improvise su propio tratamiento de sesión.
- Login y registro son partes del flujo, pero no equivalen a validar todos los permisos de la aplicación.
- El estado de carga ayuda a no mostrar contenido protegido por un instante antes de terminar la comprobación.
- La UI debe mostrar errores comprensibles sin filtrar información sensible.
- La autenticación necesita coordinación entre cliente y API: la pantalla inicia la interacción y el servidor toma decisiones sobre los datos.
- El historial de archivos permite explicar integración, pero probarla requiere ejecutar el flujo bajo condiciones controladas.
- Las rutas dinámicas permiten reutilizar una misma página para distintos identificadores, con controles de acceso aplicados en cada caso.

## Preguntas de entrevista

**¿Qué aporta un guard en el frontend?**

**Respuesta sencilla**
Evita que la persona vea pantallas privadas cuando no ha iniciado sesión, como una señal que dirige a la recepción.

**Respuesta profesional**
Centraliza la decisión de renderizado según el estado de autenticación y puede coordinar estados de carga y redirección. No protege por sí mismo los recursos del backend.

**¿Una vista protegida protege los datos?**

**Respuesta sencilla**
No; esconder el mostrador no basta. El servidor también debe pedir el pase antes de entregar los datos.

**Respuesta profesional**
No es una frontera de seguridad confiable. La API debe verificar autenticación y autorización en cada recurso u operación sensible, incluso si el cliente ya ocultó la pantalla.

**¿Por qué separar `auth.ts` de `auth-guard.tsx`?**

**Respuesta sencilla**
Una pieza sabe sobre el estado de acceso y la otra decide qué pantalla enseñar.

**Respuesta profesional**
Separar utilidades de autenticación de la capa visual reduce acoplamiento y permite que el guard reutilice la lógica de estado sin mezclarla con el contenido de cada página.

**¿Qué demuestra el commit `dc9ecaf`?**

**Respuesta sencilla**
Demuestra que se guardaron cambios en login, registro, perfil y vistas del tracker; no que un flujo real se haya probado.

**Respuesta profesional**
El commit y su diff acreditan la incorporación de los archivos de cliente para AUTH-02. Para afirmar comportamiento validado necesitaría resultados de pruebas o evidencia de un flujo manual reproducible.

## Recorrido de revisión de una pantalla protegida

Para revisar una página privada conviene seguir el recorrido de una persona, no limitarse a mirar el componente aislado:

1. Abrir la página como visitante y observar qué presenta mientras se consulta el estado de sesión.
2. Comprobar el comportamiento cuando no hay una sesión disponible.
3. Iniciar el flujo previsto y observar si el guard permite continuar.
4. Verificar que el contenido de perfil o candidatos se solicita al servidor y no se asume localmente como autorizado.
5. Probar la navegación directa a la URL, no solo los botones de la pantalla.
6. Comprobar que la API rechaza por separado solicitudes sin credencial válida.
7. Revisar mensajes de error y estados de carga para que no revelen datos privados ni confundan a la persona.

Estos son pasos recomendados para una verificación futura; no se ejecutaron en esta edición. El commit da los archivos que permiten localizar guard, login y páginas del tracker, pero no aporta por sí mismo el resultado de este recorrido.

Una situación importante es la carga inicial. Si la aplicación todavía no sabe si hay sesión, mostrar de inmediato datos privados puede producir un destello de contenido. Un guard debe distinguir «comprobando» de «sin sesión» y «sesión disponible», en vez de tratar todos los estados como si fueran iguales.

La accesibilidad también forma parte del flujo: formularios con etiquetas claras y errores asociados al campo ayudan a que la persona entienda qué debe corregir. Este punto es una recomendación general de interfaz, no una afirmación sobre una auditoría de accesibilidad realizada en este commit.

La navegación directa y la llamada directa al backend son dos comprobaciones distintas: la primera revisa el guard de la página; la segunda revisa el control de acceso del servidor.

Al crear una pantalla nueva, revisaría tanto el acceso visual como las llamadas que hace. Cada nuevo recurso de API debe tener su propia regla del servidor, aunque la pantalla esté detrás del guard. Esto hace que el diseño de seguridad siga siendo correcto incluso si se cambia la navegación o se añade otro cliente.
