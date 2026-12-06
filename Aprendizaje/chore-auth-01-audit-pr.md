# Auditoría y ajustes de autenticación AUTH-01

**Nombre de la rama:** `chore/auth-01-audit-pr`

> La nota describe el commit local disponible y su contenido inspeccionado.
> No convierte el registro de cambios en una certificación de seguridad.

## 1. Contexto en palabras sencillas

AUTH-01 es el identificador de trabajo usado para agrupar la autenticación.
La autenticación se parece a enseñar una credencial antes de entrar en una oficina.
La API es la parte del servidor que recibe peticiones y decide qué respuesta devolver.
Una auditoría es una revisión organizada de una lista de puntos importantes.
No es lo mismo que una prueba: revisar el plano no equivale a recorrer el edificio.

## 2. Qué cambió realmente

El commit `a990740` se titula “chore(auth): address AUTH-01 audit findings and update docs/tests”.
El diff visible permite precisar el alcance en cinco archivos:

- `pyproject.toml`: ajusta una dependencia declarada del proyecto.
- `services/api/requirements.txt`: actualiza la lista de dependencias de la API.
- `uv.lock`: refleja el cambio correspondiente en el bloqueo de dependencias.
- `services/api/README.md`: modifica la documentación de autenticación.
- `services/api/tests/test_auth.py`: cambia y amplía casos de prueba de autenticación.

Un archivo de bloqueo es como la lista exacta de ingredientes de una receta.
Ayuda a que dos entornos instalen versiones compatibles, no demuestra ejecución.
El diff muestra cambios de dependencia relacionados con `libpass`.
La lectura del diff también muestra cambios en los casos de prueba de AUTH.
No se afirma aquí el contenido de una política no presente en el commit.

## 3. Qué objetivo cumple

El cambio deja alineados documentación, dependencias declaradas y pruebas.
Así es más fácil revisar AUTH-01 con información cercana al código afectado.
La rama se clasifica como `chore`, es decir, mantenimiento y ajuste técnico.
No se observa en ese commit la creación de un servicio o puerto nuevo.
El backend de autenticación ya existía antes de este ajuste.

## 4. Piezas y responsabilidades

`services/api/README.md` explica el uso y el comportamiento documentado.
`services/api/tests/test_auth.py` contiene escenarios automatizados para AUTH.
`pyproject.toml` declara dependencias del proyecto Python.
`services/api/requirements.txt` declara dependencias instalables para la API.
`uv.lock` fija el conjunto resuelto de dependencias.

Una prueba automatizada es una comprobación repetible escrita en código.
Una dependencia es una biblioteca externa que el proyecto necesita.
Un diff es la comparación línea por línea entre dos versiones.
No hay en este commit un nuevo endpoint identificado por su diff resumido.
No se atribuye un puerto a la rama: no se añadió un servicio de red.

## 5. Flujo visual

```text
Revisión AUTH-01
	|
	v
Hallazgos de mantenimiento
	|
	+----> ajuste de dependencia declarada
	|
	+----> ajuste de pruebas de autenticación
	|
	+----> actualización del README de la API
	|
	v
Commit a990740 registrado
```

### Cómo leer el flujo paso a paso

1. Se parte de una revisión identificada como AUTH-01.
2. Los puntos observados se expresan como cambios que se pueden rastrear.
3. La dependencia se ajusta en las declaraciones y en el archivo de bloqueo.
4. Los escenarios de autenticación se modifican en el archivo de pruebas.
5. El README se actualiza para que la explicación acompañe al cambio.
6. Git registra todo en un commit; eso prueba que se guardó, no que se ejecutó.

El dibujo representa el trabajo, no el recorrido de una petición HTTP.

## 6. Decisiones y límites

- Se conservaron separados el ajuste técnico, la documentación y las pruebas.
- Se modificaron solamente los archivos incluidos en el commit `a990740`.
- La autenticación existente se ajusta; el commit no equivale a un rediseño completo.
- No se afirma una auditoría independiente ni una certificación externa.
- No se afirma despliegue, publicación ni cambio de infraestructura.
- No se copian credenciales, tokens, valores privados ni contenido de `.env`.
- No se inventa un resultado de acceso con sesión válida.
- La mención “update docs/tests” acredita intención y archivos cambiados, no el resultado de la suite.

## 7. Evidencia de verificación y sus límites

La evidencia comprobable consultada es el objeto Git `a990740`.
Su mensaje identifica la atención a hallazgos de AUTH-01.
El resumen de Git confirma cinco rutas y los conteos de líneas del cambio.
El diff confirma que el archivo de pruebas cambió.
Un archivo de pruebas modificado no significa que la prueba haya pasado.
No se consultó un registro de ejecución de CI asociado a este commit.
No se ejecutó aquí la suite de autenticación.
Por tanto, no se reporta número de pruebas, aprobación ni tasa de éxito.
Tampoco se afirma que la aplicación esté desplegada o respondiendo hoy.

Para una verificación nueva haría falta ejecutar los comandos documentados
para el entorno del proyecto y registrar su salida; esa comprobación sería
evidencia actual, distinta de la inspección histórica que sustenta esta nota.

## 8. Aprendizajes

- La documentación, las dependencias y las pruebas cuentan partes diferentes.
- Los cambios de dependencias deben quedar coherentes en declaraciones y lockfile.
- Un commit acredita contenido versionado, no comportamiento en ejecución.
- “Hay pruebas” y “las pruebas pasaron” son afirmaciones distintas.
- Un texto de auditoría debe separar el hallazgo, la corrección y su verificación.
- En autenticación, nunca se deben exponer secretos para explicar el flujo.
- Un alcance concreto evita atribuir al cambio funciones que ya existían.

## 9. Preguntas de entrevista

**¿Qué diferencia hay entre auditoría y prueba automatizada?**

**Respuesta sencilla**
La auditoría revisa varios puntos; la prueba comprueba una situación concreta.

**Respuesta profesional**
Una auditoría evalúa controles y evidencia frente a criterios definidos.
Una prueba automatizada ejecuta un escenario y compara el resultado con una expectativa.
Son actividades complementarias, pero una no sustituye a la otra.

**¿Qué archivos tocó el commit de AUTH-01?**

**Respuesta sencilla**
Cambió las dependencias, su lista exacta, la guía de la API y sus pruebas.

**Respuesta profesional**
`a990740` modificó `pyproject.toml`, `services/api/requirements.txt`,
`uv.lock`, `services/api/README.md` y `services/api/tests/test_auth.py`.
El alcance está corroborado por el resumen y el diff del commit.

**¿Un test modificado demuestra que AUTH-01 funciona?**

**Respuesta sencilla**
No. Demuestra que se escribió o ajustó una comprobación, no que se ejecutara.

**Respuesta profesional**
No. Para afirmar que pasa se necesita evidencia de ejecución, como salida de
la suite o un resultado de CI asociado al commit; esa evidencia no se consultó aquí.

## 10. Resumen final

La rama registra mantenimiento de AUTH-01 en dependencias, documentación y pruebas.
El commit verificado es `a990740`; no consta aquí resultado de ejecución.
La conclusión responsable es describir los cambios, no prometer un estado operativo.
